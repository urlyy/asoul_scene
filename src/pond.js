import {
  BackSide, DoubleSide, Mesh, PlaneGeometry, RepeatWrapping, ShaderMaterial,
  SphereGeometry, SRGBColorSpace, TextureLoader, UnsignedByteType,
} from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { createCuller } from './culling.js'

// Sky_Passage in 11.blend is a world texture. Its longitude zero points down
// Three's -Z axis, with the vertical range covering -4° to +44° elevation.
async function loadSky(model) {
  const { bufferView, mimeType } = model.parser.json.images[model.scene.userData.sky]
  const bytes = await model.parser.getDependency('bufferView', bufferView)
  const url = URL.createObjectURL(new Blob([bytes], { type: mimeType }))
  const clouds = await new TextureLoader().loadAsync(url).finally(() => URL.revokeObjectURL(url))
  clouds.colorSpace = SRGBColorSpace
  clouds.wrapS = RepeatWrapping
  const sky = new Mesh(new SphereGeometry(1, 48, 32), new ShaderMaterial({
    side: BackSide, depthWrite: false, depthTest: false,
    uniforms: { clouds: { value: clouds } },
    vertexShader: /* glsl */`
      varying vec3 ray;
      void main() {
        ray = position;
        vec4 clip = projectionMatrix * vec4(mat3(viewMatrix) * ray, 1.);
        gl_Position = clip.xyww;
      }`,
    fragmentShader: /* glsl */`
      varying vec3 ray;
      uniform sampler2D clouds;
      void main() {
        vec3 d = normalize(ray);
        vec2 uv = vec2(.5 + atan(d.x, -d.z) / 6.28318531,
                       (degrees(asin(clamp(d.y, -1., 1.))) + 4.) / 48.);
        // Avoid the coarsest mip being sampled along the longitude seam.
        vec2 dx = dFdx(uv), dy = dFdy(uv);
        dx.x -= round(dx.x);
        dy.x -= round(dy.x);
        gl_FragColor = textureGrad(clouds, uv, dx, dy);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }))
  sky.frustumCulled = false
  sky.renderOrder = -100
  return sky
}

// The exporter merges the original 2800 m water quad with other atlas users.
// Keep all the shoreline, petals and buildings in their original geometry.
function removeWater(scene) {
  let removed = 0
  scene.traverse(node => {
    const g = node.geometry
    if (!g?.index || !g.attributes.uv || g.boundingBox?.max.x < 1400) return
    const pos = g.attributes.position
    const corner = i => pos.getY(i) === 0 && Math.abs(pos.getX(i)) === 1400 && Math.abs(pos.getZ(i)) === 1400
    const indices = g.index.array, keep = []
    for (let i = 0; i < indices.length; i += 3) {
      const a = indices[i], b = indices[i + 1], c = indices[i + 2]
      if (corner(a) && corner(b) && corner(c)) removed++
      else keep.push(a, b, c)
    }
    if (keep.length !== indices.length) g.setIndex(keep)
  })
  if (removed !== 2) throw new Error('场景 11 水面几何已改变，请检查导出结果')
}

const waterShader = {
  name: 'Pond',
  uniforms: Reflector.ReflectorShader.uniforms,
  vertexShader: /* glsl */`
    uniform mat4 textureMatrix;
    varying vec4 reflected;
    varying vec3 surface;
    #include <common>
    #include <logdepthbuf_pars_vertex>
    void main() {
      surface = (modelMatrix * vec4(position, 1.)).xyz;
      reflected = textureMatrix * vec4(position, 1.);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      #include <logdepthbuf_vertex>
    }`,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse;
    varying vec4 reflected;
    varying vec3 surface;
    #include <logdepthbuf_pars_fragment>
    float hash(vec2 p) {
      vec3 q = fract(p.xyx * vec3(.1031,.11369,.13787));
      q += dot(q, q.yzx + 19.19);
      return fract((q.x + q.y) * q.z);
    }
    float noise(vec2 p) {
      vec2 cell = floor(p), f = fract(p);
      vec2 k = f * f * (3. - 2. * f);
      return mix(mix(hash(cell), hash(cell + vec2(1,0)), k.x),
                 mix(hash(cell + vec2(0,1)), hash(cell + vec2(1,1)), k.x), k.y) - .5;
    }
    void main() {
      #include <logdepthbuf_fragment>
      vec2 p = vec2(surface.x, -surface.z);
      vec3 eye = normalize(cameraPosition - surface);
      // Fixed world-space ripples keep the water stable between screenshots.
      float fine = 1. - smoothstep(.07, .4, length(fwidth(p)));
      float wave = noise(p * vec2(.65,1.72)) + .65 * noise(p * vec2(2.9,5.7))
                   + fine * .23 * noise(p * vec2(10.,15.3));
      float crossWave = noise(p * vec2(2.,3.8) + 17.);
      float t = clamp(abs(eye.y) + wave * .038, 0., 1.);
      vec3 base = mix(vec3(.39,1.,1.), vec3(.05,1.27,1.46), smoothstep(0.,.15,t));
      base = mix(base, vec3(.008,.56,.75), smoothstep(.15,.32,t));
      vec2 shadowPoint = p + vec2(wave,crossWave) * .76;
      float radius = min(length((shadowPoint - vec2(-.31,.34)) / vec2(4.59,3.79)),
                         length((shadowPoint - vec2(.76,-2.1)) / vec2(2.6,3.17)));
      float shade = 1. - smoothstep(.18, 1.32, radius);
      base = mix(base, vec3(.012,.005,.13), shade * .91);
      vec2 uv = reflected.xy / reflected.w;
      float fade = smoothstep(0., .032, min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y)));
      uv += vec2(crossWave * .014, wave * .078) * smoothstep(.0,.065,t) * fade;
      vec3 reflection = texture2D(tDiffuse, uv).rgb;
      float blossom = smoothstep(.05,.36,reflection.r - reflection.g);
      reflection *= mix(vec3(.53,1.04,1.29), vec3(1.06,1.,1.02), blossom);
      float strength = .49 * smoothstep(0.,.088,t) * (1. - .89 * smoothstep(.18,.37,t));
      if (cameraPosition.y <= 0.) strength = 0.;
      vec3 rgb = mix(base, reflection, strength * (1. - shade*.54));
      rgb = mix(vec3(.37,.65,.73), rgb, smoothstep(0.,.006,abs(eye.y)));
      gl_FragColor = vec4(min(vec3(1.),rgb), 1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
}

export async function setupPond(model, world, renderer, cache) {
  world.add(await loadSky(model))
  removeWater(model.scene)
  // Tiny petal triangles can extrapolate their vertex colors outside the
  // valid range at MSAA sample edges. They are paint, never an HDR emitter.
  model.scene.traverse(node => {
    if (!node.isInstancedMesh || !node.geometry.attributes.color) return
    node.material.onBeforeCompile = shader => {
      shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>',
        'outgoingLight = clamp(outgoingLight, vec3(0.), vec3(1.));\n#include <opaque_fragment>')
    }
  })
  const water = new Reflector(new PlaneGeometry(2800, 2800), {
    shader: waterShader, textureWidth: 768, textureHeight: 432, multisample: 0,
  })
  if (!renderer.extensions.has('EXT_color_buffer_float')) {
    water.getRenderTarget().texture.type = UnsignedByteType
  }
  water.material.side = DoubleSide
  water.rotation.x = -Math.PI / 2
  // The nested reflection has its own oblique projection. Cull each pass
  // before Three builds its draw list and uploads the compacted instances.
  // Draw the reflector last so switching to its instance list never changes
  // a pending main-camera draw. Fall back if a later export adds glass.
  let opaque = true
  model.scene.traverseVisible(node => {
    if (node.renderOrder || node.material?.transparent || node.material?.transmission) opaque = false
  })
  if (opaque) {
    water.renderOrder = 1
    const cull = createCuller(model.scene, { split: true, cache })
    world.onBeforeRender = (renderer, scene, camera, target) => {
      const { width, height } = target ?? renderer.domElement
      cull(camera, width, height)
    }
  }
  // The quad spans the horizon, so its bounding sphere is nearly always
  // visible. Avoid a second full scene pass when all four rays point up.
  const reflect = water.onBeforeRender
  water.onBeforeRender = function (renderer, scene, camera) {
    const basis = camera.matrixWorld.elements, p = camera.projectionMatrix.elements
    const lowest = -basis[9] - Math.abs(basis[5] / p[5]) - Math.abs(basis[1] / p[0])
    if (basis[13] > 0 && lowest < 0) reflect.call(this, renderer, scene, camera)
  }
  world.add(water)
}
