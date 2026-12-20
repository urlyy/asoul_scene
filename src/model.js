import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { decodeMesh, gridExtension } from './meshCodec.js'

// Own the workers per load so returning to the album cancels even queued jobs.
// Keep the GLB intact until parsing finishes, including for worker fallbacks.
export function createDecoder(signal) {
  const workers = []
  const pending = new Map()
  let next = 0, watchdog

  function stop(retry) {
    clearTimeout(watchdog)
    for (const slot of workers) slot.worker.terminate()
    workers.length = 0
    signal?.removeEventListener('abort', dispose)
    for (const { args, resolve, reject } of pending.values()) {
      if (retry && !signal?.aborted) resolve(decodeMesh(...args))
      else reject(signal?.reason ?? new Error('模型解码已结束'))
    }
    pending.clear()
  }
  const dispose = () => stop(false)
  const fallback = () => stop(true)
  if (!signal?.aborted && typeof Worker !== 'undefined' && globalThis.navigator?.hardwareConcurrency > 2) {
    try {
      for (let i = 0; i < 2; i++) {
        const worker = new Worker(new URL('./meshWorker.js', import.meta.url), { type: 'module' })
        const slot = { worker, load: 0 }
        workers.push(slot)
        worker.onmessage = ({ data: { id, bytes, error } }) => {
          const job = pending.get(id)
          if (!job) return
          pending.delete(id)
          if (!pending.size) clearTimeout(watchdog)
          slot.load -= job.size
          if (error) job.reject(new Error(error))
          else job.resolve(bytes)
        }
        worker.onmessageerror = worker.onerror = event => {
          event.preventDefault()
          fallback()
        }
      }
      signal?.addEventListener('abort', dispose, { once: true })
    } catch {
      fallback()
    }
  }

  async function decodeGltfBufferAsync(count, stride, source, mode, filter, scale) {
    signal?.throwIfAborted()
    const size = count * stride
    if (!workers.length || size < 65536) return decodeMesh(count, stride, source, mode, filter, scale)
    const slot = workers[0].load <= workers[1].load ? workers[0] : workers[1]
    const id = next++
    const args = [count, stride, source, mode, filter, scale]
    return new Promise((resolve, reject) => {
      // A blocked module fetch may leave the worker alive without an error.
      // Only start the timer when decoding begins, not during model transfer.
      if (!pending.size) watchdog = setTimeout(fallback, 3000)
      pending.set(id, { args, size, resolve, reject })
      slot.load += size
      try {
        const copy = source.slice()
        slot.worker.postMessage({ id, args: [count, stride, copy, mode, filter, scale] }, [copy.buffer])
      } catch {
        fallback()
      }
    })
  }
  return { supported: true, decodeGltfBufferAsync, dispose }
}

export function modelLoader(decoder) {
  return new GLTFLoader().setMeshoptDecoder(decoder).register(parser => ({
    name: gridExtension,
    loadBufferView(index) {
      const view = parser.json.bufferViews[index]
      const grid = view.extensions?.[gridExtension]
      if (!grid) return
      const { buffer, byteOffset, byteLength, count, byteStride, scale } = grid
      if (count * byteStride !== view.byteLength || ![8, 12].includes(byteStride) || !scale) {
        throw new Error('模型坐标长度不符')
      }
      return parser.getDependency('buffer', buffer).then(async bin => {
        const source = new Uint8Array(bin, byteOffset, byteLength)
        const data = await decoder.decodeGltfBufferAsync(count, byteStride, source, 'ATTRIBUTES', undefined, scale)
        return data.buffer
      })
    },
  }))
}
