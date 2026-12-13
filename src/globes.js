import { CubeCamera, FrontSide, LinearMipmapLinearFilter, Vector3, WebGLCubeRenderTarget } from 'three'

// Both lamps have a solid luminous sphere inside a tinted hollow globe.
// Capture each lamp's surroundings once, without reflecting its own light.
export function setupGlobes(root, world, renderer, far) {
  const lamps = []
  root.traverse(node => {
    if (node.material?.userData.floorGlobe) lamps.push(node)
  })
  for (const lamp of lamps) lamp.visible = false
  try {
    for (const { geometry, material } of lamps) {
      if (material.userData.floorGlobe !== 'glass') continue
      // Only the bottom of the dome is truncated to sit flat on the floor.
      const { min, max } = geometry.boundingBox
      const center = new Vector3().addVectors(min, max).multiplyScalar(.5)
      center.y = max.y - (max.x - min.x) * .5
      const target = new WebGLCubeRenderTarget(128, {
        minFilter: LinearMipmapLinearFilter, generateMipmaps: true,
      })
      const camera = new CubeCamera(.01, far, target)
      camera.position.copy(center)
      camera.update(renderer, world)
      material.depthWrite = false
      material.side = FrontSide
      material.customProgramCacheKey = () => 'smoked-globe'
      material.onBeforeCompile = shader => {
        shader.uniforms.globeRoom = { value: target.texture }
        shader.uniforms.globeCenter = { value: center }
        const header = 'uniform vec3 globeCenter;\ncentroid varying vec3 globeOffset;\n'
        shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>', `
          #include <project_vertex>
          globeOffset = (modelMatrix * vec4(transformed,1.)).xyz - globeCenter;`)
        shader.fragmentShader = header + /* glsl */`
          uniform samplerCube globeRoom;
          // Curtain LEDs are smaller than the environment map's texels.
          // Filter their highlights to avoid flicker as the camera moves.
          float glint(vec3 ray, vec3 light, float footprint) {
            vec3 delta = ray - normalize(light - globeCenter);
            float width = .004 + footprint;
            return exp(-dot(delta,delta)/width) * (.004/width);
          }
        ` +
          shader.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
            vec3 n = normalize(globeOffset);
            vec3 toEye = normalize(cameraPosition - globeCenter - globeOffset);
            float f = clamp(dot(toEye,n),0.,1.);
            float shine = .039 + .30 * pow(1.-f,5.);
            vec3 ray = reflect(-toEye,n);
            vec3 room = textureCube(globeRoom, ray, 1.1).rgb;
            vec3 dx = dFdx(ray), dy = dFdy(ray);
            float area = (dot(dx,dx) + dot(dy,dy)) / 12.;
            float spark = glint(ray,vec3(.43,2.58,.22),area)
                        + glint(ray,vec3(.86,2.58,.22),area)
                        + glint(ray,vec3(-.5,2.704,.385),area);
            // Squared distance from the view ray to the centre, in radii.
            // The core itself is rendered by its own depth-tested mesh.
            float haze = exp(-15.*max(0.,1.-f*f-.123));
            float opacity = 1. - .816 * (1. - shine);
            outgoingLight = (room * shine * .71 + vec3(.25,.215,.17) * spark
                            + vec3(.62,.448,.10) * haze) / opacity;
            diffuseColor.a = opacity;
            #include <opaque_fragment>`)
      }
    }
  } finally {
    for (const lamp of lamps) lamp.visible = true
  }
}
