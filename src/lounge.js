import { MathUtils, Vector3 } from 'three'
import { sea } from './lounge_sea.js'

// The room is batched by emission strength. Keep the warm pendant bulbs
// in each batch unchanged, and recover the cool light from the LED diffusers.
function tuneLights(material, patch) {
  material.customProgramCacheKey = () => 'lounge:' + material.userData.glow
  material.onBeforeCompile = shader => {
    shader.vertexShader = shader.vertexShader.replace('#include <color_vertex>',
      '#include <color_vertex>\n' + patch)
  }
}

export function setupLounge(model) {
  let ripple
  model.scene.traverse(({ geometry, material }) => {
    if (material?.userData.lounge === 'sea') ripple = sea(material)
    if (!material?.userData.surface) return
    const { glow } = material.userData
    if (material.map) {
      // The top and underside of the frosted floor strip share a uniform
      // diffuser. Its original thin atlas islands have clipped highlights.
      if (glow === 2 && geometry.boundingBox?.min.z > 7.27 && geometry.boundingBox.max.z < 7.35) {
        material.map = null
        material.color.setRGB(1.02, 1.055, 1.42)
      }
      return
    }
    if (!geometry.hasAttribute('color')) return
    if (glow === 1) {
      tuneLights(material, /* glsl */`
        // The diving cabinet's silicone strips were clipped to diffuse
        // white in the bake. Recover their HDR behind the blue glass.
        if (position.x > -5.27 && position.x < -4.36 &&
            position.z > .73 && position.z < 1.09 &&
            position.y > .13 && position.y < 3.11 &&
            all(greaterThan(vColor.rgb, vec3(.999))))
          vColor.rgb = vec3(2.42, 2.96, 6.23);
      `)
    } else if (glow === 1.5) {
      // The short centre joint has a softer diffuser than the two curves.
      tuneLights(material, 'if (abs(position.z - .0745) < .004) vColor.rgb *= 1.45;')
    } else if (glow === 2) {
      // Match the fine bevel to the light behind it without touching the bulb.
      tuneLights(material, 'if (abs(position.z - 7.31) < .04) vColor.rgb = vec3(.5, .53, .74);')
    } else if (glow === 3) {
      tuneLights(material, 'if (abs(position.z - .0745) < .004) vColor.rgb = vec3(.91, .95, 1.8);')
    }
  })
  if (!ripple) return
  const look = new Vector3()
  let last = 0, strength = 0
  return (camera, dirty) => {
    if (dirty) {
      camera.getWorldDirection(look)
      // Fade motion at the edge of the window, including when zooming out.
      // Never jump to a different phase at a single yaw threshold.
      const half = Math.atan(camera.aspect * Math.tan(MathUtils.degToRad(camera.fov / 2)))
      const facing = MathUtils.smoothstep(Math.asin(look.x) + half, .45, .79)
      strength = Math.max(facing, MathUtils.smoothstep(camera.position.x, 4, 7))
      if (!strength) ripple(0, 0)
    }
    if (!strength || document.hidden) return dirty
    const now = performance.now()
    if (!dirty && now - last < 48) return false
    last = now
    ripple(now / 1000, strength)
    return true
  }
}
