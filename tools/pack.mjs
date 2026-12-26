// Convert self-contained GLBs into a cacheable set of bounded static files.
import { mkdir, readFile, readdir, unlink, writeFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { constants, gzipSync, zstdCompressSync } from 'node:zlib'
import { webModel } from './webModel.mjs'
import { splitScene } from '../src/culling.js'
import { bakeBounds } from './bakeBounds.mjs'
import { imagePaths, loadCamera, loadCatalog } from './catalog.mjs'

const partBytes = 8 * 1024 * 1024
const out = 'public/parts'
const catalog = []
const used = new Set()
const entries = await loadCatalog()
await mkdir(out, { recursive: true })

const compress = data => zstdCompressSync(data, {
  params: { [constants.ZSTD_c_compressionLevel]: 17 },
})

async function writePart(data, decodedSize) {
  const digest = createHash('sha256').update(data).digest('hex')
  const file = digest + '.bin'
  await writeFile(out + '/' + file, data)
  used.add(file)
  return { digest, size: data.length, decodedSize }
}

async function packModel(glb, gzip) {
  // Each frame decodes independently. Keep both compressed and decoded
  // chunks bounded, even when a chunk consists entirely of JPEG data.
  const chunks = []
  let size = 0
  for (let offset = 0; offset < glb.length; offset += partBytes) {
    const raw = glb.subarray(offset, offset + partBytes)
    const data = compress(raw)
    if (data.length > partBytes) break
    chunks.push({ data, length: raw.length })
    size += data.length
  }
  const parts = []
  // Include the cost of fetching the decoder on a cold visit.
  if (chunks.length === Math.ceil(glb.length / partBytes) && size + 40960 < gzip.length) {
    for (const chunk of chunks) parts.push(await writePart(chunk.data, chunk.length))
    return { parts, compression: 'zstd', size }
  }
  const dense = gzipSync(glb, { level: 9 })
  if (dense.length < gzip.length) gzip = dense
  for (let offset = 0; offset < gzip.length; offset += partBytes) {
    parts.push(await writePart(gzip.subarray(offset, offset + partBytes)))
  }
  return { parts, size: gzip.length }
}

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
    const bytes = Buffer.from(data.buffer, data.byteOffset, data.byteLength)
    const compressed = compress(bytes)
    return compressed.length + 40960 < bytes.length
      ? { ...await writePart(compressed, bytes.length), compression: 'zstd' }
      : writePart(bytes)
  }
}

for (const entry of entries) {
  const { code } = entry
  const camera = await loadCamera(code)
  const paths = imagePaths(code)
  const [cover, still, thumbnail] = await Promise.all([
    imageUrl(paths.cover), imageUrl(paths.still), imageUrl(paths.thumbnail),
  ])

  const raw = await readFile('models/' + code + '.glb')
  const boundsEnabled = splitScene(code)
  const boundsPart = boundsEnabled ? await packBounds(code, raw) : undefined
  const { glb, gzip } = await webModel(raw)
  const { parts, compression, size } = await packModel(glb, gzip)
  const sha256 = createHash('sha256').update(glb).digest('hex')
  const sourceSha256 = glb === raw ? sha256 : createHash('sha256').update(raw).digest('hex')
  catalog.push({ ...entry, camera, sha256, sourceSha256, cover, still, thumbnail, size: glb.length,
    parts, compression, boundsPart, boundsEnabled })
  console.log('场景 ' + code, (raw.length / 1048576).toFixed(2), 'MiB →',
    (size / 1048576).toFixed(2), 'MiB,', parts.length, '片', compression ?? 'gzip')
}
// Only remove obsolete files with our exact content-addressed naming convention.
for (const file of await readdir(out)) {
  if (/^[a-f0-9]{64}\.bin$/.test(file) && !used.has(file)) await unlink(out + '/' + file)
}
await writeFile('src/catalog.generated.json', JSON.stringify(catalog, null, 2) + '\n')
