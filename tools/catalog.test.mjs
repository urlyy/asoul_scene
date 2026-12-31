import assert from 'node:assert/strict'
import { access, readdir, readFile } from 'node:fs/promises'
import test from 'node:test'
import { loadCamera, loadCatalog } from './catalog.mjs'
import { checkMetadata, checkScene } from './assets.mjs'

const catalog = await loadCatalog()
const codes = catalog.map(scene => scene.code)

test('local paths in GLB extras and saved Blender file stamps are rejected', () => {
  const document = { asset: { version: '2.0' }, scenes: [{ name: '1' }] }
  checkScene(document, '1')
  for (const path of ['D:\\private\\image.png', 'file:///tmp/picture', 'file%3A%2F%2F%2Ftmp%2Fdata',
    '../.work/path', '/home/user/image.jpg', 'source.mp4', 'backup.blend1']) {
    assert.throws(() => checkScene({ ...document, nodes: [{ extras: { source: path } }] }, '1'), /本地路径/)
  }
  checkMetadata(Buffer.from('Blender:File:<untitled>'), 'test')
  for (const tag of ['Blender:Hostname:example', 'Blender:File:/tmp/source', 'Blender:File:1.blend']) {
    assert.throws(() => checkMetadata(Buffer.from(tag), 'test'), /文件名或主机名/)
  }
})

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

test('each scene has valid viewpoints for the roaming benchmark', async () => {
  const points = JSON.parse(await readFile('tools/roam.json', 'utf8'))
  assert.deepEqual(Object.keys(points).sort(), codes.slice().sort())
  for (const [code, views] of Object.entries(points)) {
    assert(views.length > 0, '场景 ' + code + ' 缺少漫游检查点')
    for (const view of views) {
      assert.equal(view.length, 6)
      assert(view.every(Number.isFinite))
      assert.notDeepEqual(view.slice(0, 3), view.slice(3))
    }
  }
})

test('scene index follows the catalog and links to existing local files', async () => {
  const index = await readFile('tools/scenes.md', 'utf8')
  const rows = [...index.matchAll(/^\| (\d+) \| (.+)$/gm)]
  assert.deepEqual(rows.map(match => match[1]), codes)
  for (const [, code, row] of rows) {
    for (const path of [`models/${code}.glb`, `models/${code}.json`, `public/covers/${code}.jpg`,
      `public/stills/${code}.jpg`, `public/stills/${code}-thumb.jpg`]) {
      assert(row.includes('](../' + path + ')'), '场景索引缺少 ' + path)
    }
  }
  for (const [, path] of index.matchAll(/\]\(([^)#]+)(?:#[^)]*)?\)/g)) {
    await access(new URL(path, import.meta.url))
  }
})
