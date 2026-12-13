import { createElement, ChevronLeft, ChevronRight, Download, X } from 'lucide'

export function showGallery(images) {
  const $ = selector => document.querySelector(selector)
  const strip = $('#stills')
  const prev = $('#stripPrev'), next = $('#stripNext')
  const box = $('#lightbox'), frame = $('#stillFrame')
  const status = $('#stillStatus'), download = $('#download')
  let current = 0

  for (const [selector, icon] of [
    ['#stripPrev', ChevronLeft], ['#stripNext', ChevronRight],
    ['#prevStill', ChevronLeft], ['#nextStill', ChevronRight],
    ['#download', Download], ['#closeStill', X],
  ]) $(selector).prepend(createElement(icon, { 'aria-hidden': 'true' }))

  // Only the selected full-resolution image is fetched. Replacing the element
  // also keeps a slow previous request from changing the active caption.
  function display(index) {
    current = (index + images.length) % images.length
    const { code, still } = images[current]
    const title = '场景 ' + code
    $('#stillName').textContent = title
    $('#stillCount').textContent = (current + 1) + ' / ' + images.length
    download.href = still
    download.download = code + '.jpg'
    status.textContent = '正在加载原图…'
    const image = new Image()
    image.alt = title + ' 截图'
    image.hidden = true
    image.onload = () => {
      if (!frame.contains(image)) return
      status.textContent = ''
      image.hidden = false
    }
    image.onerror = () => {
      if (frame.contains(image)) status.textContent = '原图加载失败，请稍后重试。'
    }
    frame.replaceChildren(image)
    image.src = still
    if (!box.open) box.showModal()
  }

  for (const [index, { code, thumbnail }] of images.entries()) {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'still'
    button.setAttribute('aria-label', '查看场景 ' + code + ' 原图')
    button.setAttribute('aria-haspopup', 'dialog')
    button.setAttribute('aria-controls', 'lightbox')
    const image = new Image()
    image.alt = ''
    image.draggable = false
    if (index >= 6) image.loading = 'lazy'
    image.src = thumbnail
    const label = document.createElement('span')
    label.textContent = code
    button.append(image, label)
    button.onclick = () => display(index)
    strip.append(button)
  }
  function updateArrows() {
    prev.disabled = strip.scrollLeft < 1
    next.disabled = strip.scrollWidth - strip.clientWidth - strip.scrollLeft < 1
  }
  const scrollPage = direction => {
    const gap = parseFloat(getComputedStyle(strip).columnGap)
    const motion = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'
    strip.scrollBy({ left: direction * (strip.clientWidth + gap), behavior: motion })
  }
  prev.onclick = () => scrollPage(-1)
  next.onclick = () => scrollPage(1)
  strip.addEventListener('scroll', updateArrows)
  new ResizeObserver(updateArrows).observe(strip)
  updateArrows()
  strip.addEventListener('wheel', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || Math.abs(event.deltaX) >= Math.abs(event.deltaY)) return
    // Leave vertical page scrolling alone when the strip reaches either end.
    if (event.deltaY < 0 ? prev.disabled : next.disabled) return
    event.preventDefault()
    const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? strip.clientWidth : 1
    strip.scrollLeft += event.deltaY * unit
  }, { passive: false })
  strip.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return
    const target = {
      ArrowLeft: event.target.previousElementSibling, ArrowRight: event.target.nextElementSibling,
      Home: strip.firstElementChild, End: strip.lastElementChild,
    }[event.key]
    if (target) {
      event.preventDefault()
      target.focus()
      target.scrollIntoView({ block: 'nearest', inline: 'nearest' })
    }
  })

  $('#prevStill').onclick = () => display(current - 1)
  $('#nextStill').onclick = () => display(current + 1)
  $('#closeStill').onclick = () => box.close()
  // A drag from the picture can also produce a click on its parent.
  let press
  box.addEventListener('pointerdown', event => {
    press = event.target.matches('#lightbox, header, .still-stage, #stillFrame') ? event : null
  })
  box.addEventListener('click', event => {
    if (press?.target === event.target &&
        Math.hypot(event.clientX - press.clientX, event.clientY - press.clientY) < 5) box.close()
    press = null
  })
  box.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault()
      display(current + (event.key === 'ArrowLeft' ? -1 : 1))
    }
  })
  // The browser queues "close". A fast keyboard user may have reopened it.
  box.addEventListener('close', () => {
    if (!box.open) frame.replaceChildren()
  })
}
