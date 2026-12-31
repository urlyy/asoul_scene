import { createOcclusion } from './occlusion.js'
import { Box3, Frustum, Matrix4, Vector3 } from 'three'

const instanceBlockSize = 512 * 3

// Bound consecutive indices so the same buffers, triangle order and depth
// ties can be used from every camera position.
export const splitScene = code => [
  '2', '3', '5', '6', '7', '8', '9', '10', '11', '12', '13', '15', '17', '19', '20', '31', '33',
].includes(code)

// Scene 33 has long streets in many medium-sized batches. Its rotating
// meshes must keep Three's live sphere test, even for whole-object culling.
export function splitThreshold(code, mesh) {
  if (code === '33' && mesh.name.startsWith('33_Pony_')) return null
  if (mesh.isInstancedMesh) return 45000
  return code === '33' ? 60000 : 300000
}
export const staticBlockSize = 128 * 3
export const instanceSize = (count, detailed) => detailed ? instanceBlockSize : 3 * Math.ceil(count / (3 * 32))

// EXT_mesh_gpu_instancing replaces the loader's mesh with a new object.
// Its association can contain only a node index, with no primitive index.
export function primitiveRef(parser, mesh) {
  const ref = parser.associations.get(mesh)
  if (ref?.meshes != null && ref.primitives != null) return [ref.meshes, ref.primitives]
  if (!mesh.isInstancedMesh) return
  const node = ref?.nodes ?? parser.associations.get(mesh.parent)?.nodes
  const id = parser.json.nodes?.[node]?.mesh
  const primitives = parser.json.meshes?.[id]?.primitives
  if (!primitives) return
  if (ref?.nodes != null) return primitives.length === 1 ? [id, 0] : undefined
  if (mesh.parent.children.length === primitives.length) return [id, mesh.parent.children.indexOf(mesh)]
}

// Bind by GLTF primitive before scene-specific setup can replace geometry.
export function readBounds(model, data) {
  if (!data?.length) return
  const records = new Map(), cache = new WeakMap()
  for (let i = 0; i < data.length;) {
    const mesh = data[i++], primitive = data[i++], size = data[i++], count = data[i++]
    if (!Number.isSafeInteger(count) || count <= 0 || i + 6 * count > data.length) return
    records.set(mesh + '/' + primitive, { size, data: data.subarray(i, i + 6 * count) })
    i += 6 * count
  }
  model.scene.traverse(mesh => {
    if (!mesh.isMesh) return
    const ref = primitiveRef(model.parser, mesh)
    const record = ref && records.get(ref.join('/'))
    const g = mesh.geometry
    if (record) cache.set(g, { ...record, index: g.index, position: g.attributes.position })
  })
  return cache
}

export function bounds(g, size, cache) {
  const index = g.index, position = g.attributes.position
  const blocks = []
  const cached = cache?.get(g)
  if (cached?.size === size && cached.index === index && cached.position === position &&
      cached.data.length === 6 * Math.ceil(index.count / size)) {
    for (let i = 0; i < cached.data.length; i += 6) {
      const box = new Box3()
      box.min.fromArray(cached.data, i)
      box.max.fromArray(cached.data, i + 3)
      blocks.push(box)
    }
    return blocks
  }
  const packed = position.array instanceof Float32Array && !position.isInterleavedBufferAttribute &&
    position.itemSize === 3 && !position.normalized && !index.isInterleavedBufferAttribute && !index.normalized
  const point = new Vector3()
  for (let start = 0; start < index.count; start += size) {
    const box = new Box3()
    const end = Math.min(start + size, index.count)
    for (let j = start; j < end; j++) {
      if (packed) {
        const k = index.array[j] * 3, p = position.array
        const x = p[k], y = p[k + 1], z = p[k + 2]
        if (x < box.min.x) box.min.x = x
        if (y < box.min.y) box.min.y = y
        if (z < box.min.z) box.min.z = z
        if (x > box.max.x) box.max.x = x
        if (y > box.max.y) box.max.y = y
        if (z > box.max.z) box.max.z = z
      } else box.expandByPoint(point.fromBufferAttribute(position, index.getX(j)))
    }
    blocks.push(box)
  }
  return blocks
}

function createRanges(mesh, depth, pieces, cache) {
  const g = mesh.geometry, index = g.index
  const size = pieces ? instanceBlockSize : staticBlockSize
  const blocks = pieces ?? bounds(g, size, cache)
  const parents = []
  if (!pieces) {
    for (const box of blocks) box.applyMatrix4(mesh.matrixWorld).expandByScalar(.001)
    for (let i = 0; i < blocks.length; i += 16) {
      const box = new Box3()
      for (let j = i; j < Math.min(blocks.length, i + 16); j++) box.union(blocks[j])
      parents.push(box)
    }
  }
  // Three binds the program, uniforms and VAO for the first run. Its
  // onAfterRender hook still has those bindings, so the remaining runs need
  // only one multi-draw. No copies of the index or vertex buffers per frame.
  const counts = new Int32Array(blocks.length)
  const offsets = new Int32Array(blocks.length)
  const stride = index.array.BYTES_PER_ELEMENT
  let runs = 0, extra = 0
  const instances = pieces && new Int32Array(blocks.length).fill(1)
  const after = mesh.onAfterRender
  mesh.onAfterRender = function (renderer, ...args) {
    if (runs) {
      const gl = renderer.getContext()
      const type = stride === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT
      if (renderer.extensions.has('WEBGL_multi_draw')) {
        const ext = renderer.extensions.get('WEBGL_multi_draw')
        if (instances) {
          ext.multiDrawElementsInstancedWEBGL(gl.TRIANGLES, counts, 0, type, offsets, 0, instances, 0, runs)
        } else ext.multiDrawElementsWEBGL(gl.TRIANGLES, counts, 0, type, offsets, 0, runs)
        renderer.info.update(extra, gl.TRIANGLES, 1)
      } else {
        for (let i = 0; i < runs; i++) {
          if (instances) gl.drawElementsInstanced(gl.TRIANGLES, counts[i], type, offsets[i], 1)
          else gl.drawElements(gl.TRIANGLES, counts[i], type, offsets[i])
          renderer.info.update(counts[i], gl.TRIANGLES, 1)
        }
      }
    }
    after.call(this, renderer, ...args)
  }
  return (frustum, boxes = blocks) => {
    runs = extra = 0
    if (!frustum) {
      g.setDrawRange(0, Infinity)
      return
    }
    let first = -1, last = -1, started = false
    function emit() {
      const start = first * size
      const count = Math.min(index.count, (last + 1) * size) - start
      if (!started) {
        g.setDrawRange(start, count)
        started = true
      } else {
        counts[runs] = count
        offsets[runs++] = start * stride
        extra += count
      }
    }
    for (let i = 0; i < boxes.length; i++) {
      if (!pieces && i % 16 === 0) {
        const parent = parents[i / 16]
        if (!frustum.intersectsBox(parent) || depth?.hidden(parent)) {
          i += 15
          continue
        }
      }
      if (!frustum.intersectsBox(boxes[i])) continue
      if (first < 0) first = i
      // Bridging a short gap is cheaper than another draw.
      if (i - last > 4 && last >= 0) {
        emit()
        first = i
      }
      last = i
    }
    if (first >= 0) emit()
    // A wide view can expose almost every block. In that case avoid the
    // per-range overhead and draw the original contiguous stream.
    if (runs && index.count - g.drawRange.count - extra < runs * size * 8) {
      g.setDrawRange(0, index.count)
      runs = 0
    }
    if (pieces) {
      if (!started) mesh.count = 0
    } else mesh.visible = started
  }
}

// Three culls an entire InstancedMesh by one sphere. Test the individual
// static copies before submitting dense geometry, preserving their order.
export function createCuller(root, { code, split = splitScene(code), occlusion = false, cache, partialInstances = false } = {}) {
  const batches = []
  const shared = new Set(), seen = new Set()
  const parts = new Map()
  if (split) root.traverse(({ geometry }) => {
    if (!geometry) return
    if (seen.has(geometry)) shared.add(geometry)
    seen.add(geometry)
  })
  root.updateMatrixWorld(true)
  const depth = occlusion ? createOcclusion(root) : null
  root.traverse(mesh => {
    if (!mesh.isMesh || !mesh.frustumCulled || mesh.isSkinnedMesh ||
        mesh.morphTargetInfluences || mesh.morphTexture || !mesh.visible) return
    const g = mesh.geometry
    const count = mesh.isInstancedMesh ? mesh.count : 1
    if ((g.index ?? g.attributes.position).count * count < 30000) return
    const threshold = splitThreshold(code, mesh)
    if (threshold === null) return
    if (split && !mesh.isInstancedMesh && !mesh.children.length && !shared.has(g) &&
        g.index?.count > threshold && [2, 4].includes(g.index.array.BYTES_PER_ELEMENT) &&
        g.drawRange.start === 0 && g.drawRange.count === Infinity &&
        !g.groups.length && !Array.isArray(mesh.material) && !mesh.material.wireframe &&
        !mesh.material.transparent && mesh.material.depthWrite) {
      batches.push(createRanges(mesh, depth, null, cache))
      return
    }
    if (!g.boundingBox) g.computeBoundingBox()
    const boxes = []
    const pieces = []
    // Only a dedicated geometry can hold an independent draw range.
    // Reuse the same world-space bounds for whole and partial instances.
    const detailed = partialInstances && split && mesh.isInstancedMesh && !shared.has(g) &&
      g.index?.count > 240000 && [2, 4].includes(g.index.array.BYTES_PER_ELEMENT) &&
      !g.groups.length && g.drawRange.start === 0 && g.drawRange.count === Infinity &&
      !Array.isArray(mesh.material) && !mesh.material.transparent && !mesh.material.wireframe &&
      mesh.material.depthWrite && !mesh.material.displacementMap && !mesh.material.isShaderMaterial
    if (split && mesh.isInstancedMesh && g.index?.count > threshold && !parts.has(g)) {
      parts.set(g, bounds(g, instanceSize(g.index.count, detailed), cache))
    }
    const matrix = new Matrix4()
    for (let i = 0; i < count; i++) {
      if (mesh.isInstancedMesh) mesh.getMatrixAt(i, matrix)
      matrix.premultiply(mesh.matrixWorld)
      boxes.push(g.boundingBox.clone().applyMatrix4(matrix).expandByScalar(.001))
      if (parts.has(g)) pieces.push(parts.get(g).map(b => b.clone().applyMatrix4(matrix).expandByScalar(.001)))
    }
    if (!mesh.isInstancedMesh) {
      if (!mesh.children.length) batches.push(f => { mesh.visible = f.intersectsBox(boxes[0]) })
      return
    }
    // Keep Three's coarse bounds independent of the compacted draw list.
    mesh.computeBoundingSphere()
    const clip = detailed && count ? createRanges(mesh, null, pieces[0]) : null
    const streams = [mesh.instanceMatrix, mesh.instanceColor].filter(Boolean)
      .map(attr => ({ attr, original: attr.array.slice() }))
    const ids = Int32Array.from(boxes, (_, i) => i)
    batches.push(f => {
      let used = 0, changed = false
      for (let i = 0; i < count; i++) {
        if (!f.intersectsBox(boxes[i]) || depth?.hidden(boxes[i])) continue
        if (pieces.length && !pieces[i].some(b => f.intersectsBox(b) && !depth?.hidden(b))) continue
        if (ids[used] !== i) {
          for (const { attr, original } of streams) {
            const n = attr.itemSize
            attr.array.set(original.subarray(i * n, (i + 1) * n), used * n)
          }
          ids[used] = i
          changed = true
        }
        used++
      }
      mesh.count = used
      // With multiple visible copies the same index range would be applied
      // to every copy, including those facing a different direction.
      if (clip) clip(used === 1 ? f : null, pieces[ids[0]])
      if (changed) for (const { attr } of streams) attr.needsUpdate = true
    })
  })
  const frustum = new Frustum(), clip = new Matrix4()
  return (camera, width, height) => {
    camera.updateMatrixWorld()
    clip.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    // Allow two pixels on each edge for all subpixel accumulation taps.
    for (let i = 0; i < 16; i += 4) {
      clip.elements[i] *= width / (width + 4)
      clip.elements[i + 1] *= height / (height + 4)
    }
    frustum.setFromProjectionMatrix(clip, camera.coordinateSystem, camera.reversedDepth)
    if (depth) depth.update(clip, camera)
    for (const update of batches) update(frustum)
  }
}
