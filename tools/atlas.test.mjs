import assert from 'node:assert/strict'
import test from 'node:test'
import { BufferGeometry, Float32BufferAttribute } from 'three'
import { atlasEdges } from '../src/atlas.js'

function panel() {
  const g = new BufferGeometry()
  g.setAttribute('position', new Float32BufferAttribute([
    0, 0, 0, 1, 1, 0, 0, 1, 0,
    1, 1, 0, 0, 0, 0, 1, 0, 0,
  ], 3))
  g.setAttribute('uv', new Float32BufferAttribute([
    .125, .5, .375, .5, .25, .375,
    .5, .75, .75, .75, .625, .625,
  ], 2))
  g.setIndex([2, 0, 1, 4, 5, 3])
  return g
}

test('opposite island rows meet at corresponding points even after index rotation', () => {
  const g = panel()
  const links = atlasEdges(g)
  for (let i = 0; i < 6; i++) {
    assert.equal(links.getX(i), .875)
    assert.equal(links.getY(i), i < 3 ? .5 : .75)
    assert.equal(links.getZ(i), i < 3 ? .75 : .5)
  }
  const uv = g.attributes.uv
  for (const [a, b] of [[0, 4], [1, 3]]) {
    assert.equal(links.getX(a) - uv.getX(a), uv.getX(b))
  }
  assert.deepEqual(Array.from(g.index.array), [2, 0, 1, 4, 5, 3])
})

test('creases, coincident faces, disconnected edges and singular faces stay separate', () => {
  for (const corner of [[1, 0, .2], [0, 1, 0], [.5, .5, 0]]) {
    const g = panel()
    g.attributes.position.setXYZ(5, ...corner)
    assert.equal(atlasEdges(g), undefined)
  }
  const g = panel()
  g.attributes.position.setZ(4, .001)
  assert.equal(atlasEdges(g), undefined)
})

test('shared vertices, overlapping islands and different texel densities are skipped', () => {
  const g = panel()
  g.setIndex([0, 1, 2, 1, 0, 5])
  assert.equal(atlasEdges(g), undefined)
  const overlap = panel()
  overlap.attributes.uv.setXY(3, .125, .5).setXY(4, .375, .5).setXY(5, .25, .375)
  assert.equal(atlasEdges(overlap), undefined)
  const scaled = panel()
  scaled.attributes.uv.setX(4, .875)
  assert.equal(atlasEdges(scaled), undefined)
})
