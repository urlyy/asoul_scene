// Convert self-contained GLBs into a cacheable set of bounded static files.
import { mkdir, readFile, readdir, unlink, writeFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { webModel } from './webModel.mjs'
import { splitScene } from '../src/culling.js'
import { bakeBounds } from './bakeBounds.mjs'
import { loadCamera, loadCatalog } from './catalog.mjs'

const partBytes = 8 * 1024 * 1024
const out = 'public/parts'
const catalog = []
const used = new Set()
const entries = await loadCatalog()
await mkdir(out, { recursive: true })

async function imageUrl(path) {
  const data = await readFile('public' + path).catch(error => {
    if (error.code !== 'ENOENT' || !path.startsWith('/covers/')) throw error
    throw new Error('缺少封面 public' + path + '，请在本机运行 npm run covers 并提交生成的图片。')
  })
  const version = createHash('sha256').update(data).digest('hex').slice(0, 20)
  return path + '?v=' + version
}

async function packBounds(code, raw) {
  const buffer = raw.byteLength === raw.buffer.byteLength ? raw.buffer :
    raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength)
  const data = await bakeBounds(buffer, code)
  console.log('场景', code, '预计算', data.byteLength, 'bytes')
  if (data.length) {
    const digest = createHash('sha256').update(data).digest('hex')
    await writeFile(out + '/' + digest + '.bin', data)
    used.add(digest + '.bin')
    return { digest, size: data.byteLength }
  }
}

for (const entry of entries) {
  const { code } = entry
  const camera = await loadCamera(code)
  const [cover, still, thumbnail] = await Promise.all([
    imageUrl('/covers/' + code + '.jpg'),
    imageUrl('/stills/' + code + '.jpg'),
    imageUrl('/stills/' + code + '-thumb.jpg'),
  ])

  const raw = await readFile('models/' + code + '.glb')
  const boundsPart = await packBounds(code, raw)
  const { glb, gzip } = await webModel(raw)
  const parts = []
  for (let offset = 0; offset < gzip.length; offset += partBytes) {
    const data = gzip.subarray(offset, offset + partBytes)
    const digest = createHash('sha256').update(data).digest('hex')
    const file = digest + '.bin'
    await writeFile(out + '/' + file, data)
    used.add(file)
    parts.push({ digest, size: data.length })
  }
  const sha256 = createHash('sha256').update(glb).digest('hex')
  const sourceSha256 = glb === raw ? sha256 : createHash('sha256').update(raw).digest('hex')
  catalog.push({ ...entry, camera, sha256, sourceSha256, cover, still, thumbnail, size: glb.length,
    parts, boundsPart, boundsEnabled: splitScene(code) })
  console.log('场景 ' + code, (raw.length / 1048576).toFixed(2), 'MiB →',
    (gzip.length / 1048576).toFixed(2), 'MiB,', parts.length, '片')
}
// Only remove obsolete files with our exact content-addressed naming convention.
for (const file of await readdir(out)) {
  if (/^[a-f0-9]{64}\.bin$/.test(file) && !used.has(file)) await unlink(out + '/' + file)
}
await writeFile('src/catalog.generated.json', JSON.stringify(catalog, null, 2) + '\n')
