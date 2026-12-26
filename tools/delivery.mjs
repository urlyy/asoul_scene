// Measure a production website from navigation through the first resolved view.
// Each scene gets a fresh HTTP cache. Never import the viewer or source GLB.
import assert from 'node:assert/strict'
import { resolve } from 'node:path'
import { preview } from 'vite'
import { launchBrowser } from './browser.mjs'
import { loadCatalog } from './catalog.mjs'

const args = process.argv.slice(2)
const walk = args.includes('--walk')
const [target = 'dist', rate = '0', delay = '0', ...codes] = args.filter(a => a !== '--walk')
const server = /^https?:/.test(target) ? null : await preview({
  configFile: false, logLevel: 'error', build: { outDir: resolve(target) },
  preview: { host: '127.0.0.1', port: 0 },
})
const base = server?.resolvedUrls.local[0] ?? target
const browser = await launchBrowser(undefined, { discrete: true })
const catalog = await loadCatalog()

// Count only animation frames that actually submitted a perspective draw.
// Reflections and postprocessing may draw several times in one frame.
function observeDraws() {
  window.__THREE_DEVTOOLS__ = new EventTarget()
  window.__THREE_DEVTOOLS__.addEventListener('observe', ({ detail: renderer }) => {
    if (!renderer.isWebGLRenderer) return
    const render = renderer.render
    renderer.render = function (scene, camera) {
      const value = render.apply(this, arguments)
      if (scene.isScene && camera.isPerspectiveCamera) {
        window.lastCamera = camera
        window.didDraw = true
      }
      return value
    }
  })
}

async function move(page) {
  const original = await page.evaluate(() => window.lastCamera.position.toArray())
  await page.keyboard.down('d')
  const movement = await page.evaluate(async () => {
    const next = () => new Promise(requestAnimationFrame)
    const start = await next()
    const draws = []
    let now
    do {
      window.didDraw = false
      now = await next()
      if (window.didDraw) draws.push(now)
    } while (now - start < 1500)
    const gaps = draws.slice(1).map((v, i) => v - draws[i]).sort((a, b) => a - b)
    return {
      position: window.lastCamera.position.toArray(),
      fps: +(1000 * draws.length / (now - start)).toFixed(1),
      p95FrameMs: +gaps[Math.ceil(gaps.length * .95) - 1].toFixed(1),
    }
  })
  await page.keyboard.up('d')
  assert.notDeepEqual(movement.position, original)
  await page.keyboard.press('r')
  await page.waitForSelector('#viewport[data-resolved]')
  assert.deepEqual(await page.evaluate(() => window.lastCamera.position.toArray()), original)
  return { fps: movement.fps, p95FrameMs: movement.p95FrameMs }
}

try {
  for (const code of codes.length ? codes : catalog.map(s => s.code)) {
    assert(catalog.some(s => s.code === code))
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 } })
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    page.on('request', req => {
      if (/^\/(models|tools|src)\/|\.glb$/i.test(new URL(req.url()).pathname)) errors.push(req.url())
    })
    if (+rate) {
      const cdp = await page.context().newCDPSession(page)
      await cdp.send('Network.enable')
      await cdp.send('Network.emulateNetworkConditions', {
        offline: false, latency: +delay, downloadThroughput: +rate * 1e6 / 8, uploadThroughput: -1,
      })
    }
    if (walk) await page.addInitScript(observeDraws)
    await page.addInitScript(() => {
      const times = window.delivery = {}
      const observer = new MutationObserver(() => {
        if (!document.querySelector('#ui:not([hidden])')) return
        times.first ??= performance.now()
        if (!document.querySelector('#viewport[data-resolved]')) return
        times.ready = performance.now()
        observer.disconnect()
      })
      observer.observe(document, { subtree: true, attributes: true, attributeFilter: ['hidden', 'data-resolved'] })
    })
    try {
      await page.goto(new URL('/?scene=' + code, base).href, { waitUntil: 'domcontentloaded', timeout: 90000 })
      await page.waitForFunction(() => window.delivery.ready || document.querySelector('#retry:not([hidden])'),
        null, { timeout: 120000 })
      assert.equal(await page.locator('#sceneName').textContent(), '场景 ' + code)
      const result = await page.evaluate(() => {
        const resources = performance.getEntriesByType('resource')
        const parts = resources.filter(r => new URL(r.name).pathname.startsWith('/parts/'))
        return {
          bytes: parts.reduce((n, r) => n + r.encodedBodySize, 0),
          pageBytes: resources.reduce((n, r) => n + r.encodedBodySize, performance.getEntriesByType('navigation')[0].encodedBodySize),
          parts: parts.length,
          lastPartMs: Math.round(Math.max(...parts.map(r => r.responseEnd))),
          firstMs: Math.round(window.delivery.first), resolvedMs: Math.round(window.delivery.ready),
        }
      })
      if (walk && result.resolvedMs) Object.assign(result, await move(page))
      assert.deepEqual(errors, [])
      assert(result.bytes && result.firstMs && result.resolvedMs, '未取得网页分片或首帧')
      console.log(JSON.stringify({ code, mbps: +rate, latencyMs: +delay, ...result }))
    } finally {
      await page.close()
    }
  }
} finally {
  await browser.close()
  await server?.close()
}
