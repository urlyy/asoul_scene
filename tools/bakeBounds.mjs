import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { bounds, instanceSize, primitiveRef, splitThreshold, staticBlockSize } from '../src/culling.js'

// The original GLB stays untouched. Only include exact Float32 extrema.
export async function bakeBounds(buffer, code) {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  loader.register(() => ({ name: 'skipImages', loadTexture: async () => null }))
  const model = await loader.parseAsync(buffer, '')
  const values = [], seen = new Set()
  model.scene?.traverse(mesh => {
    const g = mesh.geometry, count = g?.index?.count
    const threshold = splitThreshold(code, mesh)
    if (!count || seen.has(g) || threshold === null || count <= threshold) return
    const p = g.attributes.position
    if (!(p.array instanceof Float32Array) || p.normalized) return
    const ref = primitiveRef(model.parser, mesh)
    if (!ref) return
    seen.add(g)
    const size = mesh.isInstancedMesh ? instanceSize(count, code === '3' && count > 240000) : staticBlockSize
    const blocks = bounds(g, size)
    values.push(...ref, size, blocks.length)
    for (const { min, max } of blocks) values.push(min.x, min.y, min.z, max.x, max.y, max.z)
  })
  return new Float32Array(values)
}
