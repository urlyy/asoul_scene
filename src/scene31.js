import { Box3, Vector3 } from 'three'
import { visibleAnimation } from './visibleAnimation.js'

// The worn clay has a broad reflection of the sun near the horizon. Keep
// this in linear light, with the same lobe and painted mask as the .blend.
function setupClay(material) {
  material.customProgramCacheKey = () => '31-clay'
  material.onBeforeCompile = shader => {
    const direction = 'varying vec3 vClayRay;\n'
    shader.vertexShader = direction + shader.vertexShader.replace(
      '#include <worldpos_vertex>', `
        #include <worldpos_vertex>
        vClayRay = (modelMatrix * vec4(transformed, 1.)).xyz - cameraPosition;
      `
    )
    shader.fragmentShader = direction + shader.fragmentShader.replace(
      '#include <color_fragment>', `
        #include <color_fragment>
        float sunDot = dot(normalize(vClayRay), vec3(.828, -.14, -.54));
        float lobe = clamp((sunDot - .83) * 6., 0., 1.);
        float clay = clamp((diffuseColor.r - diffuseColor.g + .04) * 7., 0., 1.);
        diffuseColor.rgb += vec3(.224, .187, .136) * (lobe * lobe * clay);
      `
    )
  }
}

// The sails share a single axle in the frame of the tower. Rotate that
// mesh alone, leaving the masonry and the fixed end of the shaft in place.
export function setupMill(model) {
  // Keep subpixel leaves and grain edges from switching whole pixels on and off.
  model.scene.traverse(({ material }) => {
    if (material?.name === 'Meadow and clay') return setupClay(material)
    if (!(material?.alphaTest > 0) || material.alphaToCoverage) return
    material.alphaToCoverage = true
    // The grass has finer strokes than the grain and the broader tree leaves.
    const footprint = material.name === '31 Grass' ? '2.68' : material.name === '31 Wheat' ? '2.8' : '2.0'
    material.customProgramCacheKey = () => '31-coverage-' + footprint
    material.onBeforeCompile = (shader, renderer) => {
      // UV derivatives remain stable as a narrow stem crosses the pixel grid.
      const msaa = renderer.getContext().getContextAttributes()?.antialias
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <map_fragment>', `
          vec2 major = dFdx(vMapUv) * ${footprint};
          vec2 minor = dFdy(vMapUv) * ${footprint};
          diffuseColor *= textureGrad(map, vMapUv, major, minor);
        `)
        .replace('#include <alphatest_fragment>', msaa ? `
          // Keep the original mask threshold at the midpoint of a fixed ramp.
          diffuseColor.a = clamp((diffuseColor.a - alphaTest) / .90 + .5, 0., 1.);
          if (diffuseColor.a < .001) discard;
        ` : 'if (diffuseColor.a < alphaTest) discard;')
    }
  })
  const wheel = model.scene.getObjectByName('Sails_Paint')
  const center = new Vector3(1.21, 19.705, -60.6)
  wheel.geometry.translate(-center.x, -center.y, -center.z)
  wheel.position.copy(center)
  wheel.frustumCulled = false // The swept bounds below handle rotation.
  // A tip can rotate back into a stationary view even if every blade
  // points outside it now. Keep the full swept radius about the local Z axis.
  const vertices = wheel.geometry.attributes.position
  const orbit = new Box3().setFromBufferAttribute(vertices)
  let radius = 0
  for (let i = 0; i < vertices.count; i++) {
    radius = Math.max(radius, Math.hypot(vertices.getX(i), vertices.getY(i)))
  }
  orbit.min.x = orbit.min.y = -radius
  orbit.max.x = orbit.max.y = radius
  return visibleAnimation(wheel, 30, elapsed => {
    wheel.rotation.z = elapsed * (11 * Math.PI / 180000)
  }, orbit)
}
