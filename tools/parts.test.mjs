import assert from 'node:assert/strict'
import { createHash, randomBytes } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { copyFile, cp, mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { zstdCompressSync } from 'node:zlib'
import { loadModel, preloadBounds } from '../src/load.js'
import { imagePaths, selectScenes } from './catalog.mjs'

test('batch exports leave the piano and standalone GLBs untouched', () => {
  const scenes = [
    { id: 'piano', code: '1', lighting: 'piano' },
    { id: 'street', code: '2', lighting: 'surface' },
    { id: 'custom', code: '22' },
  ]
  assert.deepEqual(selectScenes(scenes, []), scenes.slice(0, 2))
  assert.deepEqual(selectScenes(scenes, [], { surfaceOnly: true }), [scenes[1]])
  assert.deepEqual(selectScenes(scenes, ['22', 'street']), scenes.slice(1))
  assert.throws(() => selectScenes(scenes, ['piano'], { surfaceOnly: true }))
  assert.throws(() => selectScenes(scenes, ['street', '2']))
  assert.throws(() => selectScenes(scenes, ['unknown']))
})

async function workspace(t) {
  const dir = await mkdtemp(join(tmpdir(), 'asoul-parts-'))
  t.after(() => rm(dir, { recursive: true, force: true }))
  await mkdir(join(dir, 'src'))
  await mkdir(join(dir, 'models'))
  await mkdir(join(dir, 'public/stills'), { recursive: true })
  await mkdir(join(dir, 'public/covers'))
  return dir
}

function binaryModel(document, data) {
  const size = data.length
  let json = JSON.stringify({ asset: { version: '2.0' }, buffers: [{ byteLength: size }], ...document })
  while (json.length % 4) json += ' '
  const header = Buffer.alloc(20)
  header.write('glTF')
  header.writeUInt32LE(2, 4)
  header.writeUInt32LE(28 + json.length + size, 8)
  header.writeUInt32LE(json.length, 12)
  header.write('JSON', 16)
  const bin = Buffer.alloc(8)
  bin.writeUInt32LE(size)
  bin.write('BIN', 4)
  return Buffer.concat([header, Buffer.from(json), bin, data])
}

function run(dir, script) {
  execFileSync(process.execPath, [fileURLToPath(new URL(script, import.meta.url))], { cwd: dir })
}

test('source and published checks agree, only split scenes get bounds for identical geometry', async t => {
  const dir = await workspace(t)
  const count = 300006
  const data = Buffer.alloc(36 + count * 2)
  data.writeFloatLE(1, 12)
  data.writeFloatLE(1, 28)
  for (let i = 0; i < count; i++) data.writeUInt16LE(i % 3, 36 + 2 * i)
  const glb = binaryModel({
    scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 }, indices: 1 }] }],
    accessors: [
      { bufferView: 0, count: 3, type: 'VEC3', componentType: 5126, min: [0,0,0], max: [1,1,0] },
      { bufferView: 1, count, type: 'SCALAR', componentType: 5123 },
    ],
    bufferViews: [{ buffer: 0, byteLength: 36 }, { buffer: 0, byteOffset: 36, byteLength: count * 2 }],
  }, data)
  const scenes = ['17', '20'].map(code => ({ code, id: code, speed: 1 }))
  await writeFile(join(dir, 'models/scenes.json'), JSON.stringify(scenes))
  for (const { code } of scenes) {
    await writeFile(join(dir, 'models', code + '.glb'), glb)
    const camera = 'models/' + code + '.json'
    await copyFile(camera, join(dir, camera))
    for (const path of Object.values(imagePaths(code))) await copyFile('public' + path, join(dir, 'public', path))
  }
  run(dir, 'check-source.mjs')
  run(dir, 'pack.mjs')
  const [whole, split] = JSON.parse(await readFile(join(dir, 'src/catalog.generated.json'), 'utf8'))
  assert.equal(whole.boundsEnabled, false)
  assert.equal(whole.boundsPart, undefined)
  assert.equal(split.boundsEnabled, true)
  assert(split.boundsPart.size > 0)
  assert.deepEqual(whole.parts, split.parts)
  run(dir, 'check-source.mjs')
  const rows = JSON.parse(await readFile(join(dir, '.work/source-assets.json'), 'utf8'))
  assert.deepEqual(rows.map(row => row.changes), [[], []])
  for (const file of ['favicon.png', '_headers', 'third-party.txt']) {
    await copyFile('public/' + file, join(dir, 'public', file))
  }
  await cp(join(dir, 'public'), join(dir, 'dist'), { recursive: true })
  await writeFile(join(dir, 'dist/index.html'), '')
  run(dir, 'check.mjs')
})

test('large GLB: bounded chunks, retry after corruption and exact streaming recovery', async t => {
  const dir = await workspace(t)
  const images = { cover: 'covers/20.jpg', still: 'stills/20.jpg', thumbnail: 'stills/20-thumb.jpg' }
  for (const filename of Object.values(images)) {
    await writeFile(join(dir, 'public', filename), 'fixture ' + filename)
  }
  const write = (file, value) => writeFile(join(dir, 'models', file), JSON.stringify(value))
  await write('scenes.json', [{ id: 'test', code: '20', speed: 1 }])
  await write('20.json', { camera: { position: [0,0,0], quaternion: [0,0,0,1], fov: 65 } })
  // An incompressible GLB with a 28 MiB BIN chunk forces more than one HTTP batch.
  const glb = binaryModel({}, randomBytes(28 * 1024 ** 2))
  await writeFile(join(dir, 'models/20.glb'), glb)
  run(dir, 'pack.mjs')
  const [scene] = JSON.parse(await readFile(join(dir, 'src/catalog.generated.json'), 'utf8'))
  assert.equal(scene.code, '20')
  for (const [field, filename] of Object.entries(images)) {
    const version = createHash('sha256').update('fixture ' + filename).digest('hex').slice(0, 20)
    assert.equal(scene[field], '/' + filename + '?v=' + version)
  }
  assert.equal(scene.parts.length, 4)
  assert.ok(scene.parts.every(p => p.size <= 8 * 1024 ** 2))
  let requests = 0, fraction = 0
  t.mock.method(globalThis, 'fetch', async url => {
    const attempt = ++requests
    const data = await readFile(join(dir, 'public', url))
    if (attempt === 1) data[0] ^= 255
    return new Response(data)
  })
  const result = await loadModel(scene, value => { fraction = value })
  assert.equal(fraction, 1)
  assert.equal(requests, 5)
  assert.ok(glb.equals(Buffer.from(result)))
})

test('web frames decode out of order, retry independently, validate size and honor cancellation', async t => {
  const pieces = [1000, 2000, 7000, 4096].map((size, i) => Buffer.alloc(size, i + 1))
  const data = new Map()
  const parts = pieces.map(piece => {
    const frame = zstdCompressSync(piece)
    const digest = createHash('sha256').update(frame).digest('hex')
    data.set('/parts/' + digest + '.bin', frame)
    return { digest, size: frame.length, decodedSize: piece.length }
  })
  const expected = Buffer.concat(pieces)
  const scene = { compression: 'zstd', parts, size: expected.length }
  const originalFetch = globalThis.fetch
  let release, calls = 0
  const first = new Promise(resolve => { release = resolve })
  t.mock.method(globalThis, 'fetch', async url => {
    if (url.startsWith('data:')) return originalFetch(url)
    const n = ++calls
    if (n === 1) await first
    if (n === 2) return new Response(Buffer.alloc(data.get(url).length))
    if (n === 5) release()
    return new Response(data.get(url))
  })
  const controller = new AbortController()
  let progress
  const buffer = await loadModel(scene, n => { progress = n }, controller.signal)
  assert(expected.equals(Buffer.from(buffer)))
  assert.equal(progress, 1)
  assert.equal(calls, 5)
  const bounds = preloadBounds({ boundsPart: { ...parts[0], compression: 'zstd' } }, controller.signal)
  for (let n = 0; n < 50 && !bounds.data; n++) await new Promise(resolve => setTimeout(resolve, 5))
  assert(pieces[0].equals(Buffer.from(bounds.data.buffer)))
  const bad = { ...scene, parts: [{ ...parts[0], decodedSize: 1001 }] }
  await assert.rejects(loadModel(bad, () => {}), /分片解压长度/)
  controller.abort()
  await assert.rejects(loadModel(scene, () => {}, controller.signal), { name: 'AbortError' })
})
