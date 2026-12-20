import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

// Only the web copy uses this required extension. The original Float32 bytes
// are restored before GLTFLoader constructs any accessors, bounds or instances.
export const gridExtension = 'ASOUL_meshopt_grid'
export const negativeZero = -2147483648

export async function decodeMesh(count, stride, source, mode, filter, scale) {
  await MeshoptDecoder.ready
  const data = new Uint8Array(count * stride)
  MeshoptDecoder.decodeGltfBuffer(data, count, stride, source, mode, filter)
  if (scale !== undefined) {
    if (mode !== 'ATTRIBUTES' || filter || ![20000, 65536].includes(scale)) {
      throw new Error('模型坐标编码无效')
    }
    const integers = new Int32Array(data.buffer)
    const floats = new Float32Array(data.buffer)
    for (let i = 0; i < integers.length; i++) {
      floats[i] = integers[i] === negativeZero ? -0 : integers[i] / scale
    }
  }
  return data
}
