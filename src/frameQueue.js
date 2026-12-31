// Keep one frame of overlap, but avoid submitting an old camera pose a
// whole GPU frame early when the GPU is slower than requestAnimationFrame.
export function createFrameQueue(gl) {
  const pending = []
  let busy = false
  let lastPoll = 0, lastSubmit = 0, lastReady = 0
  let interval = 1000 / 60, frameTime = 0

  function reset() {
    pending.length = 0
    busy = false
    lastPoll = lastSubmit = lastReady = frameTime = 0
    interval = 1000 / 60
  }

  function canDraw(moving, now) {
    const dt = now - lastPoll
    lastPoll = now
    // Ignore missed callbacks when estimating the display interval.
    if (dt > 3 && dt < 22) interval += (dt - interval) * .12
    if (!pending.length || dt > 150) lastReady = frameTime = 0
    const count = pending.length
    while (pending.length) {
      if (gl.clientWaitSync(pending[0], 0, 0) === gl.TIMEOUT_EXPIRED) break
      gl.deleteSync(pending.shift())
    }
    const finished = count - pending.length
    // Remember missed opportunities even if both fences finish together
    // before the next successful submission.
    busy = moving && (busy || pending.length > 0)
    if (finished) {
      if (lastReady && now - lastReady < 250) {
        // Completion spacing estimates throughput even with two frames
        // queued. Respond quickly when a turn reveals a cheaper view.
        const sample = (now - lastReady) / finished
        const weight = sample < frameTime ? .65 : .3
        frameTime = frameTime ? frameTime + weight * (sample - frameTime) : sample
      }
      lastReady = now
    }
    if (!pending.length) return true
    if (pending.length >= 2) return false
    if (!moving) return true
    // Leave two callbacks of headroom for polling uncertainty and submission.
    // Never sleep or block input. The next callback sees the newest pose.
    const delay = Math.min(75, frameTime - 2 * interval)
    return now - Math.max(lastSubmit, lastReady) >= delay
  }

  function submitted(now) {
    busy = false
    const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)
    if (fence) {
      pending.push(fence)
      lastSubmit = now
    }
  }

  function dispose() {
    for (const fence of pending) gl.deleteSync(fence)
    reset()
  }

  return { canDraw, submitted, reset, dispose, get busy() { return busy } }
}
