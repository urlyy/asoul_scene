import { deflateRawSync, gzipSync } from 'node:zlib'
import { MeshoptEncoder } from 'meshoptimizer'
import { decodeMesh, gridExtension, negativeZero } from '../src/meshCodec.js'

const meshopt = 'EXT_meshopt_compression'
const align = n => Math.ceil(n / 4) * 4
const storage = view => view.extensions?.[meshopt] ?? view.extensions?.[gridExtension] ?? view

export function readGlb(bytes) {
  if (bytes.length < 20 || bytes.toString('ascii', 0, 4) !== 'glTF' ||
      bytes.readUInt32LE(4) !== 2 || bytes.readUInt32LE(8) !== bytes.length ||
      bytes.toString('ascii', 16, 20) !== 'JSON') throw new Error('GLB 2.0 文件不完整')
  const end = 20 + bytes.readUInt32LE(12)
  const json = JSON.parse(bytes.toString('utf8', 20, end))
  // Leave additional chunks and layouts with external storage to the loader.
  if (end + 8 > bytes.length || bytes.toString('ascii', end + 4, end + 8) !== 'BIN\0' ||
      bytes.readUInt32LE(end) !== bytes.length - end - 8) return { json }
  return { json, bin: bytes.subarray(end + 8) }
}

function writeGlb(json, chunks) {
  const text = Buffer.from(JSON.stringify(json))
  const length = align(text.length)
  const binLength = chunks.reduce((n, b) => n + align(b.length), 0)
  const bytes = Buffer.alloc(28 + length + binLength)
  bytes.write('glTF')
  bytes.writeUInt32LE(2, 4)
  bytes.writeUInt32LE(bytes.length, 8)
  bytes.writeUInt32LE(length, 12)
  bytes.write('JSON', 16)
  bytes.set(text, 20)
  bytes.fill(32, 20 + text.length, 20 + length)
  bytes.writeUInt32LE(binLength, 20 + length)
  bytes.write('BIN\0', 24 + length)
  let offset = 28 + length
  for (const chunk of chunks) {
    bytes.set(chunk, offset)
    offset += align(chunk.length)
  }
  return bytes
}

function slice(bin, view) {
  const { buffer, byteOffset = 0, byteLength } = storage(view)
  if (buffer !== 0 || byteOffset < 0 || byteOffset + byteLength > bin.length) throw new Error('模型数据越界')
  return bin.subarray(byteOffset, byteOffset + byteLength)
}

async function originalBytes(bin, view) {
  const bytes = slice(bin, view)
  const ext = storage(view)
  if (ext === view) return bytes
  return decodeMesh(ext.count, ext.byteStride, bytes, ext.mode, ext.filter, ext.scale)
}

// assemble.mjs already stored these coordinates on a fixed grid. Reject the
// entire view unless every float (including signed zero) round-trips exactly.
function onGrid(data, scale) {
  const floats = new Float32Array(data.buffer, data.byteOffset, data.byteLength / 4)
  const integers = new Int32Array(floats.length)
  for (let i = 0; i < floats.length; i++) {
    const value = floats[i]
    if (Object.is(value, -0)) {
      integers[i] = negativeZero
      continue
    }
    integers[i] = Math.round(value * scale)
    if (integers[i] === negativeZero || Math.fround(integers[i] / scale) !== value) return
  }
  return new Uint8Array(integers.buffer)
}

function geometryViews(json) {
  const use = new Map()
  for (const mesh of json.meshes ?? []) {
    for (const primitive of mesh.primitives) {
      for (const [name, id] of Object.entries(primitive.attributes)) use.set(id, name)
      if (primitive.indices != null) use.set(primitive.indices, 'indices')
    }
  }
  const views = new Map()
  for (const [id, a] of (json.accessors ?? []).entries()) {
    // Each candidate must occupy one complete, non-interleaved view.
    const v = a.bufferView, name = use.get(id)
    views.set(v, views.has(v) || !name || a.sparse || a.byteOffset ? null : { name, a })
  }
  return views
}

async function candidate(bin, view, { name, a }) {
  const ext = view.extensions?.[meshopt]
  const stride = view.byteLength / a.count
  if (view.byteStride || !Number.isInteger(stride) || (view.extensions && !ext)) return
  const mode = name === 'indices' ? 'INDICES' : 'ATTRIBUTES'
  if (mode === 'INDICES' ? ![2, 4].includes(stride) : stride % 4 || stride > 256) return
  const source = slice(bin, view)
  if (source.length < 1024) return
  let data = source, scale
  if (ext) {
    scale = name === 'POSITION' ? 20000 : name === 'TEXCOORD_0' ? 65536 : undefined
    if (!scale || a.componentType !== 5126 || ext.mode !== 'ATTRIBUTES' || ext.filter ||
        ![8, 12].includes(stride) || ext.byteStride !== stride || ext.count !== a.count) return
    data = onGrid(await originalBytes(bin, view), scale)
    if (!data) return
  }
  // INDICES preserves even the first vertex of each triangle. No reordering.
  const encoded = MeshoptEncoder.encodeGltfBuffer(data, a.count, stride, mode)
  const estimate = bytes => deflateRawSync(bytes, { level: 1 }).length
  if (estimate(encoded) + 64 >= estimate(source)) return
  return { encoded, descriptor: { buffer: 0, byteLength: encoded.length, byteStride: stride,
    count: a.count, mode, scale } }
}

// Compare every view, including images and unused attributes, through the
// serialized offsets. A smaller file is never sufficient proof of equivalence.
export async function verifyViews(source, packed) {
  const a = readGlb(source), b = readGlb(packed)
  if (a.json.bufferViews.length !== b.json.bufferViews.length) throw new Error('模型数据块数量不符')
  for (const [i, view] of a.json.bufferViews.entries()) {
    const before = await originalBytes(a.bin, view)
    const after = await originalBytes(b.bin, b.json.bufferViews[i])
    if (Buffer.compare(before, after)) throw new Error('模型数据块还原失败 ' + i)
  }
}

export async function webModel(source) {
  const { json, bin } = readGlb(source)
  const baseline = { glb: source, gzip: gzipSync(source) }
  if (!bin || !json.bufferViews?.length || json.buffers.some(b => b.uri) ||
      json.bufferViews.some(v => storage(v).buffer !== 0 || v.extensions?.[gridExtension] ||
        v.extensions?.KHR_meshopt_compression)) return baseline

  await MeshoptEncoder.ready
  const geometry = geometryViews(json)
  const chunks = []
  let offset = 0, fallbackIndex
  const used = new Set()
  for (const [index, view] of json.bufferViews.entries()) {
    const info = geometry.get(index)
    const result = info && await candidate(bin, view, info)
    let bytes = slice(bin, view)
    if (result) {
      const { encoded, descriptor } = result
      const name = descriptor.scale ? gridExtension : meshopt
      if (name === meshopt) {
        // The required extension uses a virtual fallback buffer. Keep logical
        // byte lengths, accessor indices and the original drawing order.
        if (fallbackIndex === undefined) {
          fallbackIndex = json.buffers.length
          json.buffers.push({ byteLength: 0, extensions: { [meshopt]: { fallback: true } } })
        }
        view.buffer = fallbackIndex
        const fallback = json.buffers[view.buffer]
        view.byteOffset = fallback.byteLength
        fallback.byteLength += align(view.byteLength)
      }
      view.extensions ??= {}
      delete view.extensions[meshopt]
      view.extensions[name] = descriptor
      used.add(name)
      bytes = encoded
    }
    storage(view).byteOffset = offset
    chunks.push(bytes)
    offset += align(bytes.length)
  }
  if (!used.size) return baseline
  json.buffers[0].byteLength = offset
  for (const field of ['extensionsUsed', 'extensionsRequired']) {
    json[field] = [...new Set([...(json[field] ?? []), ...used])]
  }
  const glb = writeGlb(json, chunks)
  const gzip = gzipSync(glb)
  if (gzip.length >= baseline.gzip.length) return baseline
  await verifyViews(source, glb)
  return { glb, gzip }
}
