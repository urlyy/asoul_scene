// Convert self-contained GLBs into a cacheable set of bounded static files.
import { createReadStream } from 'node:fs'
import { mkdir, readFile, readdir, unlink, writeFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { createGzip } from 'node:zlib'
import { pipeline } from 'node:stream/promises'
import { splitScene } from '../src/culling.js'
import { bakeBounds } from './bakeBounds.mjs'
import { loadCatalog } from './catalog.mjs'

const partBytes = 8 * 1024 * 1024
const out = 'public/parts'
const catalog = []
const used = new Set()
const json = async path => JSON.parse(await readFile(path, 'utf8'))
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

async function packBounds(code) {
  const raw = await readFile('models/' + code + '.glb')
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

function validateCamera(camera, id) {
  const vector = (a, n) => Array.isArray(a) && a.length === n && a.every(Number.isFinite)
  if (!vector(camera?.position, 3) || !vector(camera.quaternion, 4) ||
    Math.abs(Math.hypot(...camera.quaternion) - 1) > 0.001 ||
    !Number.isFinite(camera.fov) || !(camera.fov > 0 && camera.fov < 179) ||
    (camera.shift && !vector(camera.shift, 2))) throw new Error(id + ' 初始机位参数不正确')
}

for (const entry of entries) {
  const { id, code } = entry
  const { camera } = await json('models/' + code + '.json')
  validateCamera(camera, id)
  const [cover, still, thumbnail] = await Promise.all([
    imageUrl('/covers/' + code + '.jpg'),
    imageUrl('/stills/' + code + '.jpg'),
    imageUrl('/stills/' + code + '-thumb.jpg'),
  ])
  const parts = []
  const glb = createReadStream('models/' + code + '.glb')
  const hash = createHash('sha256')
  let header, offset = 0
  const block = Buffer.allocUnsafe(partBytes)
  async function flush() {
    const data = block.subarray(0, offset)
    const digest = createHash('sha256').update(data).digest('hex')
    const file = digest + '.bin'
    await writeFile(out + '/' + file, data)
    used.add(file)
    parts.push({ digest, size: offset })
    offset = 0
  }
  await pipeline(glb, async function* (stream) {
    for await (const data of stream) {
      header ??= data.subarray(0, 12)
      hash.update(data)
      yield data
    }
  }, createGzip({ level: 6 }), async stream => {
    for await (const data of stream) {
      let start = 0
      while (start < data.length) {
        const bytes = data.copy(block, offset, start)
        start += bytes
        offset += bytes
        if (offset === partBytes) await flush()
      }
    }
    if (offset) await flush()
  })
  const size = glb.bytesRead
  if (header?.toString('ascii', 0, 4) !== 'glTF' || header.readUInt32LE(4) !== 2 ||
      header.readUInt32LE(8) !== size) throw new Error(id + ' 不是完整的 GLB 2.0')
  const sha256 = hash.digest('hex')
  const boundsPart = await packBounds(code)
  catalog.push({ ...entry, camera, sha256, cover, still, thumbnail, size, parts, boundsPart, boundsEnabled: splitScene(code) })
  const packed = parts.reduce((sum, p) => sum + p.size, 0)
  console.log('场景 ' + code, (size / 1048576).toFixed(2), 'MiB →', (packed / 1048576).toFixed(2), 'MiB,', parts.length, '片')
}
// Only remove obsolete files with our exact content-addressed naming convention.
for (const file of await readdir(out)) {
  if (/^[a-f0-9]{64}\.bin$/.test(file) && !used.has(file)) await unlink(out + '/' + file)
}
await writeFile('src/catalog.generated.json', JSON.stringify(catalog, null, 2) + '\n')
