import { decodeMesh } from './meshCodec.js'

self.onmessage = async ({ data: { id, args } }) => {
  try {
    const bytes = await decodeMesh(...args)
    self.postMessage({ id, bytes }, [bytes.buffer])
  } catch (error) {
    self.postMessage({ id, error: error.message })
  }
}
