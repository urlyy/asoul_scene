import { createHash } from 'node:crypto'
import { readdir, readFile, stat } from 'node:fs/promises'
import { createGunzip, zstdDecompressSync } from 'node:zlib'
import { pipeline } from 'node:stream/promises'
import assert from 'node:assert/strict'
import { imagePaths, loadCamera, loadCatalog } from './catalog.mjs'
import { digest, checkMetadata, checkImage, checkScene } from './assets.mjs'

const catalog = JSON.parse(await readFile('src/catalog.generated.json', 'utf8'))
const sources = await loadCatalog()
assert.deepEqual(catalog.map(s => s.code), sources.map(s => s.code), '打包清单与源清单的场景编号或顺序不符')
const staticFiles = ['favicon.png', '_headers', 'third-party.txt']
const files = new Set(['index.html', ...staticFiles])
for (const scene of catalog) {
  for (const url of [scene.cover, scene.still, scene.thumbnail]) files.add(url.slice(1).split('?')[0])
  if (scene.boundsPart) {
    const { digest: hash, size } = scene.boundsPart
    const data = await readFile('dist/parts/' + hash + '.bin')
    assert.equal(data.length, size)
    assert.equal(digest(data), hash)
    if (scene.boundsPart.compression === 'zstd') {
      assert.equal(zstdDecompressSync(data).length, scene.boundsPart.decodedSize)
    }
    files.add('parts/' + hash + '.bin')
  }
  for (const part of scene.parts) files.add('parts/' + part.digest + '.bin')
}
let count = 0, max = 0
for (const file of await readdir('dist', { recursive: true })) {
  const info = await stat('dist/' + file)
  if (!info.isFile()) continue
  const path = file.replaceAll('\\', '/')
  assert(files.delete(path) || path.startsWith('assets/'), '构建目录包含未引用的文件 ' + path)
  assert(info.size <= 25 * 1024 ** 2, file + ' 超过 25 MiB')
  assert(!/\.(?:blend\d*|glb|mp4)$/i.test(file), '构建目录包含原始素材 ' + file)
  max = Math.max(max, info.size)
  count++
}
assert.equal(files.size, 0, '缺少发布文件 ' + [...files].join(', '))
assert(count <= 20000, '超出免费版文件数量限制')
for (const asset of staticFiles) {
  const data = await readFile('dist/' + asset)
  assert.deepEqual(data, await readFile('public/' + asset))
}

async function checkPublishedImage(path, width, url) {
  const version = checkImage(await readFile('dist' + path), path, width)
  assert.equal(url, version, '图片路径或版本不匹配 ' + path)
}

async function* parts(scene) {
  for (const part of scene.parts) {
    const data = await readFile('dist/parts/' + part.digest + '.bin')
    assert.equal(data.length, part.size)
    assert.equal(digest(data), part.digest)
    if (scene.compression === 'zstd') {
      const decoded = zstdDecompressSync(data)
      assert.equal(decoded.length, part.decodedSize)
      yield decoded
    } else yield data
  }
}
for (const scene of catalog) {
  assert.match(scene.code, /^[1-9][0-9]*$/)
  assert.equal(digest(await readFile('models/' + scene.code + '.glb')), scene.sourceSha256 ?? scene.sha256,
    '模型已更新，请重新打包场景 ' + scene.code)
  const paths = imagePaths(scene.code)
  await checkPublishedImage(paths.cover, 1600, scene.cover)
  await checkPublishedImage(paths.still, 2560, scene.still)
  await checkPublishedImage(paths.thumbnail, 480, scene.thumbnail)
  const hash = createHash('sha256')
  // Retain only the GLB header and JSON chunk. The BIN chunk stays streamed.
  const header = Buffer.alloc(20)
  let size = 0, json, tail = Buffer.alloc(0)
  const transforms = scene.compression === 'zstd' ? [] : [createGunzip()]
  await pipeline(parts(scene), ...transforms, async stream => {
    for await (const block of stream) {
      // A comment can straddle two decompressed blocks.
      const boundary = Buffer.concat([tail, block.subarray(0, 32)])
      checkMetadata(boundary, scene.code + '.glb')
      checkMetadata(block, scene.code + '.glb')
      tail = (block.length < 32 ? boundary : block).subarray(-32)
      if (size < header.length) {
        block.copy(header, size)
        if (size + block.length >= header.length) {
          assert.equal(header.toString('ascii', 0, 4), 'glTF')
          assert.equal(header.readUInt32LE(4), 2)
          assert.equal(header.readUInt32LE(8), scene.size)
          assert.equal(header.toString('ascii', 16, 20), 'JSON')
          const length = header.readUInt32LE(12)
          assert(length > 0 && length % 4 === 0 && header.length + length <= scene.size)
          json = Buffer.alloc(length)
        }
      }
      const offset = size - header.length
      if (json && offset < json.length) block.copy(json, Math.max(0, offset), Math.max(0, -offset))
      size += block.length
      hash.update(block)
    }
  })
  assert.equal(size, scene.size)
  assert.equal(hash.digest('hex'), scene.sha256)
  const gltf = JSON.parse(json.toString('utf8'))
  assert.deepEqual(scene.camera, await loadCamera(scene.code), '默认机位已更新，请重新打包场景 ' + scene.code)
  checkScene(gltf, scene.code)
  console.log('场景', scene.code, '图库与 GLB 分片还原校验通过')
}
console.log('dist 共', count, '个文件，最大', (max / 1048576).toFixed(2), 'MiB')
