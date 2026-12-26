import { createElement, ArrowLeft, ArrowUpRight, EyeOff, Maximize, Minimize, MouseLeft, Mouse } from 'lucide'
import catalog from './catalog.generated.json'
import { site } from './site.js'
import { showGallery } from './gallery.js'
import { loadModel, preloadBounds } from './load.js'
import { bindControls } from './controls.js'

const $ = selector => document.querySelector(selector)
const loading = $('#loading')
const url = new URL(location.href)
const sceneId = url.searchParams.get('scene')
// Keep old A–U bookmarks working without depending on the catalog order.
const code = /^[A-U]$/i.test(sceneId) ? String(sceneId.toUpperCase().charCodeAt(0) - 64) : sceneId
const scene = catalog.find(item => item.code === code) ?? catalog.find(item => item.id === sceneId)
if (scene && scene.code !== sceneId) {
  url.searchParams.set('scene', scene.code)
  history.replaceState(history.state, '', url)
}
const mobile = navigator.userAgentData?.mobile ||
  /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) ||
  (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)

function showAlbum() {
  document.title = $('#siteName').textContent = site.name
  if (site.githubUrl) $('#github').href = site.githubUrl
  else {
    $('#github').setAttribute('aria-disabled', 'true')
    $('#github').title = 'GitHub链接暂未开放'
  }
  const photos = $('#photos')
  // The browser's default lazy-load distance can cover the whole album.
  // Observe the scroll container so restoring a row also starts there.
  const covers = window.IntersectionObserver && new IntersectionObserver(entries => {
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting || !target.dataset.cover) continue
      covers.unobserve(target)
      target.src = target.dataset.cover
      delete target.dataset.cover
    }
  }, { root: $('#album'), rootMargin: '400px 0px' })
  for (const entry of catalog) {
    const card = $('#photo').content.firstElementChild.cloneNode(true)
    card.href = '/?scene=' + entry.code
    card.querySelector('strong').textContent = '场景 ' + entry.code
    card.querySelector('span').append(createElement(ArrowUpRight))
    const image = card.querySelector('img')
    if (covers) {
      image.dataset.cover = entry.cover
      covers.observe(image)
    } else {
      image.loading = 'lazy'
      image.src = entry.cover
    }
    photos.append(card)
  }
  loading.remove()
  $('#album').hidden = false
  showGallery(catalog)
  // Return to the same row even from a full-page scene navigation.
  try {
    const offset = sessionStorage.getItem('albumScroll')
    if (offset !== null) $('#album').scrollTop = Number(offset)
    sessionStorage.removeItem('albumScroll')
    photos.addEventListener('click', event => {
      if (event.target.closest('a.photo') && !event.ctrlKey && !event.metaKey) {
        sessionStorage.setItem('albumScroll', String($('#album').scrollTop))
      }
    })
  } catch { /* Browsing still works when storage is disabled. */ }
}

function message(title, text) {
  $('#loading h2').textContent = title
  $('#loading p').textContent = text
  $('.progress').hidden = true
}
function syncFullscreen() {
  const full = !!document.fullscreenElement
  $('#expand').replaceChildren(createElement(full ? Minimize : Maximize))
  $('#fullLabel').textContent = full ? '退出全屏' : '全屏'
}
async function toggleFullscreen() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen()
    else await document.documentElement.requestFullscreen()
  } catch {
    $('#notice').textContent = '无法切换全屏，请使用浏览器的全屏快捷键'
    $('#notice').hidden = false
    setTimeout(() => { $('#notice').hidden = true }, 3000)
  }
}

const session = new AbortController()
const { signal } = session

function returnToAlbum(event) {
  if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  event.preventDefault()
  history.replaceState(null, '', '/')
  session.abort()
  document.body.classList.remove('clean')
  for (const element of document.querySelectorAll('#back, #viewport, #ui, #notice')) element.hidden = true
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {})
  showAlbum()
}

async function start() {
  if (sceneId === null) return showAlbum()
  $('#back').prepend(createElement(ArrowLeft))
  $('#back').addEventListener('click', returnToAlbum, { signal })
  $('#back').hidden = false
  if (mobile) return message('请使用电脑打开三维场景', '场景漫游需要键盘和鼠标。点击「返回」可继续浏览首页。')
  if (!scene) return message('没有找到这个场景', '请返回首页选择场景。')
  const title = '场景 ' + scene.code
  document.title = title + ' · ' + site.name
  $('#sceneName').textContent = $('#loading h2').textContent = title
  const canvas = $('#viewport')
  canvas.hidden = false
  if (!window.DecompressionStream || !window.WebGL2RenderingContext) {
    return message('浏览器不支持', '请使用支持WebGL 2和流式解压的新版电脑浏览器。')
  }
  $('#eye').append(createElement(EyeOff))
  $('#drag').append(createElement(MouseLeft))
  $('#wheel').append(createElement(Mouse))
  syncFullscreen()
  document.addEventListener('fullscreenchange', syncFullscreen, { signal })

  let percent = -1
  const progress = ratio => {
    if (signal.aborted) return
    const next = Math.floor(100 * ratio)
    if (next === percent) return
    percent = next
    $('.progress i').style.width = Math.round(90 * ratio) + '%'
    $('#loading p').textContent = ratio === 1 ? '正在准备画面…' : '正在加载场景　' + percent + '%'
  }
  progress(0)
  const bounds = scene.boundsEnabled !== false && preloadBounds(scene, signal)
  let decoder, viewer, failed = false
  const modules = import('./viewer.js').then(module => {
    if (!signal.aborted && !failed) decoder = module.preloadScene(scene.code, signal)
    return module
  })
  try {
    const [{ createViewer }, buffer] = await Promise.all([modules, loadModel(scene, progress, signal)])
    if (signal.aborted) return
    viewer = await createViewer(canvas, scene, buffer, { signal, bounds, decoder })
  } catch (error) {
    failed = true
    decoder?.dispose()
    throw error
  }
  if (signal.aborted) return
  bindControls(viewer.canvas, viewer, scene, toggleFullscreen, signal)
  $('.progress i').style.width = '100%'
  $('#ui').hidden = false
  loading.classList.add('ready')
  setTimeout(() => loading.remove(), 180)
}

start().catch(error => {
  if (signal.aborted) return
  console.error(error)
  const hint = /webgl/i.test(error.message) ? '请开启浏览器硬件加速，并确认显卡支持WebGL 2。' : '请检查网络连接，然后重试。'
  message('场景加载失败', hint)
  $('#retry').href = location.href
  $('#retry').hidden = false
})
