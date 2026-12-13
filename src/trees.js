// The blossom atlas has transparent black padding. Filtered texels include
// that black, so recover the petal colour before Blender's 52% multiply mix.
// The mip-filtered atlas needs slightly less gain than the native 1.09.
function blossomSprigs(shader) {
  shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `
    vec4 sprig = texture2D(map, vMapUv);
    vec3 petal = min(vec3(1.), sprig.rgb / max(sprig.a, .01));
    diffuseColor.rgb *= 1.04 * mix(vec3(1.), petal, .52);
    diffuseColor.a *= sprig.a;
  `)
}

// The instanced crown uses a Noise Texture at a scale of 58 across
// its bounding box (about 9 x 8 x 7 in model units). Filter out the
// finer octave as its features shrink below a pixel.
function crown(shader) {
  const local = 'centroid varying vec3 vCrown;\n'
  shader.vertexShader = local + shader.vertexShader.replace('#include <begin_vertex>', `
    #include <begin_vertex>
    vCrown = position * vec3(6.5, 7.3, 8.3);
  `)
  shader.fragmentShader = local + `
    float grain(vec3 p) {
      vec3 h = fract(p * vec3(.1031, .1137, .1371));
      h += dot(h, h.yzx + 19.19);
      return fract((h.x + h.y) * h.z) - .5;
    }
    float cloud(vec3 p) {
      vec3 i = floor(p), t = fract(p);
      t = t * t * (3. - 2. * t);
      vec3 x = vec3(1., 0., 0.), y = x.zxy, z = x.yzx;
      float a = mix(mix(grain(i), grain(i+x), t.x), mix(grain(i+y), grain(i+x+y), t.x), t.y);
      float b = mix(mix(grain(i+z), grain(i+x+z), t.x), mix(grain(i+y+z), grain(i+x+y+z), t.x), t.y);
      return mix(a, b, t.z);
    }
  ` + shader.fragmentShader.replace('#include <color_fragment>', `
    #include <color_fragment>
    float width = length(fwidth(vCrown));
    float coarse = 1. - smoothstep(.55, 1.5, width);
    float fine = 1. - smoothstep(.28, .75, width);
    diffuseColor.rgb *= 1. + .19 * coarse * cloud(vCrown) + .09 * fine * cloud(vCrown * 2.);
  `)
}

// The grass swatch includes the colour of the fibres. Its grazing-angle
// ramp and camera distance mix are separate nodes in the Blender material.
function pitch(shader) {
  const varying = 'centroid varying vec3 grassPoint;\n'
  shader.vertexShader = varying + shader.vertexShader.replace('#include <project_vertex>', `
    #include <project_vertex>
    grassPoint = (modelMatrix * vec4(transformed,1.)).xyz;`)
  shader.fragmentShader = varying + shader.fragmentShader.replace('#include <map_fragment>', `
    vec3 ray = cameraPosition - grassPoint;
    float c = abs(normalize(ray).y);
    vec3 tint = mix(vec3(.1413,.3515,.1845),vec3(.1301,.3467,.1301),clamp(c/.13,0.,1.));
    tint = mix(tint,vec3(.1195,.3185,.0999),clamp((c-.13)/.15,0.,1.));
    tint = mix(tint,vec3(.1119,.2961,.0612),clamp((c-.28)/.22,0.,1.));
    tint = mix(tint,vec3(.1022,.2831,.0595),clamp((c-.50)/.44,0.,1.));
    float detail = mix(.92,.235,clamp((length(ray)-5.3)/14.8,0.,1.));
    vec3 fibre = texture2D(map,vMapUv).rgb / vec3(.113,.305,.081);
    diffuseColor.rgb *= tint * mix(vec3(.952,.932,1.036),fibre,detail);
  `)
}

export function setupTrees(model) {
  model.scene.traverse(({ material, isInstancedMesh }) => {
    if (material?.map && !material.vertexColors && !material.userData.surface) {
      material.customProgramCacheKey = () => 'stadium-grass'
      material.onBeforeCompile = pitch
    }
    if (!material?.vertexColors) return
    if (material.map && material.alphaTest > 0) {
      // Keep depth writes for overlapping cards within the same instance.
      // Blend the antialiased edges, discarding only the empty padding.
      material.transparent = true
      material.forceSinglePass = true
      material.alphaTest = .08
      material.customProgramCacheKey = () => 'stadium-sprigs'
      material.onBeforeCompile = blossomSprigs
    } else if (isInstancedMesh && material.userData.shade) {
      // The source canopy is lit by vertex paint. Extra per-face normals
      // add hard, speckled shadows over the broad lighting of each cluster.
      material.customProgramCacheKey = () => 'stadium-crown'
      material.onBeforeCompile = crown
    }
  })
}
