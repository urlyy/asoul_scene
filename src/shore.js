import { Box3, Frustum, Matrix4, Vector3 } from 'three'

// Scene 5's sea stores the original shallow-water paint mask in U and the signed
// horizontal distance from the beach, in metres, in V. Positive is seaward.
const shared = /* glsl */ `
  uniform float shoreTime;
  varying vec4 vShore;
`

const swell = /* glsl */ `
  float along = -position.z;
  float band = smoothstep(-21., -9., along) * (1. - smoothstep(32., 53., along))
             * (1. - smoothstep(1.2, 3.4, abs(uv.y)));
  float phase = shoreTime * 1.17 + along * .51 + uv.y * 2.15;
  float travel = band * (.16 * sin(phase + .46 * sin(along * .92 - shoreTime * .49))
               + .054 * sin(shoreTime * 1.86 - along * .81 + uv.y * 3.4)
               + .018 * sin(shoreTime * 2.7 + along * 2.37));
  // Match the quadratic slopes either side of the waterline. A few mm
  // of lift move the intersection with the sand by several cm.
  transformed.y += travel * abs(travel) * (travel > 0. ? .21 : .11);
  vShore = vec4(uv.x, uv.y + travel, along, band);
`

const textureNoise = /* glsl */ `
  float ripple(vec2 p) {
    vec2 cell = floor(p);
    vec2 f = smoothstep(vec2(0.), vec2(1.), fract(p));
    vec4 n = dot(cell, vec2(1., 131.)) + vec4(0., 1., 131., 132.);
    vec4 wave = fract(sin(n) * 849.31);
    vec2 rows = mix(wave.xz, wave.yw, f.x);
    return mix(rows.x, rows.y, f.y) - .5;
  }
`

const shallows = /* glsl */ `
  float d = vShore.y;
  float y = vShore.z;
  float band = vShore.w;
  float detail = band * (1. - smoothstep(.08, .38, fwidth(y)));
  vec3 sand = vec3(.965, .51, .35);
  float coverage = clamp(vShore.x, 0., 1.);
  vec3 glint = vec3(0.);
  if (band > 0.) {
    float t = shoreTime;
    float wash = sin(9.2 * d + 1.7 * t + .89 * y + .9 * sin(2.1 * y - t));
    float ripples = ripple(vec2(d * 1.8 + .47 * t, y * 4.9 + .56 * wash))
                  + ripple(vec2(d * 3.7 + .72 * t, y * 9.1 - .33 * t + d)) * .64;
    float width = .5 + .025 * max(y, 0.);
    float edge = .28 + .95 * d / width + detail * (.046 * wash + .26 * ripples);
    float depth = smoothstep(-.21, 1.12, edge) * smoothstep(.005, .16, d);
    coverage = mix(coverage, depth, band);
    glint = detail * (vec3(.009,.026,.022) * ripples
          + vec3(.008,.014,.012) * smoothstep(.62, 1., wash));
  }
  outgoingLight = mix(sand, outgoingLight, coverage) + glint;
`

export function setupShore(model) {
  const time = { value: 0 }
  const sections = new Map()
  const point = new Vector3()
  model.scene.traverse(mesh => {
    const { geometry, material } = mesh
    if (!geometry || material.map || material.userData.surface) return
    const { position, uv, color } = geometry.attributes
    if (!uv || !color) return
    // The vertex shader lifts the shoreline beyond its static block bounds.
    mesh.frustumCulled = false
    material.customProgramCacheKey = () => 'shore'
    material.onBeforeCompile = shader => {
      shader.uniforms.shoreTime = time
      shader.vertexShader = shared + shader.vertexShader.replace(
        '#include <begin_vertex>', '#include <begin_vertex>\n' + swell)
      shader.fragmentShader = shared + textureNoise + shader.fragmentShader.replace(
        '#include <opaque_fragment>', shallows + '\n#include <opaque_fragment>')
    }
    // Cull short sections separately so looking inland can stop redraws.
    for (let i = 0; i < position.count; i++) {
      if (Math.abs(uv.getY(i)) > 3.4) continue
      point.fromBufferAttribute(position, i)
      if (point.z < -53 || point.z > 21) continue
      const key = Math.floor(point.z / 5)
      if (!sections.has(key)) sections.set(key, new Box3())
      sections.get(key).expandByPoint(point)
    }
  })
  const boxes = Array.from(sections.values(), box => box.expandByScalar(.35))
  const frustum = new Frustum(), clip = new Matrix4()
  let visible = false, last = performance.now()
  return (camera, dirty) => {
    if (document.hidden) return false
    const now = performance.now()
    if (dirty) {
      camera.updateMatrixWorld()
      clip.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
      frustum.setFromProjectionMatrix(clip, camera.coordinateSystem, camera.reversedDepth)
      visible = boxes.some(box => frustum.intersectsBox(box))
    } else if (!visible || now - last < 48) return false
    time.value += Math.min(.15, (now - last) / 1000)
    last = now
    return true
  }
}
