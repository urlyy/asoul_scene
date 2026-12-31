import {
  Color, DirectionalLight, HemisphereLight, MathUtils, PerspectiveCamera,
  Scene, Vector3, WebGLRenderer,
} from 'three'
import { createDecoder, modelLoader } from './model.js'
import { applyLighting, createBloom, sceneSamples, stabilizeEdges } from './lighting.js'
import { createCuller, readBounds } from './culling.js'
import { createFrameQueue } from './frameQueue.js'
import { motionResolution } from './motionResolution.js'
import { createAccumulation } from './accumulation.js'
import { applyIrradiance, loadIrradiance } from './irradiance.js'

const setup = {
  2: () => import('./street.js'),
  5: () => import('./shore.js'),
  6: () => import('./globes.js'),
  11: () => import('./pond.js'),
  12: () => import('./lounge.js'),
  13: () => import('./camp.js'),
  15: () => import('./trees.js'),
  16: () => import('./lobby.js'),
  19: () => import('./windowRoom.js'),
  20: () => import('./bar.js'),
  22: () => import('./terrace.js'),
  23: () => import('./undersea.js'),
  24: () => import('./zhijiang.js'),
  25: () => import('./moongate.js'),
  27: () => import('./gunshot.js'),
  28: () => import('./swing.js'),
  29: () => import('./mirror.js'),
  30: () => import('./summer.js'),
  31: () => import('./scene31.js'),
  32: () => import('./scene32.js'),
  33: () => import('./scene33.js'),
}

// Start independent requests during model transfer. The normal setup calls
// reuse the module cache and still handle errors at the point of use.
export function preloadScene(code, signal) {
  loadIrradiance(code)?.catch(() => {})
  setup[code]?.().then(module => {
    if (!signal?.aborted) return module.preloadMaps?.(signal)
  }).catch(() => {})
  if (signal) return createDecoder(signal)
}

const reference = 16 / 9
const pitchLimit = Math.PI / 2 - 0.002

function lighting(world, preset) {
  if (preset === 'surface') return
  const piano = preset === 'piano'
  const sky = new HemisphereLight(0xffffff, 0xbec9ea, piano ? 2.22 : 1.9)
  const key = new DirectionalLight(0xfff1dd, piano ? 1.55 : 2)
  key.position.set(.2, 1, 1)
  world.add(sky, key)
}

function supportsReversedDepth(gl) {
  if (!gl.getExtension('EXT_clip_control') || !gl.getExtension('EXT_color_buffer_float')) return false
  // Prefer the floating-point depth attachment when it preserves coverage.
  return sceneSamples(gl, true) >= sceneSamples(gl)
}

function createRenderer(canvas, bloom, auxiliaryCamera, offscreen, hardwareDepth) {
  // HDR, refraction and depth of field use a multisampled scene target.
  // Only the final full-screen pass needs to draw directly to the canvas.
  const context = (element, direct) => element.getContext('webgl2', {
    antialias: direct, depth: direct, alpha: false, powerPreference: 'high-performance',
  })
  let gl = context(canvas, !bloom && !offscreen)
  if (bloom && !gl?.getExtension('EXT_color_buffer_float')) {
    // Context attributes are immutable. Restore native MSAA and depth for
    // direct rendering when this device cannot allocate the HDR target.
    gl?.getExtension('WEBGL_lose_context')?.loseContext()
    const direct = canvas.cloneNode(false)
    gl = context(direct, true)
    if (gl) canvas.replaceWith(direct)
    canvas = direct
  }
  if (!gl) throw new Error('WebGL 2 unavailable')
  // Hardware depth testing can reject hidden fragments before running their
  // lighting shaders. Only switch with a floating point depth attachment.
  // Keep the existing convention for reflection and shadow cameras.
  const reversed = Boolean(bloom && !auxiliaryCamera && supportsReversedDepth(gl))
  // Multisampled lane markings in 33 need an individual depth per sample.
  // Use native interpolation on 24-bit targets to avoid writing gl_FragDepth
  // once for a whole pixel where a thin stripe meets the road at a low angle.
  const native = hardwareDepth && gl.getParameter(gl.DEPTH_BITS) >= 24
  return new WebGLRenderer({
    canvas, context: gl, reversedDepthBuffer: reversed, logarithmicDepthBuffer: !reversed && !native,
  })
}

export async function createViewer(element, scene, buffer, { calibration = false, signal, bounds, decoder = createDecoder(signal) } = {}) {
  let model
  try {
    signal?.throwIfAborted()
    model = await modelLoader(decoder).parseAsync(buffer, '')
  } finally {
    decoder.dispose()
  }
  signal?.throwIfAborted()
  const cache = readBounds(model, bounds?.data)
  const bloom = await applyLighting(model, scene)
  signal?.throwIfAborted()
  const extras = await setup[scene.code]?.()
  signal?.throwIfAborted()
  const planarReflection = ['11', '24', '25', '27', '29'].includes(scene.code)
  const auxiliaryCamera = planarReflection || scene.code === '6' || model.scene.userData.relight
  const offscreen = Boolean(extras?.setupUndersea || extras?.createCoastLens)
  const renderer = createRenderer(element, bloom, auxiliaryCamera, offscreen, scene.code === '33')
  const canvas = renderer.domElement
  const gl = renderer.getContext()
  const queue = createFrameQueue(gl)
  canvas.addEventListener('webglcontextlost', queue.reset, { signal })
  const world = new Scene()
  world.background = new Color(scene.background ?? '#54608a')
  lighting(world, scene.lighting)
  world.add(model.scene)
  if (model.scene.userData.relight) (await import('./relight.js')).relight(model.scene, renderer)
  signal?.throwIfAborted()
  extras?.setupStreet?.(model)
  const lounge = extras?.setupLounge?.(model)
  extras?.setupCamp?.(model)
  extras?.setupTrees?.(model)
  if (extras?.setupLobby) await extras.setupLobby(model, world, renderer)
  extras?.setupWindowRoom?.(model)
  extras?.setupBar?.(model)
  extras?.setupTerrace?.(model, world, renderer, scene.far)
  const maxAnisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy())
  model.scene.traverse(node => {
    if (node.material?.map && !node.material.userData.surface) node.material.map.anisotropy = maxAnisotropy
  })
  if (extras?.setupPond) await extras.setupPond(model, world, renderer, cache)
  const stageFloor = extras?.setupGunshot?.(model, renderer)
  const lake = extras?.setupMirror?.(model, renderer)
  const undersea = extras?.setupUndersea?.(model, world, renderer)
  const lensPass = undersea ?? extras?.createCoastLens?.(renderer, world)
  const animate = extras?.setupShore?.(model) ?? undersea?.animate
    ?? lounge
    ?? extras?.setupMoongate?.(model, world, renderer)
    ?? extras?.setupStation?.(model, world, renderer)
    ?? extras?.setupSwing?.(model, world, renderer)
    ?? lake?.animate
    ?? extras?.setupSummer?.(model)
    ?? extras?.setupMill?.(model)
    ?? extras?.setup32?.(model, world, renderer, signal)
    ?? extras?.setup33?.(model)
  if (!calibration) await applyIrradiance(model.scene, scene.code)
  signal?.throwIfAborted()
  stabilizeEdges(model)
  extras?.setupGlobes?.(model.scene, world, renderer, scene.far)
  // A main-camera list cannot be reused for reflections. Scene 11 sets
  // up per-pass culling in setupPond instead.
  const cull = planarReflection ? null : createCuller(model.scene, {
    cache, code: scene.code,
    // The stadium's dense foliage gained no sustained FPS from extra runs.
    partialInstances: scene.code === '3',
    occlusion: renderer.capabilities.reversedDepthBuffer && ['2', '15'].includes(scene.code),
  })
  const initial = scene.camera
  const camera = new PerspectiveCamera(initial.fov, reference, scene.near ?? .015, scene.far ?? 1000)
  const composer = bloom && createBloom(renderer, world, camera, scene.code)
  // Refinement renders the raw world. It would replace the lens image
  // when the animated water goes out of view and the camera stops.
  const accumulation = lensPass ? null : createAccumulation(renderer, world, camera, composer)
  const slowSlides = scene.code === '33' && renderer.extensions.has('EXT_color_buffer_float')
  camera.rotation.order = 'YXZ'
  const direction = new Vector3()
  const startLens = 18 / (reference * Math.tan(MathUtils.degToRad(initial.fov / 2)))
  const min = Math.min(14, startLens), max = Math.max(180, startLens)
  const [dx, dy] = initial.shift ?? [0, 0]
  let lens = startLens
  let dirty = true
  let width, height, resolution, renderScale

  function invalidate() {
    dirty = true
    canvas.removeAttribute('data-resolved')
  }

  // Blender's horizontal sensor fit expresses both shifts as fractions of the
  // frame width. Preserve the composition on wide screens and crop on portrait.
  function projection() {
    const aspect = width / height
    const fit = Math.max(aspect, reference / 1.15)
    camera.fov = MathUtils.radToDeg(2 * Math.atan(18 / (lens * fit)))
    camera.setViewOffset(aspect, 1, dx * fit, -dy * fit, aspect, 1)
    invalidate()
  }

  // Keep the projection and controls tied to the full viewport. Resize
  // every dependent target together, before drawing the new frame.
  function setRenderScale(scale) {
    renderScale = scale
    const w = Math.max(1, Math.round(width * scale))
    const h = Math.max(1, Math.round(height * scale))
    renderer.setSize(w, h, false)
    stageFloor?.resize(w, h)
    lake?.resize(w, h)
    if (composer) composer.setSize(w, h)
    if (scale < 1) accumulation?.release()
    invalidate()
  }
  function resize() {
    // Subpixel lettering, foliage, slim rails and lights can flicker during
    // movement, before the stationary accumulation pass can help.
    const extent = Math.max(innerWidth, innerHeight)
    const fineLines = ['1', '2', '3', '5', '6', '7', '8', '9', '11', '12', '13', '14',
      '15', '16', '17', '18', '19', '20', '22', '23', '24', '25', '26', '27', '28', '29', '30', '31', '32', '33'].includes(scene.code)
    // Reeds, blades and thin roadside signs are only a few pixels wide.
    const target = ['12', '29', '31', '33'].includes(scene.code) ? 3200 : 2560
    const ratio = fineLines ? Math.max(devicePixelRatio, target / extent) : devicePixelRatio
    const scale = Math.min(ratio, 2, 3840 / extent)
    width = Math.max(1, Math.round(innerWidth * scale))
    height = Math.max(1, Math.round(innerHeight * scale))
    resolution = motionResolution(Math.max(width, height))
    setRenderScale(1)
    projection()
  }
  function setPose(pose) {
    camera.position.fromArray(pose.position)
    camera.quaternion.fromArray(pose.quaternion).normalize()
    lens = 18 / (reference * Math.tan(MathUtils.degToRad(pose.fov / 2)))
    projection()
  }
  const route = extras?.createRoute?.(setPose, animate, canvas)
  function reset() {
    route?.reset()
    camera.position.fromArray(initial.position)
    camera.quaternion.fromArray(initial.quaternion).normalize()
    lens = startLens
    projection()
  }
  function zoom(amount) {
    lens = MathUtils.clamp(lens * Math.exp(amount), min, max)
    projection()
  }
  function rotate(yaw, pitch) {
    camera.rotation.y += yaw
    camera.rotation.x = MathUtils.clamp(camera.rotation.x + pitch, -pitchLimit, pitchLimit)
    invalidate()
  }
  function drag(x, y) {
    const rad = MathUtils.degToRad(camera.fov) / canvas.clientHeight
    rotate(-x * rad, -y * rad)
  }
  function move(side, up, forward, distance) {
    direction.set(side, 0, -forward).applyQuaternion(camera.quaternion)
    direction.y += up
    direction.clampLength(0, 1)
    camera.position.addScaledVector(direction, distance)
    invalidate()
  }
  function render() {
    route?.tick()
    // Leave dirty set while the GPU is busy so the latest input wins.
    const now = performance.now()
    if (gl.isContextLost() || !queue.canDraw(dirty, now)) return
    // The first cut in 33 reveals a much larger view. Avoid allocating
    // its supersampled frame alongside the newly visible textures.
    const scale = resolution(dirty, queue.busy, now, route?.playing ? 2560 : undefined)
    if (scale !== renderScale) setRenderScale(scale)
    if (animate ? !animate(camera, dirty) : !dirty) {
      if (dirty || renderScale < 1 || !accumulation?.refine()) return
    } else {
      // When only the two prints change, leave the last resolved frame in
      // place until the next one is ready. A raw redraw would make the
      // whole skyline lose its stationary antialiasing every eight seconds.
      if (!dirty && slowSlides) {
        accumulation.begin(false)
        return
      }
      if (dirty) cull?.(camera, canvas.width, canvas.height)
      if (lensPass) lensPass.render(camera)
      else if (composer) composer.render()
      else renderer.render(world, camera)
      // Animated shoreline samples must stay separate from static samples.
      if (renderScale === 1) {
        if (lensPass) canvas.toggleAttribute('data-resolved', true)
        else accumulation.begin(!dirty)
      }
      dirty = false
    }
    queue.submitted(performance.now())
    return true
  }

  resize()
  reset()
  function dispose() {
    route?.dispose()
    queue.dispose()
    lensPass?.dispose()
    stageFloor?.dispose()
    lake?.dispose()
    renderer.dispose()
    renderer.forceContextLoss()
  }
  signal?.throwIfAborted()
  signal?.addEventListener('abort', dispose, { once: true })
  window.addEventListener('resize', resize, { signal })
  canvas.addEventListener('webglcontextrestored', resize, { signal })
  // Compile only programs needed by the initial culled view.
  render()
  return { canvas, render, reset, zoom, drag, rotate, move, setPose, route }
}
