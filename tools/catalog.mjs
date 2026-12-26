import { readFile } from 'node:fs/promises'

export function imagePaths(code) {
  return {
    cover: '/covers/' + code + '.jpg',
    still: '/stills/' + code + '.jpg',
    thumbnail: '/stills/' + code + '-thumb.jpg',
  }
}

export async function loadCatalog() {
  const scenes = JSON.parse(await readFile('models/scenes.json', 'utf8'))
  if (!Array.isArray(scenes) || !scenes.length) throw new Error('models/scenes.json 需要至少一个场景')
  const codes = new Set(), ids = new Set()
  for (const { code, id, speed } of scenes) {
    if (typeof code !== 'string' || !/^[1-9][0-9]*$/.test(code) || codes.has(code)) {
      throw new Error('场景编号错误或重复 ' + code)
    }
    if (typeof id !== 'string' || !/^[a-z0-9-]+$/.test(id) || ids.has(id)) {
      throw new Error('场景 ID 错误或重复 ' + id)
    }
    if (!Number.isFinite(speed) || speed <= 0) throw new Error('场景 ' + code + ' 的 speed 必须是正数')
    codes.add(code)
    ids.add(id)
  }
  return scenes
}

export async function loadCamera(code) {
  const data = JSON.parse(await readFile('models/' + code + '.json', 'utf8'))
  const camera = data?.camera
  const vector = (a, n) => Array.isArray(a) && a.length === n && a.every(Number.isFinite)
  if (!vector(camera?.position, 3) || !vector(camera.quaternion, 4) ||
    Math.abs(Math.hypot(...camera.quaternion) - 1) > 0.001 ||
    !Number.isFinite(camera.fov) || !(camera.fov > 0 && camera.fov < 179) ||
    (camera.shift !== undefined && !vector(camera.shift, 2)) || Object.keys(data).length !== 1) {
    throw new Error('场景 ' + code + ' 需要一个有效的默认机位')
  }
  return camera
}

// Batch exports leave manually supplied GLBs alone. Select by number first
// so a numeric internal ID cannot overwrite another scene with that number.
export function selectScenes(scenes, keys, { surfaceOnly = false } = {}) {
  if (!keys.length) {
    if (surfaceOnly) return scenes.filter(s => s.code !== '1' && s.lighting === 'surface')
    return scenes.filter(s => s.lighting === 'surface' || s.lighting === 'piano')
  }
  const selected = new Set()
  for (const key of keys) {
    const scene = scenes.find(s => s.code === key) ?? scenes.find(s => s.id === key)
    if (!scene) throw new Error('未知场景 ' + key)
    if (surfaceOnly && scene.code === '1') throw new Error('场景 1 请使用 tools/export_piano.py')
    if (selected.has(scene)) throw new Error('场景编号重复 ' + scene.code)
    selected.add(scene)
  }
  return scenes.filter(s => selected.has(s))
}
