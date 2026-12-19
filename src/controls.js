// Preserve travel through occasional slow frames, but cap long stalls.
export const maxFrameDeltaMs = 200

const flightKeys = new Set([
  'KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE', 'ShiftLeft', 'ShiftRight',
  'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'KeyZ',
])

export function bindControls(canvas, viewer, scene, toggleFullscreen, signal) {
  const keys = new Set()
  const held = code => +keys.has(code)
  let dragging = null
  function stop() {
    keys.clear()
    dragging = null
  }
  window.addEventListener('blur', stop, { signal })
  document.addEventListener('visibilitychange', stop, { signal })
  window.addEventListener('keydown', event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return
    const key = event.code
    if (flightKeys.has(key)) {
      event.preventDefault()
      keys.add(key)
    } else if (!event.repeat) {
      if (key === 'KeyH') document.body.classList.toggle('clean')
      if (key === 'KeyF') toggleFullscreen()
      if (key === 'KeyR') {
        stop()
        viewer.reset()
      }
    }
  }, { signal })
  window.addEventListener('keyup', event => keys.delete(event.code), { signal })

  canvas.addEventListener('wheel', event => {
    event.preventDefault()
    const pixels = event.deltaY * (event.deltaMode ? 16 : 1)
    viewer.zoom(Math.max(-.3, Math.min(.3, -pixels * .001)))
  }, { passive: false, signal })
  canvas.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'mouse' || e.button !== 0) return
    canvas.setPointerCapture(e.pointerId)
    dragging = { x: e.clientX, y: e.clientY }
  }, { signal })
  canvas.addEventListener('pointermove', e => {
    if (!dragging || e.pointerType !== 'mouse') return
    const scale = held('KeyZ') ? .16 : 1
    viewer.drag((e.clientX - dragging.x) * scale, (e.clientY - dragging.y) * scale)
    dragging = { x: e.clientX, y: e.clientY }
  }, { signal })
  canvas.addEventListener('lostpointercapture', () => { dragging = null }, { signal })

  let last = performance.now()
  function frame(now) {
    if (signal?.aborted) return
    const dt = Math.min(maxFrameDeltaMs, Math.max(0, now - last)) / 1000
    last = now
    const rate = held('KeyZ') ? .16 : held('ShiftLeft') || held('ShiftRight') ? 3 : 1
    const yaw = held('ArrowLeft') - held('ArrowRight')
    const pitch = held('ArrowUp') - held('ArrowDown')
    const turn = dt * (rate < 1 ? .18 : 1.1)
    if (yaw || pitch) viewer.rotate(yaw * turn, pitch * turn)
    const x = held('KeyD') - held('KeyA')
    const y = held('KeyQ') - held('KeyE')
    const z = held('KeyW') - held('KeyS')
    if (x || y || z) viewer.move(x, y, z, scene.speed * rate * dt)
    viewer.render()
    requestAnimationFrame(frame)
  }
  requestAnimationFrame(frame)
}
