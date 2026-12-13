// From the repository root: node tools/calibration/capture.mjs [scene numbers]
import { execFileSync } from 'node:child_process'
import { access, mkdir, readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { loadCatalog, selectScenes } from '../catalog.mjs'
import { openScene, sampleScenes } from '../sample.mjs'
import { extraViews } from './poses.mjs'

const json = async file => JSON.parse(await readFile(file, 'utf8'))
const root = resolve(process.env.CALIBRATION_ROOT || '.work')
const images = root + '/calibration', maps = root + '/worldPos'
const verify = process.argv.includes('--verify')
const args = process.argv.slice(2).filter(arg => arg !== '--verify')
const jobs = selectScenes(await loadCatalog(), args)
if (!jobs.length) throw new Error('请指定要校准的场景编号')
if (!verify) await Promise.all([images, maps].map(path => mkdir(path, { recursive: true })))
const file = images + '/views.json'
const views = args.length || verify ? await json(file).catch(error => {
  if (error.code !== 'ENOENT') throw error
  return {}
}) : {}
for (const scene of jobs) {
  const { code } = scene
  await access('public/stills/' + code + '.jpg')
  await access('models/' + code + '.glb')
  scene.camera = (await json('models/' + code + '.json')).camera
  if (verify) {
    for (const i of [1, 2, 3]) {
      if (!views[code + '-' + i]) throw new Error('缺少校准机位 ' + code + '-' + i)
    }
  } else {
    await access('blender/' + code + '.blend')
    extraViews(code, scene.camera).forEach((pose, i) => { views[code + '-' + (i + 1)] = pose })
  }
}
if (!verify) {
  await writeFile(file, JSON.stringify(views, null, 2) + '\n')
  execFileSync(process.env.BLENDER || 'blender', [
    '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
    '-P', 'tools/calibration/stills.py', '--', images, ...jobs.map(s => s.code),
  ], { stdio: 'inherit', windowsHide: true })
}

async function capture(page, scene, base) {
  const { code } = scene
  const poses = [scene.camera, ...[1, 2, 3].map(i => views[code + '-' + i])]
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) })
  const buffers = new Map()
  if (!verify) await page.route('**/__xyz/*', async route => {
    const id = route.request().url().split('/').pop()
    const data = route.request().postDataBuffer()
    if (!/^[0-3]$/.test(id) || data?.length !== 480*270*12) return route.abort()
    buffers.set(id, data)
    await route.fulfill({ status: 204 })
  })
  await openScene(page, base, scene, !verify)
  for (const [index, pose] of poses.entries()) {
    if (index === 1) {
      await page.setViewportSize({ width: 960, height: 540 })
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => resolve())))
    }
    await page.evaluate(pose => window.setPose(pose), pose)
    await page.waitForSelector('canvas[data-resolved]', { timeout: 90000 })
    const suffix = verify ? '-corrected.jpg' : '-web.jpg'
    await page.screenshot({ path: images + '/' + code + '-' + index + suffix, quality: 96 })
  }
  if (verify) {
    if (errors.length) throw new Error(errors.join('\n'))
    console.log('复查场景', code)
    return
  }
  await page.evaluate(async ([scene, poses]) => {
    const { positions } = await import('/tools/calibration/world.js')
    await positions(scene, poses, window.modelBytes)
  }, [scene, poses])
  if (errors.length) throw new Error(errors.join('\n'))
  if (buffers.size !== 4) throw new Error('缺少世界坐标')
  for (const [index, data] of buffers) await writeFile(maps + '/' + code + '-' + index + '.bin', data)
  console.log('完成场景', code)
}

await sampleScenes(jobs, capture, {
  channel: process.env.CALIBRATION_BROWSER,
  cacheDir: root + '/calibration-vite',
  width: 2560, height: 1440,
})
