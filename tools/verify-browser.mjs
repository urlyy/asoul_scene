// npm run test:browser [-- http://127.0.0.1:4173/]
import assert from 'node:assert/strict'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { join } from 'node:path'
import { preview } from 'vite'
import { maxFrameDeltaMs } from '../src/controls.js'
import { launchBrowser } from './browser.mjs'
import { loadCamera, loadCatalog } from './catalog.mjs'
import { sourceServer } from './source-server.mjs'

const source = process.argv[2] === '--source'
const out = fileURLToPath(new URL(source ? '../.work/source-checks/' : '../.work/checks/', import.meta.url))
const viewport = { width: 1280, height: 720 }
const model = /\/(?:parts|models)\/|\.(?:bin|glb|gltf|blend|ktx2|f32)$|\/(?:viewer|three(?:\.module)?)(?:-[\w-]+)?\.js$/i
await mkdir(out, { recursive: true })

const frames = page => page.evaluate(() => new Promise(resolve =>
  requestAnimationFrame(() => requestAnimationFrame(() => resolve()))))

async function album(page) {
  await page.locator('#album').waitFor({ state: 'visible' })
  await page.locator('a.photo').first().waitFor({ state: 'visible' })
  await page.locator('#loading').waitFor({ state: 'detached' })
  await page.waitForLoadState('load')
  await frames(page)
  assert(!new URL(page.url()).searchParams.has('scene'), '未返回首页')
  return page.locator('a.photo').evaluateAll(cards => cards.map(a => a.href))
}

async function checkCovers(page, codes) {
  const images = page.locator('#photos img')
  // Distant rows should have no request until we approach them.
  const premature = await images.evaluateAll(list => list.filter(image =>
    image.getBoundingClientRect().top > innerHeight + 410 && image.hasAttribute('src')).length)
  assert.equal(premature, 0, '首页提前请求了远处的封面')
  for (const [index, code] of codes.entries()) {
    const image = images.nth(index)
    await image.scrollIntoViewIfNeeded()
    await page.waitForFunction(i => document.querySelectorAll('#photos img')[i].naturalWidth, index)
    const info = await image.evaluate(img => [new URL(img.currentSrc).pathname, img.naturalWidth, img.naturalHeight])
    assert.deepEqual(info, ['/covers/' + code + '.jpg', 1600, 900], '场景 ' + code + ' 封面错误')
  }
}

async function gallery(page, result, codes) {
  await album(page)
  const buttons = page.locator('#stills button.still')
  const box = page.locator('#lightbox')
  assert.deepEqual(await buttons.allTextContents(), codes, '图库和三维场景的编号或顺序不同')
  assert(codes.length >= 2, '截图不足，无法验证切换')
  result.count = codes.length
  await page.emulateMedia({ reducedMotion: 'reduce' })
  if (await page.isEnabled('#stripNext')) {
    await page.click('#stripNext')
    await page.waitForFunction(() => document.querySelector('#stills').scrollLeft > 0)
    await page.click('#stripPrev')
    await page.waitForFunction(() => document.querySelector('#stills').scrollLeft < 1)
  }

  const responses = new Map()
  page.on('response', response => {
    if (response.request().resourceType() === 'image') responses.set(response.url(), response)
  })
  async function original(index) {
    await box.waitFor({ state: 'visible' })
    const image = box.locator('#stillFrame img:visible')
    await image.waitFor()
    const { url, width, height } = await image.evaluate(async img => {
      await img.decode()
      return { url: img.currentSrc, width: img.naturalWidth, height: img.naturalHeight }
    })
    assert.equal(await box.locator('#stillName').textContent(), '场景 ' + codes[index])
    assert.deepEqual([width, height], [2560, 1440], '原图分辨率错误')
    assert.equal(await box.locator('#download').evaluate(link => link.href), url)
    return url
  }
  await buttons.first().click()
  const first = await original(0)
  for (const selector of ['#stillFrame img', '#stillName', '.still-hints']) {
    await box.locator(selector).click()
    assert(await box.isVisible(), '点击图片或说明文字时误关了大图')
  }
  await page.keyboard.press('ArrowRight')
  const second = await original(1)
  assert.notEqual(second, first, '切换后仍在显示同一张图')
  const response = responses.get(second)
  assert(response?.ok(), '原图请求失败')
  assert.match(response.headers()['content-type'], /^image\/jpeg\b/i)
  const [download] = await Promise.all([page.waitForEvent('download'), page.click('#download')])
  assert.equal(await download.failure(), null)
  assert.equal(download.url(), second)
  assert.equal(download.suggestedFilename(), codes[1] + '.jpg')
  const bytes = await readFile(await download.path())
  assert(bytes.equals(await response.body()), '下载内容与已显示的原图不一致')
  result.download = { name: download.suggestedFilename(), bytes: bytes.length, width: 2560, height: 1440 }

  await page.click('#prevStill')
  assert.equal(await original(0), first)
  await page.keyboard.press('ArrowLeft')
  await original(codes.length - 1)
  await page.click('#nextStill')
  assert.equal(await original(0), first)
  await page.keyboard.press('Escape')
  await box.waitFor({ state: 'hidden' })
  assert(await buttons.first().evaluate(el => el === document.activeElement), '关闭后焦点未回到缩略图')
  await buttons.nth(1).click()
  assert.equal(await original(1), second)
  await page.click('#closeStill')
  await box.waitFor({ state: 'hidden' })
  for (const [index, code] of codes.entries()) {
    await buttons.nth(index).click()
    const thumbnail = await buttons.nth(index).locator('img').evaluate(async img => {
      await img.decode()
      return [new URL(img.currentSrc).pathname, img.naturalWidth, img.naturalHeight]
    })
    assert.deepEqual(thumbnail, ['/stills/' + code + '-thumb.jpg', 480, 270])
    assert.equal(new URL(await original(index)).pathname, '/stills/' + code + '.jpg')
    await page.keyboard.press('Escape')
    await box.waitFor({ state: 'hidden' })
  }
  // Exercise both orientations of the black margins inside the image frame.
  for (const width of [1680, 960]) {
    await page.setViewportSize({ width, height: viewport.height })
    await buttons.first().click()
    await original(0)
    const frame = await box.locator('#stillFrame').boundingBox()
    const side = frame.width / frame.height > 16 / 9
    const x = frame.x + (side ? 10 : frame.width / 2)
    const y = frame.y + (side ? frame.height / 2 : 10)
    await page.mouse.click(x, y)
    assert(await box.isHidden(), '点击图片四周的黑边未关闭大图')
    assert(await buttons.first().evaluate(el => el === document.activeElement), '点击黑边后焦点未回到缩略图')
  }
  await buttons.first().click()
  await original(0)
  await page.mouse.move(10, 100)
  await page.mouse.down()
  await page.mouse.move(10, 140)
  await page.mouse.up()
  assert(await box.isVisible(), '拖动时误关了大图')
  await page.mouse.click(10, 140)
  assert(await box.isHidden(), '点击大图外侧的空白未关闭')
  await album(page)
  assert.equal(report.albumModelRequests.length, 0, '浏览截图时加载了三维资源')
}

async function snapshot(page, filename) {
  await frames(page)
  await page.waitForSelector('canvas[data-resolved]', { timeout: 30000 })
  const image = await page.screenshot({ type: 'jpeg', quality: 93 })
  if (filename) await writeFile(join(out, filename), image)
  // Compare downsampled RGB, allowing minor GPU rasterization noise on reset.
  return page.evaluate(async data => {
    const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0))
    const image = await createImageBitmap(new Blob([bytes], { type: 'image/jpeg' }))
    const ctx = new OffscreenCanvas(160, 90).getContext('2d')
    ctx.drawImage(image, 0, 0, 160, 90)
    image.close()
    const rgba = ctx.getImageData(0, 0, 160, 90).data
    return Array.from(rgba.filter((_, i) => i % 4 !== 3))
  }, image.toString('base64'))
}

function difference(a, b) {
  return +(a.reduce((sum, v, i) => sum + Math.abs(v - b[i]), 0) / a.length).toFixed(4)
}

async function explore(page, result, initial) {
  // Match controls.js's capped frame delta so slow software rendering still
  // moves the camera far enough to reveal previously occluded surfaces.
  for (const [key, duration] of [['d', 1500], ['w', 1400]]) {
    await page.keyboard.down(key)
    await page.evaluate(({ ms, cap }) => new Promise(resolve => {
      let previous = performance.now()
      function step(now) {
        ms -= Math.min(cap, Math.max(0, now - previous))
        previous = now
        if (ms > 0) requestAnimationFrame(step)
        else resolve()
      }
      requestAnimationFrame(step)
    }), { ms: duration, cap: maxFrameDeltaMs })
    await page.keyboard.up(key)
  }
  const camera = await loadCamera(result.code)
  const dy = Math.round(16 * viewport.height / camera.fov)
  await page.mouse.move(640, 360)
  await page.mouse.down()
  await page.mouse.move(640, 360 - dy, { steps: 4 })
  await page.mouse.up()
  const view = await snapshot(page, result.code + '-explore.jpg')
  await page.keyboard.press('r')
  result.explore = difference(initial, view)
  result.exploreReset = difference(initial, await snapshot(page))
  assert(result.explore > .1, '侧移、前进和仰拍没有改变画面')
  assert(result.exploreReset < .5, '仰拍后未恢复初始机位')
}

// Observe the actual perspective camera via Three's devtools event. Read
// after rendering so a nested reflection or a subpixel tap cannot win.
function observeCamera() {
  window.__THREE_DEVTOOLS__ = new EventTarget()
  window.__THREE_DEVTOOLS__.addEventListener('observe', ({ detail: renderer }) => {
    if (!renderer.isWebGLRenderer) return
    const render = renderer.render
    renderer.render = function (scene, camera) {
      const value = render.apply(this, arguments)
      if (scene.isScene && camera.isPerspectiveCamera) window.albumCamera = camera
      return value
    }
  })
}

async function controls(page, result) {
  const ui = page.locator('#ui'), back = page.locator('a#back')
  await page.waitForSelector('#ui:visible, #retry:visible', { timeout: 120000 })
  if (await page.isVisible('#retry')) throw new Error(await page.locator('#loading').innerText())
  await page.locator('#loading').waitFor({ state: 'detached' })
  const canvas = page.locator('canvas#viewport')
  await Promise.all([ui, back, canvas].map(el => el.waitFor({ state: 'visible' })))
  const webgl = () => canvas.evaluate(el => {
    const gl = el.getContext('webgl2')
    return !!gl && !gl.isContextLost() && gl.drawingBufferWidth > 0 && gl.drawingBufferHeight > 0
  })
  assert(await webgl(), 'WebGL 2 上下文不可用')
  await page.keyboard.press('h')
  assert(await ui.isHidden() && await back.isHidden(), 'H 未隐藏全部界面')
  const initial = await snapshot(page, result.code + '-initial.jpg')
  const size = () => canvas.evaluate(c => [c.width, c.height])
  const fullSize = await size()
  const pose = () => page.evaluate(() => {
    const camera = window.albumCamera
    return {
      position: camera.position.toArray(), rotation: camera.quaternion.toArray(),
      projection: camera.projectionMatrix.toArray(),
    }
  })
  const start = await pose()
  assert.deepEqual(start.position, (await loadCamera(result.code)).position, '初始位置与默认机位不符')
  const animated = ['5', '23', '24', '25', '28', '29', '30', '31', '33'].includes(result.code)
  if (animated) {
    await page.waitForTimeout(300)
    result.animation = difference(initial, await snapshot(page))
    // In 31 only a passing sail tip enters the top of the frame. Allow
    // one quarter-turn for the next blade to come into view.
    // In 33 the central displays change together every nine seconds.
    if (result.code === '31' || result.code === '33') {
      const deadline = Date.now() + (result.code === '33' ? 9300 : 8500)
      while (!result.animation && Date.now() < deadline) {
        await page.waitForTimeout(400)
        result.animation = difference(initial, await snapshot(page))
      }
    }
    assert.deepEqual(await pose(), start, '动画播放时相机发生偏移')
    assert(result.animation > 0, '静止机位下没有检测到动画')
  }
  if (result.code === '33') {
    await page.keyboard.press('p')
    await frames(page)
    const first = await pose()
    await page.waitForTimeout(360)
    await frames(page)
    assert.notDeepEqual((await pose()).position, first.position, 'P 未启动运镜')
    await page.keyboard.press('p')
    await frames(page)
    const paused = await pose()
    await page.waitForTimeout(240)
    await frames(page)
    await page.waitForSelector('canvas[data-resolved]', { timeout: 30000 })
    assert.deepEqual(await size(), fullSize, '暂停运镜后未恢复完整尺寸')
    assert.deepEqual(await pose(), paused, 'P 未暂停运镜')
    await page.keyboard.press('r')
    await frames(page)
    assert.deepEqual(await pose(), start, '运镜后未能复位')
  }
  if (['2', '13'].includes(result.code)) await explore(page, result, initial)
  await page.mouse.move(640, 360)
  await page.mouse.down()
  await page.mouse.move(475, 416, { steps: 3 })
  await page.mouse.up()
  const dragged = await snapshot(page)
  const rotated = await pose()
  assert.notDeepEqual(rotated.rotation, start.rotation, '拖动未改变朝向')
  await page.keyboard.down('w')
  await page.waitForTimeout(360)
  await frames(page)
  await page.keyboard.up('w')
  const moved = await snapshot(page, result.code + '-moved.jpg')
  assert.deepEqual(await size(), fullSize, '停止移动后未恢复完整尺寸')
  assert.notDeepEqual((await pose()).position, rotated.position, '前进未改变位置')
  await page.mouse.wheel(0, -180)
  await frames(page)
  assert.notDeepEqual((await pose()).projection, start.projection, '滚轮未改变焦距')
  await page.keyboard.press('r')
  const reset = await snapshot(page, result.code + '-reset.jpg')
  assert.deepEqual(await size(), fullSize, '复位后未恢复完整尺寸')
  assert.deepEqual(await pose(), start, '复位后位置、朝向或投影矩阵不一致')
  result.cameraReset = true
  result.drag = difference(initial, dragged)
  result.move = difference(dragged, moved)
  result.reset = difference(initial, reset)
  assert(await webgl(), '移动后 WebGL 2 上下文丢失')
  await page.keyboard.press('h')
  assert(await ui.isVisible() && await back.isVisible(), 'H 未恢复界面')
  await back.click()
  const returned = await album(page)
  assert(returned.includes(result.url), '相册中找不到刚刚访问的场景')
  assert(result.drag > .1, '拖动没有改变画面')
  assert(result.move > .1, '前进没有改变画面')
  // Water and other animation continue across R. Keep the static pixel
  // check, and require a return towards the initial view for live scenes.
  assert(result.reset < (animated ? Math.min(result.drag, difference(initial, moved)) : .5),
    '复位后画面与初始机位不符')
}

const browser = await launchBrowser()
const report = { albumModelRequests: [], scenes: [] }
async function check(result, run) {
  const page = await browser.newPage({ viewport, deviceScaleFactor: 1 })
  page.setDefaultTimeout(15000)
  const start = Date.now()
  let inAlbum = false
  result.errors = []
  page.on('request', request => {
    const url = new URL(request.url())
    if (request.resourceType() === 'document') inAlbum = !url.searchParams.has('scene')
    if (inAlbum && model.test(url.pathname)) {
      report.albumModelRequests.push(url.href)
      result.errors.push('相册首页请求了三维资源 ' + url.pathname)
    }
  })
  page.on('pageerror', error => result.errors.push(error.message))
  page.on('console', msg => {
    if (msg.type() === 'error') result.errors.push(msg.text().slice(0, 800))
  })
  try {
    if (run === controls) await page.addInitScript(observeCamera)
    await page.goto(result.url, { waitUntil: 'domcontentloaded' })
    return await run(page, result)
  } catch (error) {
    result.errors.push(error.message)
    await page.screenshot({ path: join(out, result.code + '-failure.jpg'), timeout: 3000 }).catch(() => {})
  } finally {
    await page.close()
    result.ms = Date.now() - start
    result.ok = !result.errors.length
    console.log(result.ok ? 'PASS' : 'FAIL', result.code, result.ms + ' ms', ...result.errors)
    if (!result.ok) process.exitCode = 1
    await writeFile(join(out, 'report.json'), JSON.stringify(report, null, 2) + '\n')
  }
}

let server
try {
  if (source) server = await sourceServer()
  else if (!process.argv[2]) server = await preview({ preview: { host: '127.0.0.1', port: 0 } })
  const base = new URL(server ? server.resolvedUrls.local[0] : process.argv[2])
  report.base = base.href
  report.album = { code: 'album', url: base.href }
  const links = await check(report.album, async page => {
    await page.setViewportSize({ width: 2552, height: 1308 })
    const urls = await album(page)
    const layout = await page.evaluate(() => {
      const album = document.querySelector('#album')
      const title = document.querySelector('.intro h1')
      return {
        left: document.querySelector('#siteName').getBoundingClientRect().left,
        right: album.clientWidth - document.querySelector('#github').getBoundingClientRect().right,
        lines: Math.round(title.clientHeight / parseFloat(getComputedStyle(title).lineHeight)),
        notes: document.querySelectorAll('.intro p').length,
      }
    })
    assert.deepEqual(layout, { left: 24, right: 24, lines: 1, notes: 4 }, '宽屏顶栏或标题布局异常')
    await page.waitForFunction(() => [...document.querySelectorAll('#photos img')].every(img =>
      img.getBoundingClientRect().top >= innerHeight || img.naturalWidth > 0))
    await page.screenshot({ path: join(out, 'album.jpg'), quality: 94 })
    const codes = urls.map(url => new URL(url).searchParams.get('scene'))
    assert(urls.every(url => new URL(url).origin === base.origin), '场景链接指向其他站点')
    assert(codes.every(code => /^[1-9][0-9]*$/.test(code ?? '')), '相册场景编号不正确')
    assert.equal(new Set(codes).size, urls.length, '场景编号重复')
    assert.deepEqual(codes, (await loadCatalog()).map(scene => scene.code), '相册与源清单的场景编号或顺序不符')
    await checkCovers(page, codes)
    return urls
  })
  if (links) {
    const codes = links.map(url => new URL(url).searchParams.get('scene'))
    report.gallery = { code: 'gallery', url: base.href }
    await check(report.gallery, page => gallery(page, report.gallery, codes))
  }
  for (const url of links ?? []) {
    const result = { code: new URL(url).searchParams.get('scene'), url }
    report.scenes.push(result)
    await check(result, controls)
  }
  console.log('场景通过', report.scenes.filter(scene => scene.ok).length + '/' + report.scenes.length,
    '相册三维请求', report.albumModelRequests.length, join(out, 'report.json'))
} finally {
  await browser.close()
  await server?.close()
}
