import assert from 'node:assert/strict'
import { createHash, randomBytes } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { loadModel } from '../src/load.js'
import { selectScenes } from './catalog.mjs'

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

test('large GLB: bounded chunks, retry after corruption and exact streaming recovery', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'asoul-parts-'))
  t.after(() => rm(dir, { recursive: true, force: true }))
  await mkdir(join(dir, 'src'))
  await mkdir(join(dir, 'models'))
  await mkdir(join(dir, 'public/stills'), { recursive: true })
  await mkdir(join(dir, 'public/covers'))
  const images = { cover: 'covers/20.jpg', still: 'stills/20.jpg', thumbnail: 'stills/20-thumb.jpg' }
  for (const filename of Object.values(images)) {
    await writeFile(join(dir, 'public', filename), 'fixture ' + filename)
  }
  const write = (file, value) => writeFile(join(dir, 'models', file), JSON.stringify(value))
  await write('scenes.json', [{ id: 'test', code: '20', speed: 1 }])
  await write('20.json', { camera: { position: [0,0,0], quaternion: [0,0,0,1], fov: 65 } })
  // An incompressible GLB with a 28 MiB BIN chunk forces more than one HTTP batch.
  const size = 28 * 1024 ** 2
  let json = JSON.stringify({ asset: { version: '2.0' }, buffers: [{ byteLength: size }] })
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
  const glb = Buffer.concat([header, Buffer.from(json), bin, randomBytes(size)])
  await writeFile(join(dir, 'models/20.glb'), glb)
  execFileSync(process.execPath, [fileURLToPath(new URL('./pack.mjs', import.meta.url))], { cwd: dir })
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
