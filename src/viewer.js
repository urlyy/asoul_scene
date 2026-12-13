import {
  Color, DirectionalLight, HemisphereLight, MathUtils, PerspectiveCamera,
  Scene, Vector3, WebGLRenderer,
} from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { applyLighting, createBloom, stabilizeEdges } from './lighting.js'
import { createAccumulation } from './accumulation.js'
import { applyIrradiance } from './irradiance.js'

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

export async function createViewer(canvas, scene, buffer, { calibration = false, signal } = {}) {
  // Keep the depth precision needed for thin decals and the surfaces they
  // sit on, even in scenes that extend hundreds of metres into the distance.
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: false, logarithmicDepthBuffer: true })
  const world = new Scene()
  world.background = new Color(scene.background ?? '#54608a')
  lighting(world, scene.lighting)
  const model = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buffer, '')
  signal?.throwIfAborted()
  world.add(model.scene)
  if (model.scene.userData.relight) (await import('./relight.js')).relight(model.scene, renderer)
  const bloom = await applyLighting(model, scene)
  signal?.throwIfAborted()
  if (scene.code === '2') (await import('./street.js')).setupStreet(model)
  if (scene.code === '12') (await import('./lounge.js')).setupLounge(model)
  if (scene.code === '13') (await import('./camp.js')).setupCamp(model)
  if (scene.code === '15') (await import('./trees.js')).setupTrees(model)
  if (scene.code === '16') {
    const { setupLobby } = await import('./lobby.js')
    await setupLobby(model, world, renderer)
  }
  if (scene.code === '19') (await import('./windowRoom.js')).setupWindowRoom(model)
  if (scene.code === '20') (await import('./bar.js')).setupBar(model)
  const maxAnisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy())
  model.scene.traverse(node => {
    if (node.material?.map && !node.material.userData.surface) node.material.map.anisotropy = maxAnisotropy
  })
  if (scene.code === '11') {
    const { setupPond } = await import('./pond.js')
    await setupPond(model, world, renderer)
  }
  const shore = scene.code === '5' && (await import('./shore.js')).setupShore(model)
  if (!calibration) await applyIrradiance(model.scene, scene.code)
  signal?.throwIfAborted()
  stabilizeEdges(model, scene.code)
  if (scene.code === '6') (await import('./globes.js')).setupGlobes(model.scene, world, renderer, scene.far)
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
    if (shore ? !shore(camera, dirty) : !dirty) {
      if (!dirty) accumulation.refine()
      return
    }
    if (composer) composer.render()
    else renderer.render(world, camera)
    // A redraw without input means the shoreline is in motion. Keep its
    // instantaneous spatial samples separate from static camera samples.
    accumulation.begin(!dirty)
    dirty = false
  }

  resize()
  reset()
  signal?.throwIfAborted()
  try {
    await renderer.compileAsync(world, camera)
  } finally {
    if (signal?.aborted) dispose()
  }
  function dispose() {
    renderer.dispose()
    renderer.forceContextLoss()
  }
  signal?.throwIfAborted()
  signal?.addEventListener('abort', dispose, { once: true })
  window.addEventListener('resize', resize, { signal })
  canvas.addEventListener('webglcontextrestored', resize, { signal })
  render()
  return { render, reset, zoom, drag, rotate, move }
}
