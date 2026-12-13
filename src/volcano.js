import { AdditiveBlending, DoubleSide, ClampToEdgeWrapping } from 'three'

// 14.blend uses both transparent emission and scattering volumes. The
// source shells stay in world space. Their chord length follows the eye.
const turbulence = `
float vapourHash(vec3 p) {
  p = fract(p * .1031);
  p += dot(p, p.yzx + 33.33);
  return fract((p.x + p.y) * p.z);
}
float vapour(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * (3. - 2. * f);
  vec2 e = vec2(0.,1.);
  return mix(
    mix(mix(vapourHash(i), vapourHash(i + e.yxx), f.x),
        mix(vapourHash(i + e.xyx), vapourHash(i + e.yyx), f.x), f.y),
    mix(mix(vapourHash(i + e.xxy), vapourHash(i + e.yxy), f.x),
        mix(vapourHash(i + e.xyy), vapourHash(i + e.yyy), f.x), f.y), f.z);
}
`

function volume(shader, smoke) {
  const vary = 'centroid varying vec3 vShell, vPosition; centroid varying vec2 vFalloff;\n'
  shader.vertexShader = vary + shader.vertexShader.replace('#include <project_vertex>', `
    vShell = normal;
    vPosition = position;
    vFalloff = uv;
    #include <project_vertex>`)
  const tone = smoke ? `
    // Each face integrates the adjacent half of the ray through the
    // original ellipsoid. All noise stays anchored in world coordinates.
    vec3 radii = vFalloff.x * vec3(.92, 1.34, 1.05);
    vec3 ray = normalize(vPosition - cameraPosition);
    float invScale = length(ray / radii);
    float chord = abs(dot(normalize(N * radii), normalize(ray / radii)));
    float travel = min(chord / invScale, distance(cameraPosition, vPosition));
    float opticalDepth = 0.;
    for (int i = 0; i < 4; i++) {
      float stepDist = (float(i) + .5) * .25 * travel;
      float s = stepDist * invScale;
      float radial = 1. - sqrt(max(0., 1. - s * (2. * chord - s)));
      vec3 p = (vPosition + ray * (gl_FrontFacing ? stepDist : -stepDist)) * vec3(7.8, 4.68, 7.8);
      float noise = .58 * vapour(p) + .27 * vapour(2.07 * p) + .15 * vapour(4.17 * p);
      opticalDepth += radial * clamp((noise - .385) * 5., 0., 1.);
    }
    diffuseColor.a = 1. - exp(-.25 * opticalDepth * vFalloff.y * travel);
  ` : `
    // Layer Weight (Facing), followed by the artist's power curve.
    diffuseColor.a = vFalloff.x * pow(facing, vFalloff.y);
  `
  shader.fragmentShader = vary + (smoke ? turbulence : '') + shader.fragmentShader.replace(
    '#include <opaque_fragment>', `
    vec3 N = normalize(vShell);
    float facing = abs(dot(N, normalize(cameraPosition - vPosition)));
    ${tone}
    #include <opaque_fragment>`)
}

// Retain the high-frequency layer on the authored rock UVs. The remaining
// colour is Cycles radiance, which also covers the unpainted sides and backs.
function stone(shader, finish) {
  const vary = 'centroid varying vec3 vStone;\n'
  shader.vertexShader = vary + shader.vertexShader.replace('#include <project_vertex>', `
    vStone = position;
    #include <project_vertex>`)
  shader.uniforms.mineralWeight = { value: [finish.weight,finish.strength] }
  shader.fragmentShader = vary + 'uniform vec2 mineralWeight;\n' + shader.fragmentShader
    .replace('#include <map_fragment>', '')
    .replace('#include <opaque_fragment>', `
      vec4 rock = texture2D(map, vMapUv);
      vec3 face = normalize(cross(dFdx(vStone), dFdy(vStone)));
      float alignment = abs(dot(face,vec3(0.,.06,1.)));
      float weight = rock.a * smoothstep(.12,.52,alignment) * mineralWeight.x;
      outgoingLight = mix(outgoingLight, rock.rgb * mineralWeight.y, weight);
      #include <opaque_fragment>`)
}

export function volcanoSurface(object) {
  const mat = object.material, finish = mat.userData.volcano
  mat.customProgramCacheKey = () => 'volcano:' + finish.type
  if (finish.type === 'stone') {
    mat.map.wrapS = mat.map.wrapT = ClampToEdgeWrapping
    mat.onBeforeCompile = shader => stone(shader, finish)
    return
  }
  if (!object.geometry.hasAttribute('normal')) object.geometry.computeVertexNormals()
  mat.transparent = true
  mat.side = DoubleSide
  mat.forceSinglePass = true
  mat.depthWrite = false
  if (finish.type === 'halo') mat.blending = AdditiveBlending
  mat.onBeforeCompile = shader => volume(shader, finish.type === 'smoke')
}
