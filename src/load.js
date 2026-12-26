// Limit both HTTP concurrency and the number of compressed chunks held in memory.
async function download(part, signal, progress, optional = false) {
  const url = '/parts/' + part.digest + '.bin'
  for (let attempt = 0; ; attempt++) {
    let offset = 0
    try {
      const response = await fetch(url, { signal, cache: attempt ? 'reload' : 'default' })
      if (!response.ok) throw new Error('HTTP ' + response.status)
      const data = new Uint8Array(part.size)
      const reader = response.body.getReader()
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        data.set(value, offset)
        offset += value.length
        progress(value.length)
      }
      if (offset !== part.size) throw new Error('分片长度不符')
      if (crypto.subtle) {
        const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', data))
        const hex = Array.from(hash, b => b.toString(16).padStart(2, '0')).join('')
        if (hex !== part.digest) throw new Error('分片校验失败')
      }
      return data
    } catch (error) {
      if (optional || signal.aborted || attempt === 1) throw error
      progress(-offset)
    }
  }
}

// Loaded only on a scene page. Share the WebAssembly instance with the
// optional bounds request and start compiling during the first download.
let decoder
function zstdDecoder() {
  return decoder ??= import('three/addons/libs/zstddec.module.js').then(async ({ ZSTDDecoder }) => {
    const codec = new ZSTDDecoder()
    await codec.init()
    return (data, size) => {
      if (!Number.isSafeInteger(size) || size < 1 || size > 8 * 1024 ** 2) throw new Error('分片原始长度异常')
      const bytes = codec.decode(data, size)
      if (bytes.length !== size) throw new Error('分片解压长度不符')
      return bytes
    }
  })
}

// Never hold up the initial view for optional acceleration data.
export function preloadBounds(scene, signal) {
  const result = {}
  if (scene.boundsPart && crypto.subtle) {
    const part = scene.boundsPart
    Promise.all([download(part, signal, () => {}, true), part.compression === 'zstd' && zstdDecoder()])
      .then(([data, decode]) => {
        if (!signal?.aborted) result.data = new Float32Array((decode ? decode(data, part.decodedSize) : data).buffer)
      })
      .catch(() => {}) // Missing or invalid data falls back to local computation.
  }
  return result
}

async function loadFrames(scene, signal, progress) {
  const bytes = new Uint8Array(scene.size)
  const decoder = zstdDecoder()
  let next = 0, offset = 0
  async function consume() {
    while (next < scene.parts.length) {
      signal.throwIfAborted()
      // Reserve the output range synchronously, then accept verified
      // frames in any order, including when an earlier one needs a retry.
      const part = scene.parts[next++]
      const start = offset
      offset += part.decodedSize
      const [data, decode] = await Promise.all([download(part, signal, progress), decoder])
      signal.throwIfAborted()
      bytes.set(decode(data, part.decodedSize), start)
    }
  }
  await Promise.all([consume(), consume(), consume()])
  if (offset !== scene.size) throw new Error('模型长度不符')
  return bytes.buffer
}

export async function loadModel(scene, onProgress, signal) {
  const total = scene.parts.reduce((sum, p) => sum + p.size, 0)
  let received = 0
  const controller = new AbortController()
  const abort = () => controller.abort()
  signal?.throwIfAborted()
  signal?.addEventListener('abort', abort, { once: true })
  const progress = delta => onProgress((received += delta) / total)
  try {
    if (scene.compression === 'zstd') return await loadFrames(scene, controller.signal, progress)
    return await loadGzip(scene, controller.signal, progress)
  } finally {
    signal?.removeEventListener('abort', abort)
    controller.abort()
  }
}

async function loadGzip(scene, signal, progress) {
  let next = 0
  // Feed gzip in order as soon as the head arrives. A slow third part
  // must not prevent decoding the first two or starting the fourth.
  const pending = []
  const source = new ReadableStream({
    async pull(stream) {
      while (pending.length < 3 && next < scene.parts.length) {
        const part = scene.parts[next++]
        pending.push(download(part, signal, progress).catch(error => ({ error })))
      }
      const chunk = await pending.shift()
      if (chunk.error) throw chunk.error
      stream.enqueue(chunk)
      if (!pending.length && next === scene.parts.length) stream.close()
    },
  })
  const reader = source.pipeThrough(new DecompressionStream('gzip'), { signal }).getReader()
  const glb = new Uint8Array(scene.size)
  let offset = 0
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    glb.set(value, offset)
    offset += value.length
  }
  if (offset !== scene.size) throw new Error('模型长度不符')
  return glb.buffer
}
