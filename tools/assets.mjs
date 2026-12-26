import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'

export const digest = data => createHash('sha256').update(data).digest('hex')

// Check decoded strings, including escaped paths inside custom glTF extras.
// Keep the offending value out of test and build logs.
function checkLocalText(text, path) {
  if (text.startsWith('data:')) return
  let value = text
  try { value = decodeURIComponent(text) } catch { /* literal percent sign */ }
  const normalized = value.replaceAll('\\', '/')
  const local = /(?:\b[a-z]:\/|file:\/|^\/\/|\/(?:Users|home|Volumes|private|mnt|tmp)\/|(?:^|\/)(?:\.work|scenes_todo)\/|\.(?:blend\d*|mp4|mkv|mov|webm)(?:$|[\s?#]))/i
  assert(!local.test(normalized), path + ' 含有本地路径、工程或原片引用')
}

function checkFields(value, path) {
  if (typeof value === 'string') checkLocalText(value, path)
  else if (Array.isArray(value)) {
    for (const item of value) checkFields(item, path)
  } else if (value && typeof value === 'object') {
    for (const [key, item] of Object.entries(value)) {
      checkLocalText(key, path)
      checkFields(item, path)
    }
  }
}

// Blender can embed a local path in JPEG comments even with visible stamps off.
export function checkMetadata(data, path) {
  for (const tag of ['Blender:File:', 'Blender:Hostname:']) {
    for (let i = data.indexOf(tag); i >= 0; i = data.indexOf(tag, i + tag.length)) {
      // A streaming block may end mid-tag. check.mjs also scans each
      // boundary with enough overlap to see the rest of the placeholder.
      const value = data.toString('utf8', i + tag.length, i + tag.length + 10)
      assert(tag !== 'Blender:Hostname:' && '<untitled>'.startsWith(value),
        path + ' 含有工程文件名或主机名，请关闭 Blender 文件名和主机名标记后重新导出')
    }
  }
}

// Check JPEG frame dimensions without decoding the complete image.
export function checkImage(data, path, width) {
  checkMetadata(data, path)
  assert(data.length > 4 && data.length < 8 * 1024 ** 2, '图片大小异常 ' + path)
  assert.equal(data.readUInt16BE(0), 0xffd8, 'JPEG 文件头异常 ' + path)
  assert.equal(data.readUInt16BE(data.length - 2), 0xffd9, 'JPEG 不完整 ' + path)
  for (let i = 2; i + 4 <= data.length && data[i] === 0xff;) {
    const marker = data[i + 1]
    if (marker === 0xff) { i++; continue }
    const length = data.readUInt16BE(i + 2)
    if (length < 2 || i + 2 + length > data.length || marker === 0xda) break
    if ([0xc0, 0xc1, 0xc2].includes(marker) && length >= 8) {
      const h = data.readUInt16BE(i + 5), w = data.readUInt16BE(i + 7)
      assert.equal(w * 9, h * 16, '图片比例应为 16:9 ' + path)
      assert.equal(w, width, '图片分辨率不符 ' + path)
      return path + '?v=' + digest(data).slice(0, 20)
    }
    i += length + 2
  }
  assert.fail('无法读取 JPEG 尺寸 ' + path)
}

export function checkScene(gltf, code) {
  checkFields(gltf, '场景 ' + code)
  assert.equal(gltf.scenes?.length, 1, 'GLB 场景数异常 ' + code)
  const root = gltf.scenes[gltf.scene ?? 0]
  assert(root && (root.name === undefined || root.name === code), 'GLB 场景编号不匹配 ' + code)
  for (const asset of [...(gltf.buffers ?? []), ...(gltf.images ?? [])]) {
    assert(!asset.uri || asset.uri.startsWith('data:'), 'GLB 引用了外部资源 ' + code)
  }
  if (code === '11') {
    const sky = gltf.images?.[gltf.scenes[gltf.scene].extras?.sky]
    assert(sky?.mimeType === 'image/jpeg' && gltf.bufferViews[sky.bufferView], '场景 11 缺少内嵌天空贴图')
  }
  assert(!Object.hasOwn(gltf.asset.extras ?? {}, 'views'), '仍包含旧投影数据 ' + code)
}
