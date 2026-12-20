import { createHash } from 'node:crypto'
import { readdir, readFile, stat } from 'node:fs/promises'
import { createGunzip } from 'node:zlib'
import { pipeline } from 'node:stream/promises'
import assert from 'node:assert/strict'
import { loadCamera, loadCatalog } from './catalog.mjs'

const digest = data => createHash('sha256').update(data).digest('hex')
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

// Blender can embed a local path in JPEG comments even with visible stamps off.
function checkMetadata(data, path) {
  for (const tag of ['Blender:File:', 'Blender:Hostname:']) {
    for (let i = data.indexOf(tag); i >= 0; i = data.indexOf(tag, i + tag.length)) {
      const value = data.toString('utf8', i + tag.length, i + tag.length + 3)
      assert(tag !== 'Blender:Hostname:' && !/^(?:[a-z]:|[\\/])/i.test(value),
        path + ' 含有本机路径或主机名，请关闭 Blender 文件名和主机名标记后重新导出')
    }
  }
}

// Check JPEG frame dimensions without decoding the complete image.
async function checkImage(path, width, url) {
  const data = await readFile('dist' + path)
  checkMetadata(data, path)
  assert(data.length > 4 && data.length < 8 * 1024 ** 2, '图片大小异常 ' + path)
  assert.equal(data.readUInt16BE(0), 0xffd8, 'JPEG 文件头异常 ' + path)
  assert.equal(data.readUInt16BE(data.length - 2), 0xffd9, 'JPEG 不完整 ' + path)
  assert.equal(url, path + '?v=' + digest(data).slice(0, 20), '图片路径或版本不匹配 ' + path)
  for (let i = 2; i + 4 <= data.length && data[i] === 0xff;) {
    const marker = data[i + 1]
    if (marker === 0xff) { i++; continue }
    const length = data.readUInt16BE(i + 2)
    if (length < 2 || i + 2 + length > data.length || marker === 0xda) break
    if ([0xc0, 0xc1, 0xc2].includes(marker) && length >= 8) {
      const h = data.readUInt16BE(i + 5), w = data.readUInt16BE(i + 7)
      assert.equal(w * 9, h * 16, '图片比例应为 16:9 ' + path)
      assert.equal(w, width, '图片分辨率不符 ' + path)
      return
    }
    i += length + 2
  }
  assert.fail('无法读取 JPEG 尺寸 ' + path)
}

async function* parts(scene) {
  for (const part of scene.parts) {
    const data = await readFile('dist/parts/' + part.digest + '.bin')
    assert.equal(data.length, part.size)
    assert.equal(digest(data), part.digest)
    yield data
  }
}
for (const scene of catalog) {
  assert.match(scene.code, /^[1-9][0-9]*$/)
  assert.equal(digest(await readFile('models/' + scene.code + '.glb')), scene.sourceSha256 ?? scene.sha256,
    '模型已更新，请重新打包场景 ' + scene.code)
  await checkImage('/covers/' + scene.code + '.jpg', 1600, scene.cover)
  await checkImage('/stills/' + scene.code + '.jpg', 2560, scene.still)
  await checkImage('/stills/' + scene.code + '-thumb.jpg', 480, scene.thumbnail)
  const hash = createHash('sha256')
  // Retain only the GLB header and JSON chunk. The BIN chunk stays streamed.
  const header = Buffer.alloc(20)
  let size = 0, json, tail = Buffer.alloc(0)
  await pipeline(parts(scene), createGunzip(), async stream => {
    for await (const block of stream) {
      // A comment can straddle two decompressed blocks.
      const boundary = Buffer.concat([tail, block.subarray(0, 24)])
      checkMetadata(boundary, scene.code + '.glb')
      checkMetadata(block, scene.code + '.glb')
      tail = (block.length < 24 ? boundary : block).subarray(-24)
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
  assert.equal(gltf.scenes?.length, 1, 'GLB 场景数异常 ' + scene.code)
  const root = gltf.scenes[gltf.scene ?? 0]
  assert(root && (root.name === undefined || root.name === scene.code), 'GLB 场景编号不匹配 ' + scene.code)
  for (const asset of [...(gltf.buffers ?? []), ...(gltf.images ?? [])]) {
    assert(!asset.uri || asset.uri.startsWith('data:'), 'GLB 引用了外部资源 ' + scene.code)
  }
  if (scene.code === '11') {
    const sky = gltf.images?.[gltf.scenes[gltf.scene].extras?.sky]
    assert(sky?.mimeType === 'image/jpeg' && gltf.bufferViews[sky.bufferView], '场景 11 缺少内嵌天空贴图')
  }
  assert(!Object.hasOwn(gltf.asset.extras ?? {}, 'views'), '仍包含旧投影数据 ' + scene.code)
  console.log('场景', scene.code, '图库与 GLB 分片还原校验通过')
}
console.log('dist 共', count, '个文件，最大', (max / 1048576).toFixed(2), 'MiB')
