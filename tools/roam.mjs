// Exercise camera motion away from the opening shot. The review poses live
// outside the album. No generated manifest or packed model is needed.
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { Matrix4, Quaternion, Vector3 } from 'three'
import { loadCamera, loadCatalog } from './catalog.mjs'
import { openScene, sampleScenes } from './sample.mjs'

const args = process.argv.slice(2)
const playback = args.includes('--route')
const codes = args.filter(key => key !== '--route')
const catalog = await loadCatalog()
const points = JSON.parse(await readFile(new URL('./roam.json', import.meta.url)))
const jobs = []
for (const code of codes.length ? codes : playback ? ['33'] : catalog.map(s => s.code)) {
  const scene = catalog.find(item => item.code === code)
  if (!scene || (playback && code !== '33')) throw new Error('无法测试场景 ' + code)
  jobs.push({ ...scene, camera: await loadCamera(code) })
}
const folder = '.work/roam'
await mkdir(folder, { recursive: true })

function pose([x, y, z, tx, ty, tz]) {
  const eye = new Vector3(x, y, z), target = new Vector3(tx, ty, tz)
  const m = new Matrix4().lookAt(eye, target, new Vector3(0, 1, 0))
  return { position: eye.toArray(), quaternion: new Quaternion().setFromRotationMatrix(m).toArray(), fov: 55 }
}

async function measure({ playback, poses, speed }) {
  const v = window.sampleViewer, canvas = v.canvas
  const gl = canvas.getContext('webgl2')
  const debug = gl.getExtension('WEBGL_debug_renderer_info')
  const gpu = debug && gl.getParameter(debug.UNMASKED_RENDERER_WEBGL)
  const size = () => canvas.width + 'x' + canvas.height
  const full = size()
  const next = () => new Promise(requestAnimationFrame)
  async function settle() {
    const start = performance.now()
    while (!canvas.hasAttribute('data-resolved')) {
      if (performance.now() - start > 20000) throw new Error('等待清晰绘制超时')
      await next()
      v.render()
    }
    if (size() !== full || gl.isContextLost() || gl.getError()) throw new Error('画面未恢复')
    return Math.round(performance.now() - start)
  }
  await settle()
  // A single continuous run includes the first encounter with every view.
  const segments = playback ? [] : [
    ['near', 1000, t => {
      v.reset()
      v.move(.5 * Math.sin(2 * Math.PI * t), .12, .8, speed * t)
      v.zoom(.55 * t)
    }],
    ['turn', 2400, t => {
      v.reset()
      v.rotate(t * Math.PI * 2, .24 * Math.sin(4 * Math.PI * t))
    }],
    ...poses.map((pose, index) => [String(index + 1), 700, t => {
      v.setPose(pose)
      v.rotate((t - .5) * .66, .09 * Math.sin(2 * Math.PI * t))
      v.move(.8, .1, .4, speed * .22 * (t - .5))
    }]),
  ]
  const frames = []
  let last = await next()
  const start = last
  function draw(now, label) {
    if (!v.render()) return
    frames.push({ label, ms: now - last, at: now - start, size: size() })
    last = now
  }
  if (playback) {
    v.route.toggle()
    let progress = 30, now
    do {
      now = await next()
      draw(now, String(5 * Math.floor((now - start) / 5000)))
      if (gl.isContextLost() || now - start > (v.route.endTime + 15) * 1000) throw new Error('运镜绘制中断')
      if (v.route.time >= progress) {
        console.log('场景 33 已播放', progress, '秒', frames.length, '帧', size())
        progress += 30
      }
    } while (v.route.playing || last !== now)
    if (v.route.time !== v.route.endTime) throw new Error('运镜提前中断')
  } else {
    for (const [label, duration, apply] of segments) {
      const from = performance.now()
      let t
      do {
        const now = await next()
        t = Math.max(0, Math.min(1, (now - from) / duration))
        apply(t)
        draw(now, label)
      } while (t < 1)
    }
  }
  if (!frames.length || gl.isContextLost() || gl.getError()) throw new Error('漫游绘制失败')
  const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)
  if (!fence) throw new Error('无法检查绘制完成状态')
  gl.flush()
  const deadline = performance.now() + 20000
  let status
  while ((status = gl.clientWaitSync(fence, 0, 0)) === gl.TIMEOUT_EXPIRED) {
    if (performance.now() > deadline) throw new Error('等待绘制完成超时')
    await next()
  }
  gl.deleteSync(fence)
  if (status === gl.WAIT_FAILED) throw new Error('等待绘制完成失败')
  const total = performance.now() - start
  v.reset()
  const resetMs = await settle()
  function summarize(list, elapsed = list.reduce((sum, f) => sum + f.ms, 0)) {
    const ordered = list.slice().sort((a, b) => a.ms - b.ms)
    const worst = ordered.at(-1)
    const sizes = {}
    for (const f of list) sizes[f.size] = (sizes[f.size] ?? 0) + 1
    return {
      frames: list.length, fps: +(1000 * list.length / elapsed).toFixed(1),
      p95: +ordered[Math.ceil(list.length * .95) - 1].ms.toFixed(1),
      max: +worst.ms.toFixed(1), at: +(worst.at / 1000).toFixed(2), sizes,
    }
  }
  const intervals = Object.entries(Object.groupBy(frames, f => f.label))
    .map(([label, list]) => ({ label, ...summarize(list) }))
  if (!playback && intervals.length !== segments.length) throw new Error('存在未绘制的检查区间')
  return { gpu, full, resetMs, ms: Math.round(total), ...summarize(frames, total), intervals }
}

await sampleScenes(jobs, async (page, scene, base) => {
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', msg => {
    if (msg.type() === 'error') errors.push(msg.text())
    else if (playback && msg.text().startsWith('场景 33 已播放')) console.log(msg.text())
  })
  await openScene(page, base, scene)
  const { code, speed } = scene
  const poses = playback ? [] : points[code].map(pose)
  const result = await page.evaluate(measure, { playback, poses, speed })
  if (errors.length) throw new Error(errors.join('\n'))
  const name = code + (playback ? '-route' : '')
  await writeFile(folder + '/' + name + '.json', JSON.stringify({ code, ...result }, null, 2) + '\n')
  console.log('场景', code, result.fps, 'FPS, P95', result.p95, 'ms', result.sizes)
}, { cacheDir: '.work/roam-vite', width: 2560, height: 1440 })
