// Reproducible local visual review of a single GLB, without packing assets.
import { mkdir, writeFile } from 'node:fs/promises'
import { loadCamera, loadCatalog } from './catalog.mjs'
import { openScene, sampleScenes } from './sample.mjs'

const code = process.argv[2]
const scene = (await loadCatalog()).find(item => item.code === code)
if (!scene) throw new Error('请指定单个场景编号，例如 npm run inspect:scene -- 17')
const camera = await loadCamera(code)
const folder = '.work/inspect/' + code + '/' + Date.now()
await mkdir(folder, { recursive: true })

async function capture(page, scene, base) {
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) })
  await openScene(page, base, scene)
  const save = (name, data) => writeFile(folder + '/' + name + '.png', Buffer.from(data, 'base64'))
  await page.evaluate(() => {
    const viewer = window.sampleViewer
    const output = document.createElement('canvas')
    output.width = innerWidth
    output.height = innerHeight
    const ctx = output.getContext('2d', { willReadFrequently: true })
    const frames = []
    const png = () => output.toDataURL().split(',')[1]
    window.capturePose = async (moving = false) => {
      // Read the canvas in the same task as the draw. The WebGL default
      // framebuffer can be discarded as soon as the frame is presented.
      for (let n = 0; n < 300; n++) {
        await new Promise(requestAnimationFrame)
        if (!viewer.render() || (!moving && !viewer.canvas.hasAttribute('data-resolved'))) continue
        ctx.drawImage(viewer.canvas, 0, 0, innerWidth, innerHeight)
        if (moving) frames.push(ctx.getImageData(0, 0, innerWidth, innerHeight).data)
        return png()
      }
      throw new Error('等待绘制超时')
    }
    window.motionMap = () => {
      // Repeated brightness reversals flag regions to inspect, including
      // actual highlights and thin patterns. They are not a defect count.
      const map = ctx.createImageData(innerWidth, innerHeight)
      for (let p = 0; p < map.data.length; p += 4) {
        let previous, delta = 0, reversals = 0, travel = 0, first
        for (const frame of frames) {
          const luma = Math.round(.299 * frame[p] + .587 * frame[p+1] + .114 * frame[p+2])
          if (previous === undefined) first = luma
          else {
            const step = luma - previous
            if (step * delta < -25) reversals++
            travel += Math.abs(step)
            delta = step
          }
          previous = luma
        }
        const excess = (travel - Math.abs(previous - first)) / 2
        if (reversals >= 2) map.data[p] = map.data[p+1] = map.data[p+2] = 3 * excess
        map.data[p+3] = 255
      }
      ctx.putImageData(map, 0, 0)
      return png()
    }
  })
  const { speed } = scene
  for (let i = 0; i < 8; i++) {
    await save('move-' + i, await page.evaluate(distance => {
      window.sampleViewer.reset()
      window.sampleViewer.move(1, 0, 0, distance)
      return window.capturePose(true)
    }, speed * i * .00072))
  }
  await save('motion', await page.evaluate(() => window.motionMap()))
  for (const name of ['front', 'near', 'left', 'right', 'reset']) {
    await save(name, await page.evaluate(({ name, speed }) => {
      const v = window.sampleViewer
      v.reset()
      if (name === 'near') {
        v.move(0, 0, 1, speed * .75)
        v.zoom(.34)
      } else if (name === 'left' || name === 'right') {
        const sign = name === 'right' ? 1 : -1
        v.move(sign * .8, .18, .58, speed * 1.55)
        v.rotate(sign * .32, -.08)
      }
      return window.capturePose()
    }, { name, speed }))
  }
  // These diagonals are outside the opening crop. Use inspection poses
  // only on the sample page and leave the album camera untouched.
  if (code === '17') {
    for (const [name, position] of Object.entries({
      wall: [2.47, 2.51, 1.4], doors: [3.03, .91, 1.46], panel: [4.06, 1.76, 2.22],
    })) {
      await page.evaluate(position => window.setPose({ position, quaternion: [0, 0, 0, 1] }), position)
      await page.waitForSelector('canvas[data-resolved]')
      await page.screenshot({ path: folder + '/' + name + '.png' })
    }
  }
  if (code === '27') {
    // The lacquer should reflect the portals at grazing angles, soften
    // them from above, and show only its opaque backing from underneath.
    for (const [name, position, pitch, yaw] of [
      ['grazing', [-.32, .12, 4.4], -.06, -.07],
      ['floor', [.54, 1.65, 3.5], -.92, .25],
      ['reverse', [-.63, 1.12, -7.3], -.19, Math.PI],
      ['below', [0, -.6, 4], .65, 0],
    ]) {
      const x = pitch / 2, y = yaw / 2
      const quaternion = [Math.sin(x)*Math.cos(y), Math.cos(x)*Math.sin(y),
        -Math.sin(x)*Math.sin(y), Math.cos(x)*Math.cos(y)]
      await page.evaluate(pose => window.setPose(pose), { position, quaternion })
      await page.waitForSelector('canvas[data-resolved]')
      await page.screenshot({ path: folder + '/' + name + '.png' })
    }
  }
  if (errors.length) throw new Error(errors.join('\n'))
  console.log('场景', code, '核查图已保存到', folder)
}

await sampleScenes([{ ...scene, camera }], capture, {
  cacheDir: '.work/inspect-vite', width: 1600, height: 900,
})
