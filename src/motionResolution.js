// Change resolution only after sustained GPU backpressure while navigating.
// A long shader compile, sparse mouse events or a slow display alone should
// not trigger a resize. Hold the smaller buffer until the camera rests.
export function motionResolution(extent) {
  let size = extent, last, samples = 0, slow = 0, elapsed = 0
  return (moving, busy, now, limit = extent) => {
    const dt = now - last
    if (!moving) {
      if (dt >= 160) {
        size = extent
        last = undefined
        samples = slow = elapsed = 0
      }
    } else {
      last = now
      size = Math.min(size, limit)
      if (dt > 250 && !busy) samples = slow = elapsed = 0
      else if (dt > 0 && size > 1440) {
        elapsed += Math.min(dt, 80)
        if (busy && dt >= 25) slow++
        if (++samples === 8) {
          if (slow >= 3 && elapsed >= 8 * 25) {
            size = Math.max(1440, Math.min(1920, Math.round(size * .75)))
          }
          samples = slow = elapsed = 0
        }
      }
    }
    return size / extent
  }
}
