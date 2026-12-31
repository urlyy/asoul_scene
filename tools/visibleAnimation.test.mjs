import assert from 'node:assert/strict'
import test from 'node:test'
import { Group, Mesh, PerspectiveCamera, PlaneGeometry } from 'three'
import { setupSummer } from '../src/summer.js'
import { setupMill } from '../src/scene31.js'

test('30 stops background redraws offscreen and restores the current phase on return', t => {
  let now = 200
  t.mock.method(performance, 'now', () => now)
  const scene = new Group(), display = new Mesh(new PlaneGeometry(2, 1))
  display.name = 'Broadcast'
  scene.add(display)
  scene.position.z = -5
  const camera = new PerspectiveCamera(50, 1, .01, 100)
  const animate = setupSummer({ scene })
  const shader = { uniforms: {}, vertexShader: '', fragmentShader: '' }
  display.material.onBeforeCompile(shader)
  assert.equal(animate(camera, true), true)
  now += 31
  assert.equal(animate(camera, false), false)
  now++
  assert.equal(animate(camera, false), true)
  camera.rotation.y = Math.PI
  assert.equal(animate(camera, true), true)
  now += 10000
  assert.equal(animate(camera, false), false)
  now += 100
  assert.equal(animate(camera, false), false)
  camera.rotation.y = 0
  assert.equal(animate(camera, true), true)
  assert.equal(shader.uniforms.phase.value, (10132 / 10067) % 1)
})

test('31 keeps the entire orbit active near the frame edge and sleeps beyond it', t => {
  let now = 0
  t.mock.method(performance, 'now', () => now)
  const scene = new Group(), wheel = new Mesh(new PlaneGeometry(4, .1))
  wheel.geometry.translate(1.21, 19.705, -60.6)
  wheel.name = 'Sails_Paint'
  scene.add(wheel)
  const animate = setupMill({ scene })
  const camera = new PerspectiveCamera(10, 1, .01, 100)
  // The horizontal blade is out of view but can rotate into the frame.
  camera.position.copy(wheel.position)
  camera.position.z += 10
  camera.position.y += 2
  assert.equal(animate(camera, true), true)
  now = 30
  assert.equal(animate(camera, false), true)
  camera.zoom = 2
  camera.position.y += .6
  camera.updateProjectionMatrix()
  assert.equal(animate(camera, true), true)
  now = 9000
  assert.equal(animate(camera, false), false)
  camera.zoom = 1
  camera.updateProjectionMatrix()
  assert.equal(animate(camera, true), true)
  assert.ok(Math.abs(wheel.rotation.z - 99 * Math.PI / 180) < 1e-10)
})
