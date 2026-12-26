// Check the editable album without generating parts or requiring a previous build.
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { isDeepStrictEqual } from 'node:util'
import { imagePaths, loadCamera, loadCatalog } from './catalog.mjs'
import { checkImage, checkMetadata, checkScene, digest } from './assets.mjs'
import { readGlb } from './webModel.mjs'

const scenes = await loadCatalog()
const packed = await readFile('src/catalog.generated.json', 'utf8').then(JSON.parse, error => {
  if (error.code !== 'ENOENT') throw error
})
const widths = { cover: 1600, still: 2560, thumbnail: 480 }
const rows = []
for (const entry of scenes) {
  const { code } = entry
  const camera = await loadCamera(code)
  const model = 'models/' + code + '.glb'
  const data = await readFile(model)
  const { json } = readGlb(data)
  checkScene(json, code)
  checkMetadata(data, model)
  const sha256 = digest(data)
  const images = {}
  for (const [key, path] of Object.entries(imagePaths(code))) {
    images[key] = checkImage(await readFile('public' + path), path, widths[key])
  }
  const old = packed?.find(item => item.code === code)
  const changes = []
  if (!old) changes.push(packed ? '清单缺项' : '无打包清单')
  else {
    if ((old.sourceSha256 ?? old.sha256) !== sha256) changes.push('GLB')
    if (!isDeepStrictEqual(old.camera, camera)) changes.push('机位')
    if (Object.keys(images).some(key => images[key] !== old[key])) changes.push('图片')
    const { camera: _, parts, sha256: hash, sourceSha256, size, compression, boundsPart, boundsEnabled,
      cover, still, thumbnail, ...settings } = old
    if (!isDeepStrictEqual(settings, entry)) changes.push('配置')
  }
  const bytes = data.length
  rows.push({ code, model, bytes, sha256, camera, images, changes })
  console.log('场景', code, (bytes / 1048576).toFixed(2), 'MiB', changes.join('、') || '与打包清单一致')
}
if (packed && !isDeepStrictEqual(packed.map(s => s.code), scenes.map(s => s.code))) {
  console.log('打包清单与当前场景的编号或顺序不同')
}
await mkdir('.work', { recursive: true })
await writeFile('.work/source-assets.json', JSON.stringify(rows, null, 2) + '\n')
console.log(rows.length, '个场景的源文件通过核查，记录见 .work/source-assets.json')
