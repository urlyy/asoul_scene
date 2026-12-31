import assert from 'node:assert/strict'
import test from 'node:test'
import { createFrameQueue } from '../src/frameQueue.js'

function setup() {
  const fences = [], deleted = []
  const gl = {
    TIMEOUT_EXPIRED: 1,
    fenceSync() {
      const fence = { ready: false }
      fences.push(fence)
      return fence
    },
    clientWaitSync(fence, flags, timeout) {
      assert.equal(flags, 0)
      assert.equal(timeout, 0)
      return fence.ready ? 0 : gl.TIMEOUT_EXPIRED
    },
    deleteSync(fence) { deleted.push(fence) },
  }
  return { gl, fences, deleted, queue: createFrameQueue(gl) }
}

test('a fast GPU never loses an animation frame', () => {
  const { queue, fences, deleted } = setup()
  for (let i = 0; i < 40; i++) {
    if (i) fences[i-1].ready = true
    assert.equal(queue.canDraw(true, i * 8), true)
    assert.equal(queue.busy, false)
    queue.submitted(i * 8 + 1)
  }
  queue.dispose()
  assert.deepEqual(deleted, fences)
})

test('a skipped callback counts as pressure when both fences finish together', () => {
  const { queue, fences } = setup()
  queue.submitted(0)
  queue.submitted(16)
  assert.equal(queue.canDraw(true, 32), false)
  for (const fence of fences) fence.ready = true
  assert.equal(queue.canDraw(true, 64), true)
  assert.equal(queue.busy, true)
  queue.submitted(65)
  fences[2].ready = true
  assert.equal(queue.canDraw(true, 80), true)
  assert.equal(queue.busy, false)
})

test('slow frames overlap without queuing a whole extra frame of motion', () => {
  const { queue, fences, deleted } = setup()
  const draw = now => {
    if (!queue.canDraw(true, now)) return false
    queue.submitted(now + 1)
    return true
  }
  assert.ok(draw(0))
  assert.ok(draw(16))
  assert.equal(draw(32), false)
  fences[0].ready = true
  assert.ok(draw(80))
  fences[1].ready = true
  assert.equal(draw(160), false)
  assert.equal(draw(176), false)
  // Enough time remains to submit the newest pose before the next completion.
  assert.ok(draw(224))
  assert.equal(draw(232), false)
  fences[2].ready = true
  assert.equal(draw(240), false)
  assert.ok(queue.canDraw(false, 240), 'stationary refinement may continue immediately')
  fences[3].ready = true
  assert.ok(draw(256), 'an empty queue must never wait')
  queue.dispose()
  assert.deepEqual(deleted, fences)
})

test('context loss and unavailable fences do not stall future frames', () => {
  const { queue, gl, fences, deleted } = setup()
  queue.submitted(10)
  queue.submitted(20)
  queue.reset()
  assert.ok(queue.canDraw(true, 30))
  gl.fenceSync = () => null
  for (const t of [30, 50, 70, 500]) {
    queue.submitted(t)
    assert.ok(queue.canDraw(true, t + 1))
  }
  queue.dispose()
  assert.equal(fences.length, 2)
  assert.equal(deleted.length, 0)
})
