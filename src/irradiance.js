import { Data3DTexture, LinearFilter, Vector3 } from 'three'

const profiles = import.meta.glob('./indirect/*.json', { import: 'default' })
export const loadIrradiance = code => profiles['./indirect/' + code + '.json']?.()

// Only a coarse RGB correction field is shipped. It contains no camera,
// visible-surface lookup, reference frames or per-pixel colour replacements.
export async function applyIrradiance(root, code) {
  const profile = await loadIrradiance(code)
  if (!profile) return
  const { center, scale, size, rgb } = profile
  const data = atob(rgb)
  const rgba = new Uint8Array(size[0] * size[1] * size[2] * 4)
  for (let i = 0, j = 0; i < data.length; i += 3, j += 4) {
    rgba[j] = data.charCodeAt(i)
    rgba[j+1] = data.charCodeAt(i+1)
    rgba[j+2] = data.charCodeAt(i+2)
    rgba[j+3] = 255
  }
  const field = new Data3DTexture(rgba, ...size)
  field.minFilter = field.magFilter = LinearFilter
  field.needsUpdate = true
  const shared = {
    lightField: { value: field },
    lightCenter: { value: new Vector3(...center) },
    lightScale: { value: new Vector3(...scale) },
  }
  const seen = new Set()
  root.traverse(({ material }) => {
    // Transparent overlays and light cores already contribute via the
    // underlying surfaces and glare, respectively. Avoid double lighting.
    if (!material || seen.has(material) || material.transparent || material.isShaderMaterial ||
        material.userData.glow > 1 || material.userData.relight) return
    seen.add(material)
    const previous = material.onBeforeCompile
    const key = material.customProgramCacheKey() + ':light-volume'
    material.customProgramCacheKey = () => key
    material.onBeforeCompile = (shader, renderer) => {
      previous.call(material, shader, renderer)
      Object.assign(shader.uniforms, shared)
      const header = 'centroid varying vec3 fieldPoint;\n'
      // mvPosition already includes the instance and any authored deformation.
      shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>', `
        #include <project_vertex>
        fieldPoint = cameraPosition + mvPosition.xyz * mat3(viewMatrix);`)
      shader.fragmentShader = header + /* glsl */`
        uniform highp sampler3D lightField;
        uniform vec3 lightCenter, lightScale;
      ` + shader.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
        vec3 offsetField = fieldPoint - lightCenter;
        vec3 coordField = offsetField / (lightScale + abs(offsetField));
        vec3 dimsField = vec3(textureSize(lightField, 0));
        vec3 uvwField = .5 + .5 * coordField * (1. - 1. / dimsField);
        vec3 gainField = texture(lightField, uvwField).rgb * (255./128.) - 1.;
        float peakField = max(outgoingLight.r, max(outgoingLight.g, outgoingLight.b));
        outgoingLight *= exp2(gainField * (1. - smoothstep(.72, 1., peakField)));
        #include <opaque_fragment>`)
    }
  })
}
