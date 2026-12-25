// Ripple the shallow shelf in metres. The sand/water intersection and the
// horizon stay fixed, including during a change of the camera's field of view.
export function sea(material) {
  const tide = { value: 0 }
  const motion = { value: 0 }
  material.customProgramCacheKey = () => '12-water'
  material.onBeforeCompile = shader => {
    shader.uniforms.tide = tide
    shader.uniforms.motion = motion
    shader.vertexShader = 'varying vec2 shelf;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>',
      '#include <begin_vertex>\n shelf = position.xz;'
    )
    shader.fragmentShader = `
      uniform float tide;
      uniform float motion;
      varying vec2 shelf;
    ` + shader.fragmentShader.replace('#include <map_fragment>', `
      // Use the stretched water UV to taper displacement on the outer rings.
      float u = vMapUv.x;
      float gain = smoothstep(.038, .15, u) * (1. - smoothstep(.55, .90, u));
      float crease = sin(2.26 * shelf.y + .55 * tide + .83 * sin(shelf.x * 1.2));
      float swell = sin(shelf.x * 3.2 + tide * 1.27 + crease);
      float rill = sin(shelf.x * 8.7 - shelf.y * 1.2 + tide * 1.5 + .7 * swell);
      vec2 drift = vec2(.0019 * swell + .00069 * rill, .00082 * crease) * gain;
      vec3 water = texture2D(map, vMapUv + drift * motion).rgb;
      float glitter = smoothstep(.5, .95, .52 * rill + .48 * swell);
      float fade = 1. - smoothstep(.02, .29, fwidth(shelf.x));
      water = mix(water, vec3(.94, .98, 1.), .045 * glitter * gain * fade * motion);
      diffuseColor.rgb *= water;
    `)
  }
  return (seconds, amount) => {
    tide.value = seconds
    motion.value = amount
  }
}
