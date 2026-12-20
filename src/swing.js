import {
  DepthTexture, WebGLRenderTarget, ShaderMaterial,
  Box3, DataTexture, Frustum, LinearFilter, LinearMipmapLinearFilter,
  Matrix4, RedFormat, RepeatWrapping,
} from 'three'
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js'

// All distances use the same XY plane as the Blender mesh. UV.y carries the
// distance from the local waterline, including its scalloped interruptions.
const coast = /* glsl */ `
  uniform float surfClock;
  varying vec3 bay;
`

const swell = /* glsl */ `
  float d = (1. - uv.y) * 18.;
  float x = position.x;
  float pulse = .116 * sin(surfClock * 1.24 + x * .93 + d * 2.1)
      + .043 * sin(surfClock * 2.2 - x * 2.7 + d * 1.7)
      + .019 * cos(x * 6.71 + surfClock);
  transformed.z -= pulse * (1. - smoothstep(0., 1.4, d));
  bay = vec3(x, -transformed.z, d);
`

const surface = /* glsl */ `
  uniform sampler2D surfNoise;
  float randomWave(vec2 p) {
    return texture2D(surfNoise, p / 128.).r - .5;
  }

  // Project the reflected ray onto the outcrop and soften the silhouettes
  // as short waves perturb the normal. Unlike a fixed blotch this follows
  // the headland when the viewer changes position.
  float reflection(vec3 ray, vec3 center, vec3 radii) {
    vec3 dir = normalize(ray / radii);
    vec3 toRock = (center - vec3(bay.xy, .013)) / radii;
    float distanceToRay = length(toRock - dir * max(0., dot(dir, toRock)));
    return 1. - smoothstep(.75, 1.26, distanceToRay);
  }
`

const daylight = /* glsl */ `
  float t = surfClock;
  float d = max(0., bay.z);
  vec2 p = bay.xy;
  vec3 eye = vec3(cameraPosition.x, -cameraPosition.z, cameraPosition.y);
  vec3 ray = normalize(vec3(p - eye.xy, max(abs(eye.z - .013), .001)));
  float nearSea = 1. - smoothstep(0., 14., d);
  vec2 drift = vec2(.28, .52) * t;
  float undulation = randomWave(p * vec2(.85, 2.2) + drift * .54);
  vec2 flow = p + vec2(.19, .09) * undulation;
  float ripple = randomWave(flow * vec2(2.2, 5.4) + drift)
                + .72 * randomWave(flow * vec2(5.7, 10.2) + drift.yx * 1.19)
                + .38 * randomWave(flow * vec2(13., 25.) - drift);
  float wave = .79 * ripple + .5 * undulation;
  // Hazy horizon and a brighter strip of reflected skylight below it.
  vec3 water = mix(vec3(213., 231., 251.), vec3(219., 241., 253.), smoothstep(.018, .047, ray.z));
  water = mix(water, vec3(197., 216., 227.), smoothstep(.05, .119, ray.z));
  water += vec3(47., 37., 31.) * wave * nearSea;

  vec3 mirrored = normalize(ray + vec3(.052 * ripple, -.052 * ripple, .085 * wave));
  float rocks = max(reflection(mirrored, vec3(17., 4.3, 1.4), vec3(2.7, 3.3, 1.83)),
                    reflection(mirrored, vec3(14.7, 6.5, .44), vec3(1.38, 1.14, .73)));
  water = mix(water, vec3(142., 165., 164.) + (wave + .14) * vec3(72., 55., 46.), rocks * .93);
  float gleam = 1. - smoothstep(.024, .086, abs(ray.x - .748 + .065 * undulation));
  float sparkle = smoothstep(.21, .65, ripple + randomWave(flow * 13. + drift) * .53);
  water += vec3(1., .9, .66) * gleam * (11. + 145. * sparkle) * nearSea;

  float foam = randomWave(vec2(p.x * 6.5 - t * .32, d * 4. + t * .5))
             + .55 * randomWave(flow * vec2(21., 32.) + drift * 1.32)
             + .31 * randomWave(flow * 76. - .57 * drift);
  float wetNoise = randomWave(vec2(p.x * 2.1 + t * .27, d * 2.5 + .52 * t));
  float lace = d - .44 + .37 * foam + .12 * sin(p.x * 8. + 2. * t) + .22 * wetNoise;
  float froth = (1. - smoothstep(.013, .42, abs(lace))) * smoothstep(-.18, .3, foam + .18 + wetNoise);
  float wash = smoothstep(.11, 1.13, d + .136 * foam);
  vec3 wet = mix(vec3(220., 198., 196.), vec3(222., 215., 221.), smoothstep(.0, .45, d));
  wet += 12. * (wave + .8 * wetNoise) * wash;
  water = mix(water, vec3(212., 209., 197.), .53 * (1. - smoothstep(4.5, 5.32, distance(p, vec2(16.6, 4.6)))));
  water = mix(mix(wet, water, wash), vec3(255., 254., 254.), froth);
  outgoingLight = pow(clamp(water / 255., 0., 1.), vec3(2.2));
`

// Short cotton fibres scatter more skylight when seen along the cloth.
// Only the sun-facing rim catches this, leaving the underside in shadow.
function cotton(mesh) {
  const mat = mesh.material
  mesh.geometry.computeVertexNormals()
  mat.customProgramCacheKey = () => 'swing-cotton'
  mat.onBeforeCompile = shader => {
    shader.vertexShader = 'varying float fibreLight;\nvarying float foldLight;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', /* glsl */ `
        #include <begin_vertex>
        vec3 eye = cameraPosition - (modelMatrix * vec4(transformed, 1.)).xyz;
        vec3 toEye = normalize(eye);
        vec3 surface = normalize(mat3(modelMatrix) * normal);
        float grazing = 1. - smoothstep(.08, .85, abs(dot(surface, toEye)));
        float daylight = smoothstep(.26, .81, dot(toEye, vec3(-.51, .78, .36)));
        float sky = smoothstep(.67, .86, position.y);
        fibreLight = (.21 + .79 * grazing) * daylight * sky;
        // Each face spans one repeat. On the rolled rim the four repeats
        // follow the bottom, right, top and left seams in that order.
        float across = clamp(min(uv.x, 3. - uv.x), 0., 1.);
        float edge = smoothstep(.72, .89, across);
        float sideLight = smoothstep(.06, .58, -toEye.x) * smoothstep(.18, .70, toEye.z);
        // The sunward lip hides most of the trough from oblique views.
        // Retain a short recessed line at the pinch near the upper corner.
        float line = position.y - 1.022 + .68 * (1. - across);
        float pinch = 1. - smoothstep(.0, .026, abs(line));
        float foot = smoothstep(.685, .803, position.y);
        foldLight = edge * sideLight * foot * (1. - .88 * pinch);
      `)
    shader.fragmentShader = 'varying float fibreLight;\nvarying float foldLight;\n' + shader.fragmentShader.replace(
      '#include <opaque_fragment>', /* glsl */ `
        outgoingLight = mix(outgoingLight, vec3(.94, .987, .93), .53 * fibreLight);
        outgoingLight += .83 * foldLight * max(vec3(.902, .954, .89) - outgoingLight, vec3(0.));
        #include <opaque_fragment>
      `)
  }
}

export function setupSwing(model) {
  const clock = { value: 0 }
  const noise = new Uint8Array(128 * 128)
  let seed = 28
  for (let i = 0; i < noise.length; i++) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    noise[i] = seed >>> 24
  }
  const field = new DataTexture(noise, 128, 128, RedFormat)
  field.wrapS = field.wrapT = RepeatWrapping
  field.magFilter = LinearFilter
  field.minFilter = LinearMipmapLinearFilter
  field.generateMipmaps = true
  field.needsUpdate = true
  const boxes = []
  model.scene.traverse(mesh => {
    const mat = mesh.material
    if (mat?.name === 'percale') cotton(mesh)
    if (mat?.name !== 'swing-tide') return
    boxes.push(new Box3().setFromObject(mesh).expandByScalar(.14))
    mat.customProgramCacheKey = () => 'swing-coast'
    mat.addEventListener('dispose', () => field.dispose())
    mat.onBeforeCompile = shader => {
      shader.uniforms.surfClock = clock
      shader.uniforms.surfNoise = { value: field }
      shader.vertexShader = coast + shader.vertexShader.replace(
        '#include <begin_vertex>', '#include <begin_vertex>\n' + swell)
      shader.fragmentShader = coast + surface + shader.fragmentShader.replace(
        '#include <opaque_fragment>', daylight + '\n#include <opaque_fragment>')
    }
  })
  if (!boxes.length) return
  const frustum = new Frustum(), clip = new Matrix4()
  let last = performance.now(), visible = true
  return (camera, dirty) => {
    if (document.hidden) return false
    const now = performance.now()
    if (dirty) {
      camera.updateMatrixWorld()
      clip.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
      frustum.setFromProjectionMatrix(clip, camera.coordinateSystem, camera.reversedDepth)
      visible = boxes.some(box => frustum.intersectsBox(box))
    } else if (!visible || now - last < 48) return false
    clock.value += Math.min(.12, (now - last) / 1000)
    last = now
    return true
  }
}

// Keep the wood and cloth in focus. Filter the distant shore by its live
// distance, so walking towards the headland reveals the underlying geometry.
export function createCoastLens(renderer, world) {
  const target = new WebGLRenderTarget(1, 1, {
    depthTexture: new DepthTexture(1, 1),
    samples: Math.min(2, renderer.capabilities.maxSamples),
    minFilter: LinearMipmapLinearFilter, generateMipmaps: true,
  })
  const lens = new ShaderMaterial({
    depthTest: false, depthWrite: false,
    uniforms: {
      frame: { value: target.texture }, depthMap: { value: target.depthTexture },
      logRange: { value: 1 }, extent: { value: 1 },
    },
    vertexShader: /* glsl */ `
      varying vec2 coords;
      void main() {
        coords = uv;
        gl_Position = vec4(position.xy, 0., 1.);
      }
    `,
    fragmentShader: /* glsl */ `
      varying vec2 coords;
      uniform sampler2D frame;
      uniform sampler2D depthMap;
      uniform float logRange, extent;
      void main() {
        // The non-HDR viewer writes logarithmic depth, including on mobile.
        float z = exp2(texture2D(depthMap, coords).r * logRange) - 1.;
        float radius = smoothstep(7., 21., z);
        float lod = log2(1. + extent * .00014);
        vec3 c = textureLod(frame, coords, lod).rgb;
        if (radius > .01) {
          vec2 px = 1. / vec2(textureSize(frame, 0));
          float span = radius * extent * .0047;
          // Suppress blurred foreground silhouettes at the frame and ropes.
          vec2 dx = vec2(px.x * span, 0.);
          vec2 dy = vec2(0., px.y * span);
          float guard = min(min(texture2D(depthMap, coords+dx).r, texture2D(depthMap, coords-dx).r),
                            min(texture2D(depthMap, coords+dy).r, texture2D(depthMap, coords-dy).r));
          span *= smoothstep(6., 12., exp2(guard * logRange) - 1.);
          float level = log2(1. + span * .7);
          vec2 offset = px * span * .56;
          vec3 soft = textureLod(frame, coords, level).rgb * 2.;
          soft += textureLod(frame, coords + offset, level).rgb;
          soft += textureLod(frame, coords - offset, level).rgb;
          offset.x *= -1.;
          soft += textureLod(frame, coords + offset, level).rgb;
          soft += textureLod(frame, coords - offset, level).rgb;
          c = mix(c, soft / 6., smoothstep(0., 2., span));
        }
        gl_FragColor = vec4(c, 1.);
        #include <colorspace_fragment>
      }
    `,
  })
  const quad = new FullScreenQuad(lens)
  return {
    render(camera) {
      const { width, height } = renderer.domElement
      target.setSize(width, height)
      lens.uniforms.logRange.value = Math.log2(camera.far + 1)
      lens.uniforms.extent.value = Math.max(width, height)
      renderer.setRenderTarget(target)
      renderer.render(world, camera)
      renderer.setRenderTarget(null)
      quad.render(renderer)
    },
    dispose() {
      target.dispose()
      lens.dispose()
      quad.dispose()
    },
  }
}
