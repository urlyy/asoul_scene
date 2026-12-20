import { CubeCamera, LinearMipmapLinearFilter, WebGLCubeRenderTarget } from 'three'

// The skyline is static. Sample its radiance once, before main-camera culling,
// then use the reflected eye vector for each point on the polished stone.
export function setupTerrace(model, world, renderer, far) {
  let floor
  model.scene.traverse(node => {
    if (node.material?.name === 'Travertine') floor = node
    if (['Wake', 'Fountain spray'].includes(node.material?.name)) {
      node.material.depthWrite = false
      node.material.forceSinglePass = true
    }
    if (node.material?.name === 'Clear glass') {
      node.material.depthWrite = false
      node.material.forceSinglePass = true
      // Grazing sunlight catches the guard glass at the east end of the deck.
      node.material.customProgramCacheKey = () => 'terrace-rail'
      node.material.onBeforeCompile = shader => {
        const header = 'centroid varying vec3 railPoint;\n'
        shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>', `
          railPoint = (modelMatrix * vec4(transformed, 1.)).xyz;
          #include <project_vertex>`)
        shader.fragmentShader = header + shader.fragmentShader.replace('#include <opaque_fragment>', `
          vec3 toSun = normalize(railPoint - cameraPosition) - normalize(vec3(1.345,.047,-.393));
          float glow = exp(-11. * dot(toSun,toSun));
          diffuseColor.a += .18 * glow;
          outgoingLight *= vec3(1. + .4 * glow, 1., 1. - .26 * glow);
          #include <opaque_fragment>`)
      }
    }
  })
  if (!floor) return
  const target = new WebGLCubeRenderTarget(768, {
    minFilter: LinearMipmapLinearFilter, generateMipmaps: true,
  })
  const probe = new CubeCamera(.02, far, target)
  probe.position.set(0, .94, -2.5)
  floor.visible = false
  try {
    probe.update(renderer, world)
  } finally {
    floor.visible = true
  }
  const mat = floor.material
  mat.addEventListener('dispose', () => target.dispose())
  mat.customProgramCacheKey = () => 'terrace-paving'
  mat.onBeforeCompile = shader => {
    shader.uniforms.skyline = { value: target.texture }
    const header = 'centroid varying vec3 tilePoint;\n'
    shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>', `
      tilePoint = (modelMatrix * vec4(transformed, 1.)).xyz;
      #include <project_vertex>`)
    shader.fragmentShader = header + 'uniform samplerCube skyline;\n' +
      shader.fragmentShader.replace('#include <opaque_fragment>', `
        vec3 ray = normalize(tilePoint - cameraPosition);
        ray.y = abs(ray.y);
        vec3 city = textureCube(skyline, ray, 1.15).rgb;
        float polish = .018 + .21 * pow(1. - ray.y, 4.);
        vec3 delta = ray - normalize(vec3(1.345,.414,-.393));
        float sun = .84 * exp(-1250. * dot(delta,delta)) + .156 * exp(-149. * dot(delta,delta));
        outgoingLight = mix(outgoingLight,city*vec3(1.13,.83,.76),polish)
                      + vec3(1.,.76,.39) * sun;
        #include <opaque_fragment>`)
  }
}
