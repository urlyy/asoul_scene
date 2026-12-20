import { DoubleSide, UnsignedByteType } from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { sceneSamples } from './lighting.js'

const lacquer = {
  name: 'Stage lacquer',
  uniforms: Reflector.ReflectorShader.uniforms,
  vertexShader: /* glsl */ `
    uniform mat4 textureMatrix;
    varying vec4 mirrorCoord;
    varying vec3 toEye;
    #include <common>
    #include <logdepthbuf_pars_vertex>
    void main() {
      toEye = cameraPosition - (modelMatrix * vec4(position, 1.)).xyz;
      mirrorCoord = textureMatrix * vec4(position, 1.);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      #include <logdepthbuf_vertex>
    }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform vec3 color;
    varying vec4 mirrorCoord;
    varying vec3 toEye;
    #include <logdepthbuf_pars_fragment>
    void main() {
      #include <logdepthbuf_fragment>
      // The reflection camera stops updating below the stage. Never show
      // its last frame through the opaque underside.
      vec3 rgb = color * .08;
      if (toEye.y > 0.) {
        float grazing = 1. - clamp(normalize(toEye).y, 0., 1.);
        float reflectance = .04 + .56 * pow(grazing, 4.);
        vec3 reflected = texture2DProj(tDiffuse, mirrorCoord).rgb;
        rgb = color + reflectance * reflected;
      }
      gl_FragColor = vec4(rgb, 1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
}

export function setupGunshot(model, renderer) {
  const plane = model.scene.getObjectByName('StageFloor')
  const hdr = renderer.extensions.has('EXT_color_buffer_float')
  // Reuse the exported floor. Reflector expects local +Z as its normal,
  // whereas the GLB stores the stage flat in the world XZ plane.
  const floor = new Reflector(plane.geometry.rotateX(Math.PI / 2), {
    shader: lacquer, color: plane.material.emissive,
    multisample: hdr ? sceneSamples(renderer.getContext()) : 0,
  })
  floor.name = plane.name
  floor.rotation.x = -Math.PI / 2
  floor.material.side = DoubleSide
  plane.parent.add(floor)
  plane.removeFromParent()
  plane.material.dispose()
  const target = floor.getRenderTarget()
  if (!hdr) target.texture.type = UnsignedByteType
  target.resolveDepthBuffer = false
  return {
    resize(width, height) {
      const scale = Math.min(1, 1920 / Math.max(width, height))
      target.setSize(Math.max(1, Math.round(width * scale)), Math.max(1, Math.round(height * scale)))
    },
    dispose() {
      floor.dispose()
      floor.geometry.dispose()
    },
  }
}
