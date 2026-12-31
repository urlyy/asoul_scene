import assert from 'node:assert/strict'
import test from 'node:test'
import { motionResolution } from '../src/motionResolution.js'

test('a busy GPU at refresh rate, a slow display or a single stall keeps full resolution', () => {
  for (const [interval, busy] of [[16.67, true], [20, true], [33, false]]) {
    const sample = motionResolution(3200)
    let now = 0
    for (let i = 0; i < 50; i++) {
      now += i === 3 ? 600 : i === 12 ? 100 : interval
      assert.equal(sample(true, busy, now), 1)
    }
  }
})

test('even very slow GPU completions can reduce the motion buffer', () => {
  const sample = motionResolution(2560)
  for (let i = 0; i < 8; i++) assert.equal(sample(true, true, i * 320), 1)
  assert.equal(sample(true, true, 2560), .75)
})

test('playback limits the first frame, still reacts to pressure and restores on pause', () => {
  const sample = motionResolution(3200)
  assert.equal(sample(true, false, 0, 2560), .8)
  for (let i = 1; i <= 8; i++) sample(true, true, i * 40, 2560)
  assert.equal(sample(false, false, 420), .6)
  assert.equal(sample(false, false, 480), 1)
  assert.equal(sample(true, false, 500), 1)
  assert.equal(motionResolution(1920)(true, false, 0, 2560), 1)
})

test('only sustained motion under pressure reduces resolution, and resting restores it', () => {
  const sample = motionResolution(3200)
  for (let i = 0; i < 8; i++) assert.equal(sample(true, true, i * 50), 1)
  assert.equal(sample(true, true, 400), 1920 / 3200)
  for (let i = 1; i <= 24; i++) assert.equal(sample(true, false, 400 + i * 16), 1920 / 3200)
  assert.equal(sample(false, true, 900), 1920 / 3200)
  assert.equal(sample(false, true, 944), 1)
  for (let i = 0; i < 30; i++) assert.equal(sample(false, true, 1000 + i * 60), 1)
  assert.equal(sample(true, true, 3000), 1)
})

test('sustained overload has a floor and never upscales smaller canvases', () => {
  for (const size of [1280, 1440, 1600, 2560, 3840]) {
    const sample = motionResolution(size)
    for (let i = 0; i < 40; i++) sample(true, true, i * 40)
    assert.equal(sample(true, true, 1600), Math.min(1, 1440 / size))
    assert.equal(sample(false, false, 2000), 1)
  }
})
