import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { loadCatalog, selectScenes } from './catalog.mjs'
import { openScene, sampleScenes } from './sample.mjs'

const scenes = await loadCatalog()
const codes = process.argv.slice(2)
const jobs = codes.length ? selectScenes(scenes, codes) : scenes
await mkdir('public/covers', { recursive: true })

async function capture(page, scene, base) {
  const { code } = scene
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()) })
  const { camera } = JSON.parse(await readFile('models/' + code + '.json', 'utf8'))
  await openScene(page, base, { ...scene, camera })
  await page.evaluate(pose => window.setPose(pose), camera)
  await page.waitForSelector('canvas[data-resolved]', { timeout: 90000 })
  const cover = await page.screenshot({ type: 'jpeg', quality: 94 })
  if (errors.length) throw new Error('场景 ' + code + ' 无法生成封面\n' + errors.join('\n'))
  await writeFile('public/covers/' + code + '.jpg', cover)
  console.log('默认机位封面', code, Math.round(cover.length / 1024), 'KiB')
}

await sampleScenes(jobs, capture, { cacheDir: '.work/covers-vite', width: 1600, height: 900 })
