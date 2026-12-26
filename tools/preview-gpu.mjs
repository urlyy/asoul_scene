// npm run preview:gpu -- 2 starts an isolated local preview without packing.
import { once } from 'node:events'
import { createServer } from 'vite'
import { launchBrowser } from './browser.mjs'
import { sourceServer } from './source-server.mjs'

const args = process.argv.slice(2)
const check = args.includes('--check')
const source = args.includes('--source')
const code = args.find(arg => arg !== '--check' && arg !== '--source') ?? '2'
if (!/^\d+$/.test(code)) throw new Error('请指定数字场景编号。')

const server = source ? await sourceServer() : await createServer({
  server: { host: '127.0.0.1', port: 0, open: false },
})
let browser
try {
  if (!source) await server.listen()
  browser = await launchBrowser(undefined, { discrete: true, headless: check })
  const page = await browser.newPage({ viewport: check ? { width: 2560, height: 1440 } : null })
  page.on('console', message => {
    if (message.type() === 'error') console.error(message.text())
  })
  await page.goto(server.resolvedUrls.local[0] + '?scene=' + code)
  await page.waitForSelector('#ui:visible, #retry:visible, #loading .progress[hidden]', {
    state: 'attached', timeout: 120000,
  })
  if (!await page.isVisible('#ui')) throw new Error(await page.innerText('#loading'))
  const gpu = await page.locator('#viewport').evaluate(canvas => {
    const gl = canvas.getContext('webgl2')
    const debug = gl.getExtension('WEBGL_debug_renderer_info')
    return debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)
  })
  console.log('场景', code, '实际渲染设备', gpu)
  if (check) {
    await page.waitForSelector('#viewport[data-resolved]')
  } else {
    console.log('关闭预览窗口后，本地服务会自动停止。')
    if (!page.isClosed()) await once(page, 'close')
  }
} finally {
  await browser?.close()
  await server.close()
}
