import assert from 'node:assert/strict'
import test from 'node:test'
import { gunzipSync, gzipSync } from 'node:zlib'
import { MeshoptEncoder } from 'meshoptimizer'
import { createDecoder, modelLoader } from '../src/model.js'
import { gridExtension } from '../src/meshCodec.js'
import { webModel } from './webModel.mjs'

await MeshoptEncoder.ready
const meshopt = 'EXT_meshopt_compression'
const count = 12000
const bytes = data => new Uint8Array(data.buffer, data.byteOffset, data.byteLength)

function model(compressed, irregular = false) {
  const positions = Float32Array.from({ length: count * 3 }, (_, i) => (i % 3019 - 1400) / 20000)
  positions[1] = -0
  if (irregular) positions[3] = Math.PI
  const indices = Uint16Array.from({ length: count }, (_, i) => i % 3 === 0 ? i + 1 : i % 3 === 1 ? i - 1 : i)
  const json = {
    asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 }, indices: 1 }] }],
    accessors: [
      { bufferView: 0, count, type: 'VEC3', componentType: 5126, min: [-1,-1,-1], max: [4,4,4] },
      { bufferView: 1, count, type: 'SCALAR', componentType: 5123 },
    ],
    buffers: [{ byteLength: 0 }], bufferViews: [],
  }
  const chunks = []
  if (compressed) {
    json.extensionsUsed = json.extensionsRequired = [meshopt]
    json.buffers.push({ byteLength: 0, extensions: { [meshopt]: { fallback: true } } })
  }
  for (const data of [positions, indices]) {
    let raw = bytes(data)
    const view = { buffer: 0, byteOffset: json.buffers[0].byteLength, byteLength: raw.length }
    if (compressed) {
      const mode = data === positions ? 'ATTRIBUTES' : 'INDICES'
      const byteStride = raw.length / count
      raw = MeshoptEncoder.encodeGltfBuffer(raw, count, byteStride, mode)
      view.extensions = { [meshopt]: { ...view, byteLength: raw.length, mode, byteStride, count } }
      view.buffer = 1
      view.byteOffset = json.buffers[1].byteLength
      json.buffers[1].byteLength += data.byteLength
    }
    json.bufferViews.push(view)
    const padding = Buffer.alloc((4 - raw.length % 4) % 4)
    chunks.push(raw, padding)
    json.buffers[0].byteLength += raw.length + padding.length
  }
  const bin = Buffer.concat(chunks)
  let text = JSON.stringify(json)
  while (text.length % 4) text += ' '
  const length = 28 + text.length + bin.length
  const header = new Uint32Array([0x46546c67, 2, length, text.length, 0x4e4f534a])
  const body = new Uint32Array([bin.length, 0x004e4942])
  const glb = Buffer.concat([bytes(header), Buffer.from(text), bytes(body), bin])
  return { glb, positions, indices }
}

for (const compressed of [true, false]) {
  test('lossless web GLB, original Meshopt = ' + compressed, async () => {
    const { glb: source, positions, indices } = model(compressed)
    const copy = Buffer.from(source)
    const { glb, gzip } = await webModel(source)
    assert.deepEqual(source, copy)
    assert(gzip.length < gzipSync(source).length)
    assert.deepEqual(gunzipSync(gzip), glb)
    const decoder = createDecoder()
    const result = await modelLoader(decoder).parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.length), '')
    const g = result.scene.children[0].geometry
    assert.deepEqual(g.attributes.position.array, positions)
    assert.deepEqual(g.index.array, indices)
    assert(result.parser.json.extensionsRequired.includes(compressed ? gridExtension : meshopt))
    decoder.dispose()
  })
}

test('a non-grid float keeps the original Meshopt stream', async () => {
  const { glb } = model(true, true)
  assert.equal((await webModel(glb)).glb, glb)
})

test('worker failure, timeout and abort release pending decode requests', async t => {
  const saved = Object.getOwnPropertyDescriptor(globalThis, 'Worker')
  const slots = []
  class WorkerStub {
    constructor() { slots.push(this) }
    postMessage() {}
    terminate() { this.stopped = true }
  }
  Object.defineProperty(globalThis, 'Worker', { configurable: true, value: WorkerStub })
  t.after(() => {
    if (saved) Object.defineProperty(globalThis, 'Worker', saved)
    else delete globalThis.Worker
  })
  t.mock.getter(globalThis.navigator, 'hardwareConcurrency', () => 8)
  t.mock.timers.enable({ apis: ['setTimeout'] })
  const original = new Uint8Array(65536)
  const encoded = MeshoptEncoder.encodeGltfBuffer(original, original.length / 4, 4, 'ATTRIBUTES')
  const decode = decoder => decoder.decodeGltfBufferAsync(original.length / 4, 4, encoded, 'ATTRIBUTES')
  for (const kind of ['error', 'timeout', 'abort']) {
    const controller = new AbortController()
    const decoder = createDecoder(controller.signal)
    const pending = Promise.all([decode(decoder), decode(decoder)])
    if (kind === 'error') slots.at(-1).onerror({ preventDefault() {} })
    if (kind === 'timeout') t.mock.timers.tick(3100)
    if (kind === 'abort') {
      controller.abort()
      await assert.rejects(pending, { name: 'AbortError' })
    } else {
      assert.deepEqual(await pending, [original, original])
      assert.deepEqual(await decode(decoder), original)
    }
    assert(slots.every(s => s.stopped))
    decoder.dispose()
  }
  assert.equal(slots.length, 6)
})
