import assert from 'node:assert/strict'
import { readdir, readFile } from 'node:fs/promises'
import test from 'node:test'
import { loadCamera, loadCatalog } from './catalog.mjs'

const catalog = await loadCatalog()
const codes = catalog.map(scene => scene.code)

test('scene models, cameras and gallery images match the catalog', async () => {
  async function check(folder, extensions, suffixes) {
    const files = (await readdir(folder)).filter(name => extensions.test(name))
    const expected = codes.flatMap(code => suffixes.map(suffix => code + suffix))
    assert.deepEqual(files.sort(), expected.sort(), folder + ' 的资源与场景清单不符')
  }
  await check('models', /^(?!scenes\.json$).*\.(glb|json)$/i, ['.glb', '.json'])
  await check('public/covers', /\.jpe?g$/i, ['.jpg'])
  await check('public/stills', /\.jpe?g$/i, ['.jpg', '-thumb.jpg'])
})

test('each scene has one default camera and lighting profiles refer to known scenes', async () => {
  await Promise.all(codes.map(loadCamera))
  const profiles = JSON.parse(await readFile('src/light-settings.json', 'utf8'))
  for (const code of Object.keys(profiles)) assert(codes.includes(code), '未知场景的光照配置 ' + code)
})
