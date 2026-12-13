// Limit both HTTP concurrency and the number of compressed chunks held in memory.
async function download(part, signal, progress) {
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
      if (signal.aborted || attempt === 1) throw error
      progress(-offset)
    }
  }
}

export async function loadModel(scene, onProgress, signal) {
  const total = scene.parts.reduce((sum, p) => sum + p.size, 0)
  let received = 0, next = 0
  const controller = new AbortController()
  const abort = () => controller.abort()
  signal?.throwIfAborted()
  signal?.addEventListener('abort', abort, { once: true })
  const progress = delta => onProgress((received += delta) / total)
  const source = new ReadableStream({
    async pull(stream) {
      const batch = scene.parts.slice(next, next + 3)
      const data = await Promise.all(batch.map(p => download(p, controller.signal, progress)))
      data.forEach(chunk => stream.enqueue(chunk))
      next += batch.length
      if (next === scene.parts.length) stream.close()
    },
  })
  try {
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
  } finally {
    signal?.removeEventListener('abort', abort)
    controller.abort()
  }
}
