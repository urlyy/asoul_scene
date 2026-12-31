// Use --source to measure current GLBs without generating or reading parts.
// --discrete asks the isolated Chromium process to use a high performance GPU.
// Always verify the reported renderer. These flags do not affect site visitors.
import { createServer } from 'vite'
import { launchBrowser } from './browser.mjs'
import { loadCamera, loadCatalog } from './catalog.mjs'

async function measure({ code, path, latency, source }) {
  const { createViewer } = await import('/src/viewer.js')
  let scene = source
  if (!source) {
    const { default: catalog } = await import('/src/catalog.generated.json')
    scene = catalog.find(item => item.code === code)
    if (!scene) throw new Error('分片清单缺少场景 ' + code + '，可用 --source 测试当前 GLB')
  }
  const { loadModel } = await import(source ? '/tools/source-load.js' : '/src/load.js')
  const startLoad = performance.now()
  const bytes = await loadModel(scene, () => {}, new AbortController().signal)
  const loaded = performance.now()
  const viewer = await createViewer(document.querySelector('canvas'), scene, bytes)
  const firstSubmit = performance.now()
  const gl = viewer.canvas.getContext('webgl2')
  const width = gl.drawingBufferWidth, height = gl.drawingBufferHeight
  const sizes = []
  const debug = gl.getExtension('WEBGL_debug_renderer_info')
  const next = () => new Promise(requestAnimationFrame)
  const fps = []
  const p95FrameMs = []
  const fenceMs = []
  const times = []
  const gpu = []
  const ext = gl.getExtension('EXT_disjoint_timer_query_webgl2')
  // Warm up shaders and caches, then replay the same time-based camera path.
  for (let run = 0; run < 3; run++) {
    const frames = {}
    sizes.push(frames)
    const start = await next()
    let elapsed, submitted = 0
    let lastDraw
    const gaps = []
    const pending = [], completed = []
    function poll() {
      while (pending.length) {
        const { fence, start } = pending[0]
        const status = gl.clientWaitSync(fence, 0, 0)
        if (status === gl.TIMEOUT_EXPIRED) break
        if (status === gl.WAIT_FAILED) throw new Error('GPU fence wait failed')
        completed.push(performance.now() - start)
        gl.deleteSync(fence)
        pending.shift()
      }
    }
    const queries = []
    do {
      const now = await next()
      if (pending.length) poll()
      elapsed = (now - start) / 1000
      // GPU timer queries are limited to the warmup. Optional latency
      // markers are measured separately during the two timed runs.
      const query = run === 0 && ext ? gl.createQuery() : null
      if (query) gl.beginQuery(ext.TIME_ELAPSED_EXT, query)
      const cpuStart = performance.now()
      viewer.reset()
      if (path === 'close') {
        viewer.zoom(1.4)
        viewer.rotate(.52 * Math.sin(2.1 * elapsed), .08)
        viewer.move(0, 0, 1, 25)
      } else {
        const yaw = path === 'turn' ? elapsed * 2 * Math.PI / 3 : .36 * Math.sin(2.1 * elapsed)
        viewer.rotate(yaw, .05 * Math.sin(4.2 * elapsed))
      }
      viewer.move(0, 0, 1, .45 * (1 - Math.cos(2.1 * elapsed)))
      // A busy GPU may cause the viewer to coalesce multiple input frames.
      const drawn = viewer.render()
      const cpuTime = performance.now() - cpuStart
      if (query) {
        gl.endQuery(ext.TIME_ELAPSED_EXT)
        if (drawn) queries.push(query)
        else gl.deleteQuery(query)
      }
      if (drawn) {
        const size = viewer.canvas.width + 'x' + viewer.canvas.height
        frames[size] = (frames[size] ?? 0) + 1
        if (latency && run) {
          const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)
          if (!fence) throw new Error('Unable to track GPU completion')
          pending.push({ fence, start: performance.now() })
        }
        if (lastDraw !== undefined) gaps.push(now - lastDraw)
        lastDraw = now
        submitted++
        if (!run) times.push(cpuTime)
      }
    } while (elapsed < 3)
    const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)
    if (!fence) throw new Error('Unable to create GPU fence')
    gl.flush()
    let status = gl.clientWaitSync(fence, 0, 0)
    while (status === gl.TIMEOUT_EXPIRED) {
      if (pending.length) poll()
      await next()
      status = gl.clientWaitSync(fence, 0, 0)
    }
    gl.deleteSync(fence)
    if (status === gl.WAIT_FAILED) throw new Error('GPU fence wait failed')
    if (pending.length) poll()
    if (queries.length && !gl.getParameter(ext.GPU_DISJOINT_EXT)) {
      for (const query of queries) {
        if (gl.getQueryParameter(query, gl.QUERY_RESULT_AVAILABLE)) {
          gpu.push(gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6)
        }
      }
    }
    for (const query of queries) gl.deleteQuery(query)
    if (gl.isContextLost() || gl.getError() || !submitted) throw new Error('WebGL render failed')
    if (run) {
      fps.push(+(1000 * submitted / (performance.now() - start)).toFixed(1))
      p95FrameMs.push(summarize(gaps).p95)
      if (latency) {
        if (completed.length !== submitted) throw new Error('Missing GPU completion times')
        fenceMs.push(summarize(completed))
      }
    }
  }
  function summarize(values) {
    if (!values.length) return { median: null, p95: null }
    values.sort((a, b) => a - b)
    const middle = (values.length - 1) / 2
    return {
      median: +((values[Math.floor(middle)] + values[Math.ceil(middle)]) / 2).toFixed(2),
      p95: +values[Math.ceil(values.length * .95) - 1].toFixed(1),
    }
  }
  // Keep recovery outside the timed path. An animated scene must also
  // restore its full canvas before signalling that a capture is ready.
  if (sizes.some(run => Object.keys(run).some(size => size !== width + 'x' + height))) {
    const deadline = performance.now() + 15000
    while (!viewer.canvas.hasAttribute('data-resolved')) {
      if (performance.now() >= deadline) throw new Error('场景 ' + code + ' 停下后未恢复清晰画面')
      await next()
      viewer.render()
    }
    if (gl.drawingBufferWidth !== width || gl.drawingBufferHeight !== height || gl.isContextLost() || gl.getError()) {
      throw new Error('场景 ' + code + ' 停下后未恢复完整尺寸')
    }
  }
  return {
    code, input: source ? 'glb' : 'parts', path, fps, p95FrameMs,
    loadMs: Math.round(loaded - startLoad), setupMs: Math.round(firstSubmit - loaded),
    ...(latency ? { fenceMs } : {}),
    width, height, sizes,
    medianSubmitMs: summarize(times).median, medianGpuMs: summarize(gpu).median,
    gpu: debug && gl.getParameter(debug.UNMASKED_RENDERER_WEBGL),
  }
}

const server = await createServer({
  logLevel: 'error',
  server: { host: '127.0.0.1', hmr: false, watch: null, port: 0 },
})
let browser
try {
  await server.listen()
  const args = process.argv.slice(2)
  if (args.includes('--turn') && args.includes('--close')) throw new Error('Choose one camera path')
  const path = args.includes('--turn') ? 'turn' : args.includes('--close') ? 'close' : 'front'
  const latency = args.includes('--latency')
  const flags = ['--source', '--all', '--json', '--discrete', '--turn', '--close', '--latency']
  const codes = args.filter(arg => !flags.includes(arg))
  if (args.includes('--all') && codes.length) throw new Error('--all 不接受额外编号')
  const catalog = await loadCatalog()
  const sourceMode = args.includes('--source')
  if (args.includes('--all')) codes.push(...catalog.map(item => item.code))
  browser = await launchBrowser(undefined, { discrete: args.includes('--discrete') })
  for (const code of codes.length ? codes : ['2']) {
    const entry = catalog.find(item => item.code === code)
    if (!entry) throw new Error('未知场景 ' + code)
    const source = sourceMode && { ...entry, camera: await loadCamera(code) }
    const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } })
    await page.goto(server.resolvedUrls.local[0] + 'tools/sample.html')
    const result = await page.evaluate(measure, { code, path, latency, source })
    console.log(args.includes('--json') ? JSON.stringify(result) : result)
    await page.close()
  }
} finally {
  await browser?.close()
  await server.close()
}
