import {
  ClampToEdgeWrapping, DataTexture, DoubleSide, LinearFilter, LinearMipmapLinearFilter,
  RepeatWrapping, RGFormat, UnsignedByteType,
} from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { sceneSamples } from './lighting.js'

// The reflection pass renders only the original sky dome and the above-water
// portion of each object. Small slopes perturb its projection on the lake.
const lakeShader = {
  name: 'Cheer Up lake',
  uniforms: Reflector.ReflectorShader.uniforms,
  vertexShader: /* glsl */ `
    varying vec3 point;
    #include <common>
    #include <logdepthbuf_pars_vertex>
    void main() {
      point = (modelMatrix * vec4(position, 1.)).xyz;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      #include <logdepthbuf_vertex>
    }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse, stones, noiseField;
    uniform float time;
    uniform vec2 lens, viewportSize;
    varying vec3 point;
    #include <logdepthbuf_pars_fragment>
    vec2 swell(vec2 coord) {
      return texture2D(noiseField, coord / 256.).rg - .5;
    }
    void main() {
      #include <logdepthbuf_fragment>
      vec3 eye = cameraPosition - point;
      vec3 view = normalize(eye);
      vec2 p = point.xz;
      vec2 drift = vec2(.68, .52) * time;
      vec2 longWave = swell(p * vec2(3.7, 6.2) - drift);
      vec2 flow = p + .032 * longWave;
      vec2 ripple = swell(flow * vec2(11., 18.) + drift * 1.6);
      vec2 fine = swell(flow * vec2(23., 42.) - drift.yx * 2.8);
      vec2 slope = .47 * longWave + .89 * ripple + .48 * fine;
      vec3 bed = texture2D(stones, (p + .021 * slope) / 3.6).rgb;
      vec3 water = vec3(.083, .166, .282) + .3 * bed;
      if (eye.y > 0.) {
        // On a horizontal plane the mirror camera reverses only X. Using
        // the exact raster location avoids interpolation drift on kilometre
        // scale triangles at the waterline, including with an off-axis lens.
        vec2 uv = gl_FragCoord.xy / viewportSize;
        uv.x = 1. - uv.x;
        float grazing = smoothstep(.035, .205, view.y);
        vec2 distant = swell(p * vec2(.51, 1.42) - drift * .66)
                     + .67 * swell(p * .13 + drift);
        vec2 bend = vec2(-1., 1.) * lens * vec2(.009, .004) *
          mix(.32 * distant, slope, grazing);
        vec2 edge = min(uv, 1. - uv);
        // The undistorted reflection stores height above the lake in
        // alpha. Fade the slope out at actual stem and post intersections.
        float contact = texture2D(tDiffuse, uv).a;
        uv += bend * smoothstep(vec2(0.), vec2(.012), edge) * contact;
        vec3 sky = texture2D(tDiffuse, uv).rgb;
        // Integrate the narrow reflected blades over the distant ripples.
        // Keep the in-focus geometry and the nearby reflections sharp.
        if (grazing < 1.) {
          vec2 spread = vec2(1.85, .44) / viewportSize;
          vec3 lobe = .5 * (texture2D(tDiffuse, uv + spread).rgb
                          + texture2D(tDiffuse, uv - spread).rgb);
          sky = mix(sky, lobe, .51 * (1. - grazing) * contact);
        }
        // Violet shingle shows through blue sky more than white cloud glare.
        float through = .52 * smoothstep(.075, .62, view.y);
        float glare = smoothstep(.12, .95, sky.r);
        water = mix(sky, bed, through * (1. - .77 * glare));
        float mist = smoothstep(.0, .02, view.y) * (1. - smoothstep(.055, .21, view.y));
        water += vec3(.113, .082, .028) * mist * smoothstep(.1, .62, sky.r) * (1. - .72 * glare);
        float scatter = smoothstep(.0, .04, view.y) * (.49 + .51 * smoothstep(.06, .36, view.y));
        water += vec3(.098, .082, .094) * scatter * (1. - .81 * glare);
        float flash = smoothstep(.38, .76, fine.x + .53 * ripple.y + .4 * longWave.y);
        water += vec3(.15, .18, .21) * flash * smoothstep(.06, .31, view.y) * (1. - glare);
      }
      gl_FragColor = vec4(water, 1.);
      #include <colorspace_fragment>
    }`,
}

function waveField() {
  const bits = new Uint8Array(256 * 256 * 2)
  let seed = 29
  for (let i = 0; i < bits.length; i++) {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0
    bits[i] = seed >>> 24
  }
  const texture = new DataTexture(bits, 256, 256, RGFormat)
  texture.wrapS = texture.wrapT = RepeatWrapping
  texture.magFilter = LinearFilter
  texture.minFilter = LinearMipmapLinearFilter
  texture.generateMipmaps = true
  texture.needsUpdate = true
  return texture
}

export function setupMirror(model, renderer) {
  const sky = model.scene.getObjectByName('Sky')
  sky.material.map.wrapT = ClampToEdgeWrapping
  sky.material.map.wrapS = RepeatWrapping
  sky.material.depthWrite = false
  sky.renderOrder = -2
  // Both timber and leaves use the same exported vertex-colour material.
  const timber = model.scene.getObjectByName('Post').material
  timber.onBeforeCompile = shader => {
    const varying = 'centroid varying float toLakeEye, heightAboveLake;\n'
    shader.vertexShader = varying + shader.vertexShader.replace('#include <project_vertex>',
      `#include <project_vertex>
      toLakeEye = length(mvPosition.xyz);
      heightAboveLake = (modelMatrix * vec4(transformed, 1.)).y;`)
    shader.fragmentShader = varying + shader.fragmentShader.replace('#include <opaque_fragment>', `
      float fog = .13 * (1. - exp(-.014 * toLakeEye)) + .065 * smoothstep(45., 220., toLakeEye);
      outgoingLight = mix(outgoingLight, vec3(.67, .855, .96), fog);
      #include <opaque_fragment>
      if (cameraPosition.y < 0.) gl_FragColor.a = smoothstep(.002, .057, heightAboveLake);`)
  }

  const plane = model.scene.getObjectByName('Lake')
  const bed = plane.material.map
  const noise = waveField()
  const hdr = renderer.extensions.has('EXT_color_buffer_float')
  const lake = new Reflector(plane.geometry.rotateX(Math.PI / 2), {
    shader: lakeShader, multisample: hdr ? sceneSamples(renderer.getContext()) : 0,
  })
  lake.name = plane.name
  lake.rotation.x = -Math.PI / 2
  lake.material.side = DoubleSide
  const target = lake.getRenderTarget()
  if (!hdr) target.texture.type = UnsignedByteType
  target.resolveDepthBuffer = false
  plane.parent.add(lake)
  plane.removeFromParent()
  plane.material.dispose()

  const clock = { value: 0 }
  const lens = [0, 0]
  const viewport = [1, 1]
  Object.assign(lake.material.uniforms, {
    viewportSize: { value: viewport },
    time: clock, lens: { value: lens }, stones: { value: bed }, noiseField: { value: noise },
  })
  // Without a change of view the mirrored scene stays still. Only the
  // waves need redrawing, so retain the last reflection until the next move.
  const reflect = lake.onBeforeRender
  let refresh = true, last = performance.now()
  lake.onBeforeRender = (...args) => {
    if (refresh) reflect.apply(lake, args)
    refresh = false
  }
  return {
    resize(width, height) {
      const scale = Math.min(1, 2048 / Math.max(width, height))
      viewport[0] = width
      viewport[1] = height
      target.setSize(Math.max(1, Math.round(width * scale)), Math.max(1, Math.round(height * scale)))
    },
    animate(camera, dirty) {
      const now = performance.now()
      if (document.hidden || (!dirty && now - last < 32)) return false
      if (dirty) {
        refresh = true
        lens[0] = camera.projectionMatrix.elements[0] * .5
        lens[1] = camera.projectionMatrix.elements[5] * .5
        sky.position.set(camera.position.x, 0, camera.position.z)
        lake.position.copy(sky.position)
      }
      clock.value += Math.min(.1, (now - last) / 1000)
      last = now
      return true
    },
    dispose() {
      lake.dispose()
      lake.geometry.dispose()
      bed.dispose()
      noise.dispose()
    },
  }
}
