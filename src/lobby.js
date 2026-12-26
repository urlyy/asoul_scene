import {
  BufferGeometry, Color, DoubleSide, Mesh, MeshBasicMaterial, RedFormat,
  RepeatWrapping, RGFormat, SRGBColorSpace, TextureLoader,
} from 'three'
import duskURL from './lobby/16-dusk.png'
import calciteURL from './lobby/16-calcite.png'
import latticeURL from './lobby/16-lattice.png'
import canopyURL from './lobby/16-canopy.png'

// These maps live outside the GLB. Start them alongside the model, and
// give the viewer the same textures without a second request or decode.
let pendingMaps
export function preloadMaps(signal) {
  if (pendingMaps) return pendingMaps
  const loader = new TextureLoader()
  const maps = Promise.all(
    [duskURL, calciteURL, latticeURL, canopyURL].map(url => loader.loadAsync(url)))
  signal?.addEventListener('abort', () => { pendingMaps = undefined }, { once: true })
  pendingMaps = maps
  return maps
}

// The floor's top is part of the same atlas as the skyline and front desk.
// Reuse only its two triangles for the direction-dependent stone material.
function splitFloor(model) {
  let floor
  model.scene.traverse(({ geometry, material }) => {
    if (!geometry?.index || !material?.userData.surface || !material.map) return
    const position = geometry.attributes.position
    const corner = i => Math.abs(position.getX(i)) === 22 && position.getY(i) === 0
    const indices = geometry.index.array, keep = [], top = []
    for (let i = 0; i < indices.length; i += 3) {
      const a = indices[i], b = indices[i + 1], c = indices[i + 2]
      const group = corner(a) && corner(b) && corner(c) ? top : keep
      group.push(a, b, c)
    }
    if (top.length !== 6) return
    geometry.setIndex(keep)
    floor = new BufferGeometry().setAttribute('position', position).setIndex(top)
  })
  return floor
}

export async function setupLobby(model, world, renderer) {
  model.scene.traverse(({ geometry, material }) => {
    // The blue wash sits only 2 mm in front of the two concrete columns.
    // Recess their backing to 10 mm, within the original 12 mm bevel.
    if (material?.userData.surface && geometry?.attributes.position) {
      const p = geometry.attributes.position
      for (let i = 0; i < p.count; i++) {
        if (Math.abs(p.getZ(i) + 6.84955) < .0001 && Math.abs(p.getX(i)) > 8.7) {
          p.setZ(i, p.getZ(i) - .008)
        }
      }
    }
    if (material?.userData.surface && material.vertexColors && material.userData.glow === 1) {
      material.customProgramCacheKey = () => 'lobbyWindow'
      material.onBeforeCompile = windowLight
    }
  })
  const maps = preloadMaps()
  pendingMaps = undefined
  const [dusk, calcite, lattice, canopy] = await maps
  dusk.colorSpace = SRGBColorSpace
  calcite.wrapS = calcite.wrapT = RepeatWrapping
  // The original non-colour maps use one channel each for the stone grain,
  // window shadows, contact shadow and light strip. Keep just those channels.
  calcite.format = lattice.format = RedFormat
  canopy.format = RGFormat
  for (const texture of [calcite, lattice, canopy]) {
    texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy())
  }

  const floor = splitFloor(model)
  if (!floor) return
  const material = new MeshBasicMaterial({ side: DoubleSide })
  material.customProgramCacheKey = () => 'lobbyFloor'
  material.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, {
      dusk: { value: dusk }, calcite: { value: calcite },
      lattice: { value: lattice }, canopy: { value: canopy },
      windowShadow: { value: new Color(0x506d8c) },
      deskShadow: { value: new Color(0x557193) },
      stripLight: { value: new Color(0x94b5ff) },
    })
    const varying = 'centroid varying vec3 floorPoint;\n'
    shader.vertexShader = varying + shader.vertexShader.replace(
      '#include <project_vertex>', `#include <project_vertex>
      floorPoint = (modelMatrix * vec4(transformed, 1.)).xyz;`)
    // 16.blend samples Dusk with the incoming ray. Its shadows and marble
    // stay anchored to the room in Blender's XY plane (Three's X, -Z).
    shader.fragmentShader = varying + /* glsl */`
      uniform sampler2D dusk, calcite, lattice, canopy;
      uniform vec3 windowShadow, deskShadow, stripLight;
    ` + shader.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
      vec3 eye = normalize(cameraPosition - floorPoint);
      vec2 p = vec2(floorPoint.x, -floorPoint.z);
      vec2 uv = p / vec2(40., 32.) + vec2(.5, .75);
      vec2 desk = texture2D(canopy, (p + vec2(3.5, 4.)) / vec2(7., 6.)).rg;
      vec3 sunset = texture2D(dusk, vec2(.5 - .5 * eye.x, eye.y)).rgb;
      vec3 stone = mix(sunset, windowShadow, texture2D(lattice, uv).r);
      stone *= texture2D(calcite, uv).r * 1.32 - .058;
      outgoingLight = mix(mix(stone, deskShadow, desk.r), stripLight, desk.g);
      #include <opaque_fragment>`)
  }
  world.add(new Mesh(floor, material))
}

// Baking a 10.6 m upright at just its end vertices spreads the bright cap
// across its whole length. Evaluate the two Blender ramps per fragment.
function windowLight(shader) {
  shader.uniforms.riverHaze = { value: new Color(0x6d7097) }
  shader.uniforms.frameColors = { value: [
    0x29365a, 0x253356, 0x343452, 0x677190, 0xa3a8b9,
    0x34446d, 0x35426a, 0x657594, 0xfaf5eb, 0xfff5ee,
  ].map(color => new Color(color)) }
  const varying = 'centroid varying vec3 lobbyPoint;\nflat varying float post;\n'
  shader.vertexShader = varying + shader.vertexShader.replace('#include <project_vertex>', /* glsl */`
    #include <project_vertex>
    lobbyPoint = position;
    post = -1.;
    if (position.z < -7.098 && position.z > -7.191 && abs(position.x) < 21.
        && (position.y < .01 || position.y > 10.59)) {
      float x = position.x;
      // The thin edge strip is centred 26 mm from the spine. The side bays
      // have their own spacing, including five irregular bays to the left.
      float centre = .372213 + 1.642114 * round((x - .372213) / 1.642114);
      if (x > 12.) centre = 17.2 + 1.64 * round((x - 17.2) / 1.64);
      if (x < -12.) centre = x < -19. ? -19.24 : x < -17. ? -17.62 :
                             x < -16. ? -16.08 : x < -14. ? -14.53 : -12.985;
      post = step(.02345, abs(x - centre));
    }`)
  shader.fragmentShader = varying + 'uniform vec3 frameColors[10], riverHaze;\n' +
    shader.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
      if (post >= 0.) {
        float h = lobbyPoint.y / 10.6;
        vec4 stops = post > 0. ? vec4(.26,.50,.72,1.) : vec4(.35,.54,.73,.98);
        int i = post > 0. ? 5 : 0;
        vec4 t = smoothstep(vec4(0.,stops.xyz), stops, vec4(h));
        vec3 metal = mix(frameColors[i],frameColors[i+1],t.x);
        metal = mix(metal,frameColors[i+2],t.y);
        metal = mix(metal,frameColors[i+3],t.z);
        outgoingLight = mix(metal,frameColors[i+4],t.w);
      } else if (lobbyPoint.z < -300.) {
        // Tall facade triangles interpolate straight through the river fog.
        // Restore the opaque end of the world-space mist bank at their base.
        float haze = .322 + (.466 * lobbyPoint.x - 16.57 * (lobbyPoint.y - 1.590284))
                            / (14.688778 - lobbyPoint.z);
        outgoingLight = mix(outgoingLight,riverHaze,smoothstep(.76,1.,haze));
      }
      #include <opaque_fragment>`)
}
