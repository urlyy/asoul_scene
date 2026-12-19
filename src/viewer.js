import {
  Color, DirectionalLight, HemisphereLight, MathUtils, PerspectiveCamera,
  Scene, Vector3, WebGLRenderer,
} from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { applyLighting, createBloom, sceneSamples, stabilizeEdges } from './lighting.js'
import { createCuller, readBounds, splitScene } from './culling.js'
import { createFrameQueue } from './frameQueue.js'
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
}

// Start independent requests during model transfer. The normal setup calls
// reuse the module cache and still handle errors at the point of use.
export function preloadScene(code) {
  loadIrradiance(code)?.catch(() => {})
  setup[code]?.().catch(() => {})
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
  // Drivers round sample counts up. Both attachments must round to the
  // same count or the multisampled framebuffer will be incomplete.
  function samples(format) {
    const counts = gl.getInternalformatParameter(gl.RENDERBUFFER, format, gl.SAMPLES)
    return Math.min(...(counts ?? []).filter(n => n >= sceneSamples))
  }
  const depth = samples(gl.DEPTH_COMPONENT32F)
  return Number.isFinite(depth) && depth === samples(gl.RGBA16F)
}

function createRenderer(canvas, bloom, auxiliaryCamera) {
  // With HDR, geometry already gets MSAA and depth in the scene target.
  // The canvas receives a single full-screen triangle with no edges to smooth.
  const context = (element, direct) => element.getContext('webgl2', {
    antialias: direct, depth: direct, alpha: false, powerPreference: 'high-performance',
  })
  let gl = context(canvas, !bloom)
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
  return new WebGLRenderer({
    canvas, context: gl, reversedDepthBuffer: reversed, logarithmicDepthBuffer: !reversed,
  })
}

export async function createViewer(element, scene, buffer, { calibration = false, signal, bounds } = {}) {
  const model = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buffer, '')
  signal?.throwIfAborted()
  const cache = readBounds(model, bounds?.data)
  const bloom = await applyLighting(model, scene)
  signal?.throwIfAborted()
  const auxiliaryCamera = scene.code === '11' || scene.code === '6' || model.scene.userData.relight
  const renderer = createRenderer(element, bloom, auxiliaryCamera)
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
  const extras = await setup[scene.code]?.()
  signal?.throwIfAborted()
  extras?.setupStreet?.(model)
  extras?.setupLounge?.(model)
  extras?.setupCamp?.(model)
  extras?.setupTrees?.(model)
  if (extras?.setupLobby) await extras.setupLobby(model, world, renderer)
  extras?.setupWindowRoom?.(model)
  extras?.setupBar?.(model)
  const maxAnisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy())
  model.scene.traverse(node => {
    if (node.material?.map && !node.material.userData.surface) node.material.map.anisotropy = maxAnisotropy
  })
  if (extras?.setupPond) await extras.setupPond(model, world, renderer)
  const shore = extras?.setupShore?.(model)
  if (!calibration) await applyIrradiance(model.scene, scene.code)
  signal?.throwIfAborted()
  stabilizeEdges(model, scene.code)
  extras?.setupGlobes?.(model.scene, world, renderer, scene.far)
  // Keep the reflection camera and animated shoreline out of static range tests.
  const cull = scene.code === '11' ? null : createCuller(model.scene, {
    cache,
    split: splitScene(scene.code),
    // The stadium's dense foliage gained no sustained FPS from extra runs.
    partialInstances: scene.code === '3',
    occlusion: renderer.capabilities.reversedDepthBuffer && ['2', '15'].includes(scene.code),
  })
  const initial = scene.camera
  const camera = new PerspectiveCamera(initial.fov, reference, scene.near ?? .015, scene.far ?? 1000)
  const composer = bloom && createBloom(renderer, world, camera, scene.code)
  const accumulation = createAccumulation(renderer, world, camera, composer)
  camera.rotation.order = 'YXZ'
  const direction = new Vector3()
  const startLens = 18 / (reference * Math.tan(MathUtils.degToRad(initial.fov / 2)))
  const min = Math.min(14, startLens), max = Math.max(180, startLens)
  const [dx, dy] = initial.shift ?? [0, 0]
  let lens = startLens
  let dirty = true
  let width, height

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

  function resize() {
    // On small viewports the tile edges, LED strips and pitch markings drop
    // below a pixel in width. Cap extra sampling at a 2560px long side.
    const extent = Math.max(innerWidth, innerHeight)
    const fineLines = ['2', '5', '8', '12', '15', '18'].includes(scene.code)
    const ratio = fineLines ? Math.max(devicePixelRatio, 2560 / extent) : devicePixelRatio
    const scale = Math.min(ratio, 2, 3840 / extent)
    width = Math.max(1, Math.round(innerWidth * scale))
    height = Math.max(1, Math.round(innerHeight * scale))
    renderer.setSize(width, height, false)
    if (composer) composer.setSize(width, height)
    projection()
  }
  function reset() {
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
    // Leave dirty set while the GPU is busy so the latest input wins.
    if (gl.isContextLost() || !queue.canDraw(dirty, performance.now())) return
    if (shore ? !shore(camera, dirty) : !dirty) {
      if (dirty || !accumulation.refine()) return
    } else {
      if (dirty) cull?.(camera, width, height)
      if (composer) composer.render()
      else renderer.render(world, camera)
      // Animated shoreline samples must stay separate from static samples.
      accumulation.begin(!dirty)
      dirty = false
    }
    queue.submitted(performance.now())
    return true
  }

  resize()
  reset()
  function dispose() {
    queue.dispose()
    renderer.dispose()
    renderer.forceContextLoss()
  }
  signal?.throwIfAborted()
  signal?.addEventListener('abort', dispose, { once: true })
  window.addEventListener('resize', resize, { signal })
  canvas.addEventListener('webglcontextrestored', resize, { signal })
  // Compile only programs needed by the initial culled view.
  render()
  return { canvas, render, reset, zoom, drag, rotate, move }
}
