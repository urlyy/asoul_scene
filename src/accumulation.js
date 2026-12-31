import { DepthTexture, FloatType, HalfFloatType, ShaderMaterial, WebGLRenderTarget } from 'three'
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js'
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js'

// Rotated subpixel pairs in sixteenths of a pixel. Both the first four and
// the full set are centred, even with an off-axis Blender camera.
const taps = [
  [-3, -1], [3, 1], [-1, 3], [1, -3],
  [-7, 5], [7, -5], [5, 7], [-5, -7],
]

export function createAccumulation(renderer, world, camera, composer) {
  const canvas = renderer.domElement
  const supported = renderer.extensions.has('EXT_color_buffer_float')
  const output = composer ? composer.passes.at(-1) : new OutputPass()
  // The last pass writes to the canvas. Never allocate a second full-size
  // MSAA colour/depth target just to swap it into the next frame.
  output.needsSwap = false
  output.renderToScreen = true

  const sample = new WebGLRenderTarget(1, 1, { type: HalfFloatType })
  if (renderer.capabilities.reversedDepthBuffer) sample.depthTexture = new DepthTexture(1, 1, FloatType)
  const average = new WebGLRenderTarget(1, 1, { type: HalfFloatType, depthBuffer: false })
  const blend = new FullScreenQuad(new ShaderMaterial({
    depthWrite: false, depthTest: false, transparent: true,
    uniforms: { frame: { value: sample.texture }, weight: { value: 1 } },
    vertexShader: /* glsl */ `
      varying vec2 coord;
      void main() {
        coord = uv;
        gl_Position = vec4(position.xy, 0., 1.);
      }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D frame;
      uniform float weight;
      varying vec2 coord;
      void main() {
        gl_FragColor = vec4(texture2D(frame, coord).rgb, weight);
      }`,
  }))

  let count, start
  function begin(animated) {
    count = 0
    start = performance.now() + 100
    canvas.toggleAttribute('data-resolved', animated || !supported)
  }

  function refine() {
    if (canvas.hasAttribute('data-resolved') || document.hidden || performance.now() < start) return
    const { width, height } = canvas
    sample.setSize(width, height)
    average.setSize(width, height)
    const [x, y] = taps[count]
    const p = camera.projectionMatrix.elements
    const shiftX = p[8], shiftY = p[9]
    const autoClear = renderer.autoClear
    try {
      p[8] += x / (8 * width)
      p[9] += y / (8 * height)
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
      renderer.setRenderTarget(sample)
      renderer.render(world, camera)
      // Blend in linear light. Weight 1 on the first sample replaces every
      // pixel, so a previous camera position can never bleed into this one.
      renderer.setRenderTarget(average)
      renderer.autoClear = false
      blend.material.uniforms.weight.value = 1 / (count + 1)
      blend.render(renderer)
    } finally {
      p[8] = shiftX
      p[9] = shiftY
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
      renderer.autoClear = autoClear
      renderer.setRenderTarget(null)
    }

    // Keep the sharp live preview on screen while sampling. Composite glare
    // once from the resolved HDR pixels, then apply the scene's colour grade.
    if (++count < taps.length) return true
    if (composer) composer.passes[1].render(renderer, null, average)
    output.render(renderer, null, average)
    canvas.toggleAttribute('data-resolved', true)
    return true
  }
  // These full-resolution buffers are only used for stills. Free their
  // attachments while navigating under pressure, retaining the JS handles.
  function release() {
    sample.setSize(1, 1)
    average.setSize(1, 1)
  }
  return { begin, refine, release }
}
