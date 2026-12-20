import {
  DepthTexture, FloatType, LinearFilter, HalfFloatType, ShaderChunk,
  MultiplyBlending, WebGLRenderTarget, Vector2,
} from 'three'
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js'
import { volcanoSurface } from './volcano.js'
import { atlasEdges, joinAtlas } from './atlas.js'
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js'
import settings from './light-settings.json' with { type: 'json' }

// At an MSAA silhouette the pixel centre may lie far outside a thin bevel.
// Interpolate paint and texture coordinates at a covered location to avoid
// extrapolated black/white flecks and reads from neighbouring UV islands.
function coveredSamples(source, stage, attributes) {
  for (const attr of attributes) {
    const chunk = attr + '_pars_' + stage
    source = source.replace('#include <' + chunk + '>',
      ShaderChunk[chunk].replaceAll('varying ', 'centroid varying '))
  }
  return source
}

export function stabilizeEdges(model) {
  // A grazing edge can also interpolate a depth in front of its occluder
  // on the logarithmic depth path.
  const attributes = ['color', 'uv', 'logdepthbuf']
  const seen = new Set()
  model.scene.traverse(({ geometry, material }) => {
    const atlas = material?.userData.surface && material.userData.glow === 1 &&
      material.map && !material.vertexColors && geometry.hasAttribute('uv')
    if (atlas && !geometry.hasAttribute('atlasEdge')) {
      const links = atlasEdges(geometry)
      if (links) geometry.setAttribute('atlasEdge', links)
    }
    if (!material || seen.has(material)) return
    seen.add(material)
    const compile = material.onBeforeCompile
    const stitch = atlas && geometry.hasAttribute('atlasEdge')
    const key = material.customProgramCacheKey() + ':centroid' + (stitch ? ':atlas' : '')
    material.customProgramCacheKey = () => key
    material.onBeforeCompile = (shader, renderer) => {
      compile.call(material, shader, renderer)
      if (stitch) joinAtlas(shader)
      shader.vertexShader = coveredSamples(shader.vertexShader, 'vertex', attributes)
      shader.fragmentShader = coveredSamples(shader.fragmentShader, 'fragment', attributes)
    }
  })
}

// Restore the broad fills missing from the three-bounce light atlas. These
// receivers have already been transformed into the room's world coordinates.
function roomFill(material, code, cabinetShader = '') {
  material.customProgramCacheKey = () => 'secondary-light:' + code
  material.onBeforeCompile = shader => {
    const header = 'centroid varying vec3 roomPoint;\n'
    shader.vertexShader = header + shader.vertexShader.replace('#include <begin_vertex>', `
      #include <begin_vertex>
      roomPoint = position;`)
    const light = code === '6' ? /* glsl */`
      // The desk, table, and reading light sit beside the outer walls.
      float side = smoothstep(1.55, 2.70, abs(p.x+.53));
      float wall = smoothstep(.0,.40,p.y) * (1.-smoothstep(2.0,2.75,p.y));
      float floorMix = 1.-smoothstep(.01,.06,abs(p.y));
      vec3 tint = mix(vec3(1.23,1.20,1.21),vec3(1.11,1.17,1.19),floorMix);
      float desk = side*wall;
      tint += vec3(.22,.16,.15)*desk;
      // Keep the dark timber legs out of clipped black without whitening
      // the window or the night sky behind it.
      float wood = smoothstep(1.,1.75,p.x) * (1.-smoothstep(.84,1.1,p.y))
                 * smoothstep(1.,2.,p.z)*(1.-floorMix);
      vec3 bed = (p-vec3(-1.55,.49,1.07))/vec3(1.4,.42,1.1);
      tint += vec3(.16,.29,.36)*exp(-dot(bed,bed));
      outgoingLight = outgoingLight*tint + vec3(.027,.011,.006)*wood;
      // The plaster behind the seat has two very large triangles beneath
      // the sill. Soften the diagonal interpolation while keeping the
      // contact shadows at the seat, jambs and the edge of the ledge.
      if (abs(p.z) < .0005 && p.y > .04 && p.y < .766) {
        float reveal = smoothstep(.0,.29,min(2.07+p.x,.85-p.x));
        float fill = smoothstep(.25,.52,p.y) * reveal;
        float gap = max(.0,.7655-p.y);
        vec3 plaster = mix(vec3(.30,.20,.17),vec3(.71,.56,.53),1.-exp(-gap*10.));
        outgoingLight = mix(outgoingLight,plaster,.78*fill);
      }
      if (abs(p.z-.163)<.0005 && abs(p.y-.782)<.017 && abs(p.x+.61)<1.501)
        outgoingLight = mix(outgoingLight,vec3(.96,.89,.85),.86);
      // Narrow threads on the linen border receive light from the rug.
      if (abs(p.y-.012)<.0014 && p.x>-.301 && p.x<-.113 && p.z>.026 && p.z<2.07)
        outgoingLight = mix(outgoingLight,vec3(.79,.68,.62),.58);
      // Keep the short contact gradients under the glass between texels
      // of the floor atlas, especially at the foot of the smaller globe.
      if (abs(p.y-.0115)<.0001 || abs(p.y)<.0001) {
        vec2 lamp = p.x < 0. ? (p.xz-vec2(-.641,.196))/.164 : (p.xz-vec2(.777,.624))/.076;
        outgoingLight *= 1. - .22*exp(-3.*dot(lamp,lamp));
      }
    ` : /* glsl */`
      vec3 tint = vec3(1.30,1.23,1.20);
      // Warm wash on the TV stand, cool fill on the patterned rug.
      vec3 d = (p-vec3(-2.62,.59,-.48))/vec3(.58,.53,.72);
      float stand = exp(-dot(d,d));
      float rug = 1.-smoothstep(.02,.15,abs(p.y));
      tint += vec3(.38,.24,.13)*stand + vec3(.02,.08,.13)*rug;
      outgoingLight = outgoingLight*tint + vec3(.022,.009,.004)*stand;
      outgoingLight = cabinetWood(outgoingLight,p);
    `
    shader.fragmentShader = header + cabinetShader + shader.fragmentShader.replace('#include <opaque_fragment>',
      'vec3 p = roomPoint;\n' + light + '\n#include <opaque_fragment>')
  }
}

// The blue side panels have their light baked below white in the vertex
// colours. Recover their HDR cores separately from the surrounding scenery.
function stageLamps(shader) {
  shader.vertexShader = shader.vertexShader.replace('#include <color_vertex>', `
    #include <color_vertex>
    if (abs(position.x)>6. && position.y>1.6 && position.y<6.0 &&
        vColor.b>.82 && vColor.r>.24 && vColor.g>.36) {
      vColor.rgb *= vec3(3.35,2.62,2.42);
    }
  `)
}

// Lighting is tied to the surface. Keep the bloom separate: only a light
// visible in the current frame should create a halo against the background.
export async function applyLighting(model, scene) {
  const cabinetShader = scene.code === '17' ? (await import('./wood.js')).cabinetShader : ''
  const seen = new Set()
  let bloom = false
  model.scene.traverse(object => {
    const mat = object.material
    if (!mat) return
    if (scene.code === '14' && mat.userData.volcano) volcanoSurface(object)
    if (seen.has(mat)) return
    seen.add(mat)
    const { surface, shade, glow } = mat.userData
    if (scene.code === '6' && mat.vertexColors && mat.map && !surface) {
      mat.color.setRGB(1.22, 1.18, 1.14)
    }
    if (surface && glow === 1) {
      // The diffuse bounce limit of the offline light atlas leaves the
      // furnished rooms short of warm indirect light. Preserve the original
      // printed artwork and light bulbs, which have separate materials.
      if (scene.code === '6') roomFill(mat, '6')
      if (scene.code === '13' && mat.map && !mat.vertexColors) mat.color.setRGB(1.16, 1.10, 1.13)
      if (scene.code === '17' && (mat.map || object.geometry.boundingBox?.min.x < -10)) {
        roomFill(mat, '17', cabinetShader)
      }
      if (scene.code === '18' && mat.vertexColors) {
        mat.customProgramCacheKey = () => 'stage-lamp'
        mat.onBeforeCompile = stageLamps
      }
    }
    if (mat.userData.transmittance) {
      mat.color.fromArray(mat.userData.transmittance)
      mat.opacity = 1
      mat.blending = MultiplyBlending
      mat.premultipliedAlpha = true
      mat.forceSinglePass = true
      mat.depthWrite = false
    }
    if (surface && mat.map) {
      // Individual UV islands have a finite margin. An unconstrained mip
      // chain would mix unrelated surfaces at grazing angles.
      mat.map.generateMipmaps = false
      mat.map.minFilter = LinearFilter
      mat.map.anisotropy = 1
    }
    if (glow > 1) {
        // Preserve the colour and dynamic range of the inner light spheres.
        const limit = mat.userData.floorGlobe === 'bulb' ? 4.4 :
          ({ '3':1.38, '6':1.60, '10':1.88, '18':2.25, '21':2.2 })[scene.code] ?? 3.
        mat.color.multiplyScalar(Math.min(limit,glow))
      if (scene.code === '18' && !mat.vertexColors && !mat.map) mat.color.b *= 1.68
      if (scene.code === '18' && mat.vertexColors && glow === 2.25) {
        mat.onBeforeCompile = shader => {
          shader.vertexShader = shader.vertexShader.replace('#include <color_vertex>', `
            #include <color_vertex>
            if (vColor.r > .82 && vColor.b > .74) vColor.rgb *= vec3(1.32,2.4,1.38);
          `)
        }
      }
        if (scene.code === '6' && mat.vertexColors && glow <= 2) mat.color.b *= 1.95
      bloom = true
    }
    if (shade && !surface && mat.isMeshBasicMaterial) {
      mat.customProgramCacheKey = () => 'shaded'
      mat.onBeforeCompile = shader => {
        shader.fragmentShader = shader.fragmentShader.replace(
          '#include <opaque_fragment>',
          `vec3 n = normalize(cross(dFdx(vViewPosition),dFdy(vViewPosition)));
           vec3 dir = mat3(viewMatrix) * normalize(vec3(.42,1.,.32));
           outgoingLight *= .84 + .22 * abs(dot(n,dir));
           #include <opaque_fragment>`)
        shader.vertexShader = 'varying vec3 vViewPosition;\n' + shader.vertexShader.replace(
          '#include <project_vertex>', '#include <project_vertex>\nvViewPosition = -mvPosition.xyz;')
        shader.fragmentShader = 'varying vec3 vViewPosition;\n' + shader.fragmentShader
      }
    }
  })
  const profile = settings[scene.code]
  return (scene.lighting === 'surface' || scene.lighting === 'moongate' || scene.code === '22' || scene.code === '26' || scene.code === '27') &&
    (bloom || profile?.glare?.some(p => p.threshold < 1))
}

// HDR support does not guarantee MSAA. Request a count both attachments
// support directly so the driver cannot round them to different values.
export function sceneSamples(gl, reversedDepth = false) {
  const counts = format => gl.getInternalformatParameter(gl.RENDERBUFFER, format, gl.SAMPLES)
  const color = counts(gl.RGBA16F)
  const depth = counts(reversedDepth ? gl.DEPTH_COMPONENT32F : gl.DEPTH_COMPONENT24)
  return [4, 2].find(n => color?.includes(n) && depth?.includes(n)) ?? 0
}

export function createBloom(renderer, world, camera, code) {
  if (!renderer.extensions.has('EXT_color_buffer_float')) return null
  const samples = sceneSamples(renderer.getContext(), renderer.capabilities.reversedDepthBuffer)
  const target = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples })
  if (renderer.capabilities.reversedDepthBuffer) target.depthTexture = new DepthTexture(1, 1, FloatType)
  // Only colour is sampled after the scene pass.
  target.resolveDepthBuffer = false
  const composer = new EffectComposer(renderer, target)
  composer.addPass(new RenderPass(world, camera))
  const profile = settings[code] ?? {}
  const scatter = lightScatter(code, profile.glare)
  // A non-finite fragment on a subpixel bevel can poison every blur level.
  // Check the exponent bits because some ANGLE drivers optimize away isnan().
  const highPass = scatter.materialHighPassFilter
  highPass.fragmentShader = highPass.fragmentShader.replace(
    'vec4 texel = texture2D( tDiffuse, vUv );', `$&
      if (any(greaterThanEqual(floatBitsToUint(abs(texel.rgb)), uvec3(0x7f800000u)))) {
        texel = vec4(0.);
      }`)
  if (code === '21') {
    // KTV has an entire wall of emissive screen pixels. A fixed number of
    // blur texels covers far too much of the room on smaller displays.
    const resize = scatter.setSize.bind(scatter)
    scatter.setSize = (w, h) => {
      const factor = Math.min(3, 2560 / Math.max(w, h))
      resize(Math.round(w * factor), Math.round(h * factor))
    }
  }
  composer.addPass(scatter)
  const output = new OutputPass()
  // Bloom's intermediate passes cover every pixel and never use scene depth.
  for (const buffer of [scatter.renderTargetBright, ...scatter.renderTargetsHorizontal,
    ...scatter.renderTargetsVertical]) buffer.depthBuffer = false

  // Three r187 normally blends back into the multisampled HDR scene, forcing
  // another full-size resolve. Add the same linear RGB in the output shader
  // before grading, for both live frames and the accumulated still.
  const quad = scatter._fsQuad
  const draw = quad.render.bind(quad)
  quad.render = renderer => {
    if (quad.material !== scatter.blendMaterial) draw(renderer)
  }
  output.uniforms.glareMap = { value: scatter.renderTargetsHorizontal[0].texture }
  output.material.fragmentShader = output.material.fragmentShader
    .replace('uniform sampler2D tDiffuse;', 'uniform sampler2D tDiffuse, glareMap;')
    .replace('gl_FragColor = texture2D( tDiffuse, vUv );',
      '$&\n gl_FragColor.rgb += texture2D( glareMap, vUv ).rgb;')
  if (profile.lift) {
    // Final additive light and HSV adjustment in the bar's compositor.
    const m = output.material
    m.fragmentShader = m.fragmentShader.replace('#include <tonemapping_pars_fragment>', `
      uniform vec3 lift;
      uniform float saturation;
      uniform float value;
      #include <tonemapping_pars_fragment>`).replace('// tone mapping', `
      vec3 c = gl_FragColor.rgb;
      float peak = max(max(c.r,c.g),c.b);
      gl_FragColor.rgb = mix(vec3(peak), c, saturation) * value + lift;`)
    for (const key of ['lift', 'saturation', 'value']) m.uniforms[key] = { value: profile[key] }
  }
  composer.addPass(output)
  return composer
}

// Cycles computes glare from the excess radiance above a soft threshold.
// One shared blur pyramid approximates the close and broad lobes of stacked
// glare nodes. Only visible pixels contribute, including when moving.
function lightScatter(code, layers) {
  // Special materials calibrated against their own HDR light cores.
  const fixed = { '2': .37, '12': .10, '16': .37, '19': .37 }[code]
  const pass = new UnrealBloomPass(new Vector2(1, 1), fixed ?? .37, .16, 1.015)
  if (fixed) return pass
  const filter = pass.materialHighPassFilter
  if (code === '10') {
    // The neon sign uses separate orange and violet Gaussian blur chains.
    pass.strength = .21
    pass.threshold = 1.01
    pass.radius = 0
    pass.compositeMaterial.uniforms.bloomFactors.value = [1.44, .84, .32, .12, .035]
    filter.fragmentShader = filter.fragmentShader.replace('luminance( texel.xyz )',
      'max(texel.r,max(texel.g,texel.b))').replace('vec4 outputColor =', `
        if (texel.b < texel.r*.4) texel.rgb *= vec3(1.36,.24,.05);
        else if (texel.r < texel.b*.92) texel.rgb *= vec3(.28,.27,.87);
        vec4 outputColor =`)
    return pass
  }
  if (!layers?.length) return pass
  const total = layers.reduce((sum, layer) => sum + layer.strength, 0)
  if (!total) {
    pass.strength = 0
    return pass
  }
  const mean = key => layers.reduce((sum, layer) => sum + layer.strength * layer[key], 0) / total
  // UnrealBloomPass sums five levels with total gain 9. The HDR peaks of
  // tiny lamps were compressed separately in materials.py before shipping.
  const gain = ({ '3': 1.65, '4': .46, '6': 1.15, '9': 1.8, '13': 1.07, '14': .70, '17': 4, '18': 1.75, '21': .25 })[code] ?? 1
  pass.strength = gain * total / 9
  pass.radius = Math.max(0, mean('size') - .25)
  pass.threshold = mean('threshold')
  pass.highPassUniforms.smoothWidth.value = mean('smoothness')
  filter.uniforms.saturation = { value: mean('saturation') }
  filter.fragmentShader = 'uniform float saturation;\n' + filter.fragmentShader.replace(
    'float v = luminance( texel.xyz );', 'float v = max(texel.r,max(texel.g,texel.b));'
  ).replace('float alpha = smoothstep( luminosityThreshold, luminosityThreshold + smoothWidth, v );', `
    float knee = max(.001, smoothWidth);
    float delta = v - luminosityThreshold;
    float edge = clamp(delta + knee, 0., 2. * knee);
    float alpha = max(delta, .25 * edge * edge / knee) / max(v, .0001);
    texel.rgb = max(vec3(0.), mix(vec3(v), texel.rgb, saturation));`)
  if (code === '18') {
    pass.radius = .08
    filter.fragmentShader = filter.fragmentShader.replace('vec4 outputColor =', `
      if (texel.b > texel.r * 1.4) texel.rgb *= vec3(.64,.69,1.06);
      else if (texel.r > texel.g * 1.25) texel.rgb *= vec3(.54,.72,.58);
      vec4 outputColor =`)
  }
  return pass
}
