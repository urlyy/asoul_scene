import {
  FloatType, NearestFilter, NoBlending, PerspectiveCamera, ShaderMaterial,
  Vector3, WebGLRenderer, WebGLRenderTarget,
} from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

const width = 480, height = 270, aspect = width / height

function positionMaterial(material) {
  const cutout = material.alphaTest && material.map
  return new ShaderMaterial({
    side: material.side, blending: NoBlending,
    defines: cutout ? { CUTOUT: 1 } : {},
    uniforms: cutout ? { mask: { value: material.map }, cutoff: { value: material.alphaTest } } : {},
    vertexShader: `
      #include <common>
      #include <logdepthbuf_pars_vertex>
      varying vec3 vWorld;
      #ifdef CUTOUT
        varying vec2 vTex;
      #endif
      void main() {
        vec4 p = vec4(position, 1.);
        #ifdef USE_INSTANCING
          p = instanceMatrix * p;
        #endif
        #ifdef CUTOUT
          vTex = uv;
        #endif
        vWorld = (modelMatrix * p).xyz;
        gl_Position = projectionMatrix * modelViewMatrix * p;
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader: `
      #include <common>
      #include <logdepthbuf_pars_fragment>
      varying vec3 vWorld;
      #ifdef CUTOUT
        uniform sampler2D mask;
        uniform float cutoff;
        varying vec2 vTex;
      #endif
      void main() {
        #ifdef CUTOUT
          if (texture2D(mask, vTex).a < cutoff) discard;
        #endif
        #include <logdepthbuf_fragment>
        gl_FragColor = vec4(vWorld, 1.);
      }`,
  })
}

// Water is a separate reflection receiver, sometimes packed into the same
// atlas mesh as the shore. Keep all opaque objects behind translucent panes.
function omitWater(g, code) {
  const size = code === '13' ? 320 : 1400
  const level = code === '13' ? -.04 : 0
  if (!g.index || !g.attributes.uv || g.boundingBox?.max.x < size) return
  const p = g.attributes.position
  const corner = i => Math.abs(p.getY(i) - level) < .0001 &&
    Math.abs(p.getX(i)) === size && Math.abs(p.getZ(i)) === size
  const idx = g.index.array, keep = []
  for (let i = 0; i < idx.length; i += 3) {
    if (corner(idx[i]) && corner(idx[i+1]) && corner(idx[i+2])) continue
    keep.push(idx[i], idx[i+1], idx[i+2])
  }
  if (keep.length !== idx.length) g.setIndex(keep)
}

// Flip WebGL's bottom-left origin and reject samples that fail reprojection.
function unpack(pixels, camera) {
  const xyz = new Float32Array(width * height * 3).fill(NaN)
  const p = new Vector3()
  let valid = 0
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const j = ((height - y - 1) * width + x) * 4
    if (!pixels[j+3]) continue
    p.fromArray(pixels, j).project(camera)
    if (Math.abs(p.z) > 1 || !(Math.abs((p.x+1)*width/2-x-.5) < 2 &&
                              Math.abs((1-p.y)*height/2-y-.5) < 2)) continue
    xyz.set(pixels.subarray(j, j+3), (y * width + x) * 3)
    valid++
  }
  if (valid < 10) throw new Error('有效世界坐标不足')
  return xyz
}

// The capture runner closes this page after one scene.
export async function positions(scene, poses, buffer) {
  const renderer = new WebGLRenderer({ alpha: true, logarithmicDepthBuffer: true })
  if (!renderer.extensions.has('EXT_color_buffer_float')) throw new Error('缺少浮点渲染支持')
  const target = new WebGLRenderTarget(width, height, {
    type: FloatType, minFilter: NearestFilter, magFilter: NearestFilter,
  })
  renderer.setRenderTarget(target)
  const model = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buffer, '')
  const materials = new Map()
  model.scene.traverse(obj => {
    if (!obj.isMesh) return
    const m = obj.material, g = obj.geometry
    const waves = scene.code === '5' && !m.map && !m.userData.surface && g.attributes.uv && g.attributes.color
    if (m.transparent || m.opacity < .99 || m.userData.transmittance || waves) {
      obj.visible = false
      return
    }
    if (scene.code === '11' || scene.code === '13') omitWater(g, scene.code)
    if (!materials.has(m)) materials.set(m, positionMaterial(m))
    obj.material = materials.get(m)
  })
  const pixels = new Float32Array(width * height * 4)
  for (const [index, pose] of poses.entries()) {
    const camera = new PerspectiveCamera(pose.fov, aspect, scene.near ?? .015, scene.far ?? 1000)
    const [dx, dy] = pose.shift ?? [0, 0]
    camera.position.fromArray(pose.position)
    camera.quaternion.fromArray(pose.quaternion).normalize()
    camera.setViewOffset(aspect, 1, dx * aspect, -dy * aspect, aspect, 1)
    renderer.render(model.scene, camera)
    renderer.readRenderTargetPixels(target, 0, 0, width, height, pixels)
    const res = await fetch('/__xyz/' + index, { method: 'POST', body: unpack(pixels, camera) })
    if (!res.ok) throw new Error('世界坐标写入失败')
  }
}
