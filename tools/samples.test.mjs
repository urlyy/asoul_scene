import assert from 'node:assert/strict'
import test from 'node:test'
import { sceneSamples } from '../src/lighting.js'

function context(color, depth, floatDepth = []) {
  const formats = [color, depth, floatDepth]
  return {
    RGBA16F: 0, DEPTH_COMPONENT24: 1, DEPTH_COMPONENT32F: 2,
    RENDERBUFFER: 3, SAMPLES: 4,
    getInternalformatParameter(target, format, parameter) {
      assert.equal(target, this.RENDERBUFFER)
      assert.equal(parameter, this.SAMPLES)
      return formats[format] && new Int32Array(formats[format])
    },
  }
}

test('HDR targets use at most four samples supported by both attachments', () => {
  assert.equal(sceneSamples(context([8, 4, 2], [8, 4, 2])), 4)
  assert.equal(sceneSamples(context([4, 2], [2])), 2)
  assert.equal(sceneSamples(context([2], [4, 2])), 2)
})

test('missing or incompatible sample counts disable MSAA', () => {
  assert.equal(sceneSamples(context([], [4, 2])), 0)
  assert.equal(sceneSamples(context([4, 2], null)), 0)
  assert.equal(sceneSamples(context([4], [2])), 0)
})

test('reversed depth uses the floating-point depth attachment', () => {
  const gl = context([4, 2], [4], [2])
  assert.equal(sceneSamples(gl), 4)
  assert.equal(sceneSamples(gl, true), 2)
  assert.equal(sceneSamples(context([4], [4], []), true), 0)
})
