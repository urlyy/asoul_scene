import assert from 'node:assert/strict'
import test from 'node:test'
import {
  Box3, BufferGeometry, DoubleSide, Float32BufferAttribute, Group, InstancedMesh,
  Matrix4, Mesh, MeshBasicMaterial, PerspectiveCamera, Vector3,
} from 'three'
import { bounds, createCuller, readBounds, staticBlockSize } from '../src/culling.js'
import { createOcclusion } from '../src/occlusion.js'

// Reuse two triangles so the tests exercise the actual subdivision threshold
// without depending on local models or uploading any buffers.
function strips() {
  const g = new BufferGeometry()
  g.setAttribute('position', new Float32BufferAttribute([
    -1, -1, -5, 1, -1, -5, 0, 1, -5,
    -1, -1, 5, 1, -1, 5, 0, 1, 5,
  ], 3))
  const ids = []
  for (let i = 0; i < 1025; i++) {
    const start = i >= 256 && i < 768 ? 3 : 0
    for (let j = 0; j < 128; j++) ids.push(start, start + 1, start + 2)
  }
  g.setIndex(ids)
  return g
}

test('ordered index runs survive a complete turn, including the final short parent', () => {
  const g = strips(), mesh = new Mesh(g, new MeshBasicMaterial())
  const camera = new PerspectiveCamera(60, 1, .1, 100)
  const cull = createCuller(mesh, { split: true })
  const block = 128 * 3
  for (const multi of [true, false]) {
    const calls = []
    const gl = {
      UNSIGNED_SHORT: 5123, TRIANGLES: 4,
      drawElements: (mode, count, type, offset) => calls.push([mode, count, type, offset]),
      multiDrawElementsWEBGL(mode, counts, i, type, offsets, j, runs) {
        for (let k = 0; k < runs; k++) this.drawElements(mode, counts[i+k], type, offsets[j+k])
      },
    }
    const renderer = {
      getContext: () => gl, extensions: { has: () => multi, get: () => gl },
      info: { update() {} },
    }
    camera.rotation.y = 0
    cull(camera, 1024, 1024)
    assert.deepEqual(g.drawRange, { start: 0, count: 256 * block })
    mesh.onAfterRender(renderer)
    assert.deepEqual(calls, [[4, 257 * block, 5123, 2 * 768 * block]])
    camera.rotation.y = Math.PI
    cull(camera, 1024, 1024)
    assert.deepEqual(g.drawRange, { start: 256 * block, count: 512 * block })
    mesh.onAfterRender(renderer)
    assert.equal(calls.length, 1)
    camera.rotation.y = Math.PI / 2
    cull(camera, 1024, 1024)
    assert.equal(mesh.visible, false)
  }
})

test('a wall hides only fully covered bounds and is recomputed after crossing it', () => {
  const wall = new BufferGeometry()
  wall.setAttribute('position', new Float32BufferAttribute([-6,-6,-4, 6,-6,-4, 0,6,-4], 3))
  wall.setIndex([0,1,2])
  const material = new MeshBasicMaterial({ side: DoubleSide })
  material.userData.surface = true
  const mesh = new Mesh(wall, material)
  const camera = new PerspectiveCamera(60, 1, .1, 100)
  const depth = createOcclusion(mesh)
  const box = new Box3(new Vector3(-1,-1,-9), new Vector3(1,1,-7))
  depth.update(camera.projectionMatrix, camera)
  assert.equal(depth.hidden(box), true)
  assert.equal(depth.hidden(new Box3(new Vector3(-1,-1,-6), new Vector3(1,1,-3))), false)
  // A corner outside the triangle, a box crossing the eye and a box wholly
  // outside the grid must not be declared occluded.
  for (const [lo, hi] of [
    [[2, 2, -10], [5, 5, -9]],
    [[-1, -1, -10], [1, 1, 1]],
    [[-100, -5, -10], [-90, 5, -9]],
  ]) {
    assert.equal(depth.hidden(new Box3(new Vector3(...lo), new Vector3(...hi))), false)
  }
  camera.position.z = -5
  camera.updateMatrixWorld()
  depth.update(new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera)
  assert.equal(depth.hidden(box), false)
  material.transparent = true
  assert.equal(createOcclusion(mesh), null)
})

test('shared geometry retains the original draw range and instance transforms', () => {
  const root = new Group(), geometry = strips()
  const copies = new InstancedMesh(geometry, new MeshBasicMaterial(), 2)
  copies.setMatrixAt(0, new Matrix4().makeTranslation(100, 0, -10))
  copies.setMatrixAt(1, new Matrix4().makeTranslation(0, 0, -10))
  root.add(copies, new Mesh(geometry, new MeshBasicMaterial()))
  const original = copies.instanceMatrix.array.slice()
  const camera = new PerspectiveCamera(60, 1, .1, 300)
  const cull = createCuller(root, { split: true, partialInstances: true })
  cull(camera, 1024, 1024)
  assert.equal(copies.count, 1)
  camera.position.z = 200
  cull(camera, 1024, 1024)
  assert.equal(copies.count, 2)
  assert.deepEqual(copies.instanceMatrix.array, original)
  assert.equal(geometry.drawRange.count, Infinity)
})

test('33 splits medium batches but leaves rotating geometry to the live camera', () => {
  const root = new Group(), camera = new PerspectiveCamera(60, 1, .1, 100)
  const street = new Mesh(strips(), new MeshBasicMaterial())
  street.geometry.setIndex(Array.from(street.geometry.index.array.subarray(0, 512 * staticBlockSize)))
  const rotating = new Mesh(street.geometry.clone(), street.material)
  rotating.name = '33_Pony_3_Paint'
  root.add(street, rotating)
  const cull = createCuller(root, { code: '33' })
  cull(camera, 3200, 1800)
  assert.deepEqual(street.geometry.drawRange, { start: 0, count: 256 * staticBlockSize })
  assert.deepEqual(rotating.geometry.drawRange, { start: 0, count: Infinity })
  rotating.rotation.y = camera.rotation.y = Math.PI / 2
  cull(camera, 3200, 1800)
  assert.equal(street.visible, false)
  assert.equal(rotating.visible, true)
  assert.equal(rotating.frustumCulled, true)
  assert.deepEqual(rotating.geometry.drawRange, { start: 0, count: Infinity })
})

test('a partial instance uses the surviving transform and reverts to full batches', () => {
  for (const multi of [true, false]) {
    const root = new Group(), g = strips()
    const copies = new InstancedMesh(g, new MeshBasicMaterial(), 2)
    copies.setMatrixAt(0, new Matrix4().makeTranslation(100, 0, -1))
    copies.setMatrixAt(1, new Matrix4().makeScale(-1, 1, 1))
    root.add(copies)
    const camera = new PerspectiveCamera(60, 1, .1, 300)
    const cull = createCuller(root, { split: true, partialInstances: true })
    const calls = []
    const gl = {
      UNSIGNED_SHORT: 5123, TRIANGLES: 4,
      drawElementsInstanced(mode, count, type, offset, n) {
        calls.push([mode, count, type, offset, n])
      },
      multiDrawElementsInstancedWEBGL(mode, counts, i, type, offsets, j, instances, k, runs) {
        for (let r = 0; r < runs; r++) {
          this.drawElementsInstanced(mode, counts[i+r], type, offsets[j+r], instances[k+r])
        }
      },
    }
    const renderer = {
      getContext: () => gl, extensions: { has: () => multi, get: () => gl },
      info: { update() {} },
    }
    const block = 128 * 3
    cull(camera, 1024, 1024)
    assert.equal(copies.count, 1)
    for (let frame = 0; frame < 2; frame++) {
      assert.deepEqual(g.drawRange, { start: 0, count: 256 * block })
      copies.onAfterRender(renderer)
      assert.deepEqual(calls.pop(), [4, 257 * block, 5123, 2 * 768 * block, 1])
    }
    camera.position.z = 200
    cull(camera, 1024, 1024)
    assert.equal(copies.count, 2)
    assert.deepEqual(g.drawRange, { start: 0, count: Infinity })
    copies.onAfterRender(renderer)
    assert.equal(calls.length, 0)
  }
})

test('cached primitive bounds match indexed geometry and reject replaced or truncated data', () => {
  const g = strips(), mesh = new Mesh(g, new MeshBasicMaterial())
  const model = { scene: mesh, parser: { associations: new Map([[mesh, { meshes: 2, primitives: 1 }]]) } }
  const data = new Float32Array(4 + 6 * 1025)
  data.set([2, 1, staticBlockSize, 1025])
  for (let i = 0; i < 1025; i++) {
    const z = i >= 256 && i < 768 ? 5 : -5
    data.set([-1, -1, z, 1, 1, z], 4 + i * 6)
  }
  const cache = readBounds(model, data)
  assert.ok(cache.has(g))
  assert.deepEqual(bounds(g, staticBlockSize, cache), bounds(g, staticBlockSize))
  assert.equal(readBounds(model, data.subarray(0, -1)), undefined)
  g.setIndex([3, 4, 5])
  assert.equal(bounds(g, staticBlockSize, cache)[0].min.z, 5)
})

test('GPU instances use the GLTF node reference when the loader replaces a mesh', () => {
  const g = strips(), mesh = new InstancedMesh(g, new MeshBasicMaterial(), 1)
  const parser = {
    associations: new Map([[mesh, { nodes: 0 }]]),
    json: { nodes: [{ mesh: 1 }], meshes: [{}, { primitives: [{}] }] },
  }
  const data = new Float32Array([1, 0, g.index.count, 1, -1, -1, -5, 1, 1, 5])
  const cache = readBounds({ scene: mesh, parser }, data)
  assert.ok(cache.has(g))
  assert.deepEqual(bounds(g, g.index.count, cache), bounds(g, g.index.count))
})
