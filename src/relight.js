import {
  Box3, DepthTexture, DoubleSide, Matrix4, Mesh, MeshBasicMaterial, OrthographicCamera,
  Scene, Vector3, WebGLRenderTarget,
} from 'three'

// Build a local depth field along the key light once. The receivers have
// millimetre relief that would be lost in a shadow map spanning the full set.
function shadowField(renderer, parts, key) {
  const bounds = new Box3()
  const casters = new Scene()
  const material = new MeshBasicMaterial({ side: DoubleSide, colorWrite: false })
  for (const part of parts) {
    bounds.expandByObject(part)
    const mesh = new Mesh(part.geometry, material)
    mesh.matrixAutoUpdate = false
    mesh.matrix.copy(part.matrixWorld)
    casters.add(mesh)
  }
  const center = bounds.getCenter(new Vector3())
  const size = bounds.getSize(new Vector3()).length() * 1.05
  const half = size / 2
  const camera = new OrthographicCamera(-half, half, half, -half, .01, 2 * size)
  const dir = new Vector3().fromArray(key.type === 'SUN' ? key.axis : key.position)
  if (key.type !== 'SUN') dir.sub(center).normalize()
  camera.position.copy(center).addScaledVector(dir, size)
  camera.lookAt(center)
  const target = new WebGLRenderTarget(1024, 1024, { depthTexture: new DepthTexture(1024, 1024) })
  const previous = renderer.getRenderTarget()
  try {
    renderer.setRenderTarget(target)
    renderer.render(casters, camera)
  } finally {
    renderer.setRenderTarget(previous)
    material.dispose()
  }
  return {
    keyDepth: { value: target.depthTexture },
    keyMatrix: { value: new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse) },
  }
}

export function relight(model, renderer) {
  const rig = model.userData.relight
  const parts = []
  model.updateMatrixWorld()
  model.traverse(obj => {
    if (obj.material?.userData.relight) parts.push(obj)
  })
  if (!parts.length) return
  const shared = {
    ...shadowField(renderer, parts, rig.lights[0]),
    fillLight: { value: rig.ambient },
    emitters: { value: rig.lights.map(light => ({
      ...light, kind: { POINT: 0, AREA: 1, SUN: 2 }[light.type],
    })) },
  }
  for (const mat of new Set(parts.map(p => p.material))) {
    const { roughness, metalness, f0 } = mat.userData.relight
    mat.customProgramCacheKey = () => 'paint:' + rig.lights.length
    mat.onBeforeCompile = shader => {
      shader.defines = { ...shader.defines, EMITTERS: rig.lights.length }
      Object.assign(shader.uniforms, shared, { finish: { value: [roughness, metalness, f0] } })
      const header = 'centroid varying vec3 paintPoint, paintNormal;\n'
      shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>', `
        #include <project_vertex>
        paintPoint = cameraPosition + mvPosition.xyz * mat3(viewMatrix);
        paintNormal = (normalMatrix * normal) * mat3(viewMatrix);`)
      shader.fragmentShader = header + lighting + shader.fragmentShader.replace(
        '#include <opaque_fragment>',
        'outgoingLight = solvePaint(outgoingLight);\n#include <opaque_fragment>')
    }
  }
}

// Integrate the local Blender lamps over the rough surface. Widen the GGX
// lobe by each emitter's angular radius to keep the highlights finite.
const lighting = /* glsl */`
  struct Emitter { vec3 position, axis, flux; float radius; int kind; };
  uniform Emitter emitters[EMITTERS];
  uniform vec3 fillLight, finish;
  uniform mat4 keyMatrix;
  uniform sampler2D keyDepth;
  float visibleKey(vec3 p) {
    vec3 uvz = (keyMatrix * vec4(p, 1.)).xyz * .5 + .5;
    vec2 grad = dFdx(uvz.xy), vert = dFdy(uvz.xy);
    vec2 deriv = vec2(dFdx(uvz.z), dFdy(uvz.z));
    float det = grad.x * vert.y - grad.y * vert.x;
    vec2 slope = abs(det) < 1e-12 ? vec2(0.) :
      clamp(vec2(deriv.x*vert.y-deriv.y*grad.y, deriv.y*grad.x-deriv.x*vert.x)/det, -.65, .65);
    float shadow = 0.;
    vec2 stepDir = vec2(1., 0.);
    for (int i=0; i<12; i++) {
      vec2 d = stepDir * sqrt((float(i)+.5)/12.) * .003;
      float z = texture2D(keyDepth, uvz.xy + d).r;
      shadow += smoothstep(.00034,.0011,uvz.z + dot(slope,d) - z);
      stepDir = mat2(-.73737,.67549,-.67549,-.73737) * stepDir;
    }
    return 1. - shadow / 12.;
  }
  vec3 solvePaint(vec3 pigment) {
    vec3 V = normalize(cameraPosition - paintPoint);
    vec3 N = normalize(paintNormal);
    if (dot(N,V) < 0.) N = -N;
    float nv = max(.001,dot(N,V));
    float rough = finish.x, metal = finish.y;
    vec3 specular = mix(vec3(finish.z), pigment, metal);
    vec3 diffusePaint = pigment * (1.-metal);
    vec3 result = fillLight * (diffusePaint + specular) * (.88 + .24*N.y);
    float key = visibleKey(paintPoint);
    for (int i=0; i<EMITTERS; i++) {
      Emitter source = emitters[i];
      vec3 delta = source.position - paintPoint;
      float d2 = source.kind == 2 ? 1. : max(.0001, dot(delta, delta));
      vec3 L = source.kind == 2 ? source.axis : delta * inversesqrt(d2);
      float nl = dot(N,L);
      if (nl <= 0.) continue;
      float angular = source.radius * source.radius / d2;
      float power = source.kind == 1 ? max(dot(source.axis,L),0.) : 1.;
      if (i == 0) power *= key;
      vec3 H = normalize(L+V);
      float nh = max(0.,dot(N,H));
      float a2 = min(1.,pow(rough,4.) + .25*angular);
      float denom = nh*nh*(a2-1.)+1.;
      float D = a2 / (denom*denom);
      float G = .5 / (nl*sqrt(nv*nv*(1.-a2)+a2) + nv*sqrt(nl*nl*(1.-a2)+a2));
      vec3 F = mix(specular,vec3(1.),pow(1.-clamp(dot(V,H),0.,1.),5.));
      result += source.flux * (power * nl / (3.141593*d2*(1.+angular))) *
                (diffusePaint*(1.-F) + D*G*F);
    }
    return result;
  }
`
