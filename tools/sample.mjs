import { createServer } from 'vite'
import { launchBrowser } from './browser.mjs'

// Render the GLB directly so new scenes can be photographed before packing.
export async function openScene(page, base, scene, calibration = false) {
  await page.goto(base + 'tools/sample.html')
  await page.evaluate(async ({ scene, calibration }) => {
    const { createViewer } = await import('/src/viewer.js')
    const response = await fetch('/models/' + scene.code + '.glb')
    if (!response.ok) throw new Error(response.statusText)
    window.modelBytes = await response.arrayBuffer()
    const viewer = await createViewer(document.querySelector('canvas'), scene, window.modelBytes, { calibration })
    window.sampleViewer = viewer
    window.setPose = pose => {
      Object.assign(scene.camera, pose)
      viewer.reset()
      function frame() {
        viewer.render()
        if (!document.querySelector('canvas[data-resolved]')) requestAnimationFrame(frame)
      }
      frame()
    }
  }, { scene, calibration })
}

export async function sampleScenes(jobs, capture, { channel, cacheDir, width, height }) {
  const server = await createServer({
    configFile: false, logLevel: 'error', cacheDir,
    server: { host: '127.0.0.1', port: 0, open: false, hmr: false, watch: null },
    optimizeDeps: { entries: ['src/viewer.js', 'tools/calibration/world.js'] },
  })
  let browser
  try {
    await server.listen()
    browser = await launchBrowser(channel)
    for (const scene of jobs) {
      const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 })
      try {
        await capture(page, scene, server.resolvedUrls.local[0])
      } finally {
        await page.close()
      }
    }
  } finally {
    await browser?.close()
    await server.close()
  }
}
