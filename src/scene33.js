import path from './scene33Path.json'
import { Euler, Quaternion, Group } from 'three'

// Distant branches and bright fine print can cross several texels per sample.
// Keep the original texels on a close view. Widen the footprint as the
// projected artwork narrows, and use continuous coverage on leaf cutouts.
function filter33(mat) {
  if (mat.transparent) mat.depthWrite = false
  // The narrow indicator is seen side-on while turning past the column.
  if (mat.name === '灯箱提示' && mat.map) mat.map.anisotropy = 1
  const foliage = /^(leaf|bloom)\d$/.test(mat.name)
  const fine = ['灯箱提示', '烟火', '灯杆横屏', '手写便签', '餐牌', '宠物立牌'].includes(mat.name)
  const print = ['橱窗便签','饰品铭牌','店门蓝贴','侧门图案','宠物店灯字','Diana','小方砖','首饰彩牌','Winter', 'Trio', 'Destination', 'Flag', '车身三人贴绘', '候车亭深灰饰面', 'Promenade'].includes(mat.name)
  if (mat.alphaTest > 0) mat.alphaToCoverage = true
  if (!foliage && !fine && !print) return
  const scale = foliage ? 1.92 : fine ? 2.38 : 1.59
  const illustrated = ['Trio', '车身三人贴绘', 'Winter'].includes(mat.name)
  mat.customProgramCacheKey = () => '33:surface:' + scale + ':' + illustrated
  mat.onBeforeCompile = (shader, renderer) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `
      vec2 u = dFdx(vMapUv), v = dFdy(vMapUv);
      vec2 size = vec2(textureSize(map, 0));
      float sx = length(u * size), sy = length(v * size);
      float span = max(sx, sy);
      float skew = span / max(.01, min(sx, sy));
      float footprint = mix(1.0, ${scale}, smoothstep(0.65, 2.7, span));
      float grazing = smoothstep(2.3, 5.6, skew) * smoothstep(1.5, 4.0, span);
      footprint *= 1.0 + .9 * grazing;
      // Limit repeated high-contrast detail under extreme foreshortening.
      ${illustrated ? 'footprint *= 1.0 + 1.16 * smoothstep(1.3, 3.0, skew) * smoothstep(.58, 2.22, span);' : ''}
      float base = max(sx,sy) / 3.4;
      u *= mix(1.,max(1.,base/max(.001,sx)),grazing);
      v *= mix(1.,max(1.,base/max(.001,sy)),grazing);
      diffuseColor *= textureGrad(map, vMapUv, u * footprint, v * footprint);
    `)
    if (foliage) {
      const msaa = renderer.getContext().getContextAttributes()?.antialias
      shader.fragmentShader = shader.fragmentShader.replace('#include <alphatest_fragment>', msaa ? `
        diffuseColor.a = clamp((diffuseColor.a - alphaTest) * 1.16 + .5, 0., 1.);
        if (diffuseColor.a < .001) discard;
      ` : 'if (diffuseColor.a < alphaTest) discard;')
    }
  }
}

const endTime = path.at(-1)[0]

// Each record has a time, seven values, and their derivatives in seconds.
export function poseAt(seconds) {
  const t = Math.min(endTime, Math.max(0, seconds))
  let lo = 1, hi = path.length - 1
  while (lo < hi) {
    const mid = (lo + hi) >>> 1
    if (path[mid][0] < t) lo = mid + 1
    else hi = mid
  }
  const i = lo
  const a = path[i - 1], b = path[i], step = b[0] - a[0]
  const u = (t - a[0]) / step
  const v = u * u * (3 - 2 * u)
  const row = a.slice(1, 8).map((x, j) =>
    x + (b[j + 1] - x) * v + step * u * (1 - u) * ((1 - u) * a[j + 8] - u * b[j + 8]))
  const [x,y,z,yaw,pitch,bank,lens] = row
  const rad = Math.PI / 180
  const q = new Quaternion().setFromEuler(new Euler(pitch * rad, yaw * rad, bank * rad, 'YXZ'))
  return { position:[x,y,z], quaternion:q.toArray(), fov:2 * Math.atan(10.125 / lens) / rad }
}

function slide(node, frames) {
  if (!node || frames.some(m => !m?.map)) throw new Error('场景 33 缺少街边灯箱贴图')
  const mat = node.material = node.material.clone()
  const second = {value:mat.map}, offset = {value:0}
  mat.customProgramCacheKey = () => '33:roller'
  mat.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, {secondPrint:second, distanceX:offset})
    shader.fragmentShader = 'uniform sampler2D secondPrint; uniform float distanceX;\n' +
      shader.fragmentShader.replace('#include <map_fragment>', `
        vec2 st = vMapUv + vec2(distanceX,0.);
        vec2 u = dFdx(st), v = dFdy(st);
        vec2 c = clamp(st, vec2(.0018), vec2(.9982));
        vec2 d = clamp(st - vec2(1.,0.), vec2(.0018), vec2(.9982));
        diffuseColor *= mix(textureGrad(map,c,u,v),textureGrad(secondPrint,d,u,v),step(1.,st.x));
      `)
  }
  return time => {
    const n = Math.floor(time / 9)
    mat.map = frames[n % frames.length].map
    second.value = frames[(n + 1) % frames.length].map
    const k = Math.max(0, (time - n * 9 - 8.27) / .73)
    offset.value = k * k * (3 - 2 * k)
  }
}

export function setup33(model) {
  const prints = new Map()
  let screens, shop, junction
  const lamps = []
  const lampColors = {red:0xff2b45, yellow:0xffc32a, green:0x64fa20}
  const ponies = []
  model.scene.traverse(node => {
    const mat = node.material
    if (!mat) return
    if (!prints.has(mat.name)) filter33(mat)
    prints.set(mat.name, mat)
    const lens = node.name.match(/^33_Crossing_signal_(red|yellow|green)(?:_|$)/)
    if (lens) {
      const lamp = node.material = mat.clone()
      lamp.vertexColors = false
      lamps.push([lens[1], lamp.color])
    }
    if (node.name.startsWith('33_Pony_')) ponies.push(node)
    if (node.name.startsWith('33_Carousel')) screens = node
    if (node.name.startsWith('33_Boutique_slide')) shop = node
    if (node.name.startsWith('33_Junction_slide') && mat.map) junction = node
  })
  // Original model vertices are in world space. Each toy turns about
  // its own vertical spindle while the cabinet remains stationary.
  const spindles = ponies.map(node => {
    const pivot = new Group()
    const index = Number(node.name.match(/Pony_(\d+)/)[1])
    pivot.position.set(24.801 - .471, .545, 39.536 - [.427,1.752,2.953,4.058,5.143][index])
    node.parent.add(pivot)
    pivot.attach(node)
    return pivot
  })
  function setSignal(t) {
    // The Blender timeline starts its 30 fps route on frame 2.
    const phase = ((Math.floor(t * 30 + 1e-6) - 2919) % 960 + 960) % 960
    const light = t === null || phase >= 481 ? 'green' : phase < 241 ? 'red' : 'yellow'
    for (const [key, color] of lamps) color.setHex(key === light ? lampColors[key] : 0x191d26)
  }
  setSignal(null)
  const frames = ['Bella', 'Eileen', 'Diana'].map(name => prints.get(name))
  if (!screens || frames.some(mat => !mat?.map)) throw new Error('场景 33 缺少竖屏贴图')
  const pink = ['嘉','乃','贝'].map(k => prints.get('海报粉'+k))
  const small = slide(shop, pink), large = slide(junction, [...pink.slice(1), pink[0]])
  let active = 0, time = null
  const start = performance.now()
  function refresh(_camera, dirty) {
    const next = Math.floor((time ?? (performance.now() - start) * .001) / 8) % frames.length
    if (active === next) return dirty
    screens.material = frames[next]
    active = next
    return true
  }
  refresh.seek = t => {
    time = t
    setSignal(t)
    for (const pivot of spindles) pivot.rotation.y = t === null ? 0 : -(t - 54.5) * Math.PI / 9
    // The missing fourth print is intentionally held on Bella. Resume
    // with Diana on the observed change at 37 seconds.
    small(t === null ? 25.5 : Math.max(0, t - 1 - Math.min(9, Math.max(0, t - 26))))
    large(t === null ? 82.65 : Math.max(0,t - 1.11))
  }
  return refresh
}

export function createRoute(set, animate, canvas) {
  let at = 0, playing = false, start = 0
  function seek(t) {
    if (!Number.isFinite(t)) return
    at = Math.min(endTime, Math.max(0, t))
    if (playing) start = performance.now() - at * 1000
    animate.seek(at)
    set(poseAt(at))
  }
  function toggle() {
    if (playing) { playing = false; return }
    if (at >= endTime) at = 0
    playing = true
    start = performance.now() - at * 1000
  }
  const stop = () => { playing = false }
  function keys(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || e.isComposing) return
    if (e.code === 'KeyP' && canvas.isConnected) toggle()
    else if (/^Key[WASDQER]|^Arrow/.test(e.code)) stop()
  }
  window.addEventListener('keydown', keys)
  canvas.addEventListener('pointerdown',stop)
  canvas.addEventListener('wheel',stop)
  return {
    seek, toggle, stop, endTime, get time(){return at}, get playing(){return playing},
    reset(){ stop(); at=0; animate.seek(null) },
    tick(){
      if (!playing) return
      const t = (performance.now() - start) * .001
      at = Math.min(endTime, t)
      animate.seek(at)
      set(poseAt(at))
      if (t >= endTime) stop()
    },
    dispose(){
      window.removeEventListener('keydown', keys)
      canvas.removeEventListener('pointerdown',stop)
      canvas.removeEventListener('wheel',stop)
    },
  }
}
