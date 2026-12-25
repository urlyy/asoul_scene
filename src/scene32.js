import { LinearMipmapLinearFilter, Scene, ShaderMaterial, WebGLRenderTarget } from 'three'
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js'

// At the opening angle the bow is dark. The narrow warm highlight is
// visible as the camera turns towards the doors (frames 2046 and 4086).
const grip = /* glsl */ `
  vec3 eye = normalize(doorRay);
  // A broad lobe in three dimensions. The horizontal angle alone gives
  // a bright stripe even when looking almost straight down at the grip.
  vec3 delta = eye - normalize(vec3(.732, .018, .681));
  float facing = exp(-30. * dot(delta, delta));
  float z = doorPoint.z - 9. * step(6., doorPoint.z);
  bool nearJamb = z < 1.;
  float y = doorPoint.y - .862;
  float x = doorPoint.x + 3.961 + .004 * pow(abs(y) / .053, 2.);
  vec2 radial = vec2(x, z - (nearJamb ? .604 : 1.571));
  vec2 n = radial / max(length(radial), .0001);
  vec2 halfVector = normalize(vec2(max(eye.x, 0.), eye.z) + vec2(.936, .352));
  float v = (y - .026 * eye.y) / .035;
  float glint = pow(max(dot(n, halfVector), 0.), 17.) * exp(-v*v*v*v);
  vec3 tint = nearJamb ? vec3(.235, .153, .115) : vec3(.32, .233, .108);
  outgoingLight += tint * facing * glint;
`

// A second set of lights is visible through the satin glass. Intersect
// the sight line with the other wall so their blurred edges move in parallax.
const frost = /* glsl */ `
  vec2 q = doorPoint.zy - (doorPoint.x + 10.15) * doorRay.zy / max(doorRay.x, .01);
  float right = smoothstep(-7.39, -7.13, q.x) - smoothstep(-4.89, -4.71, q.x);
  float left = smoothstep(-4.57, -4.39, q.x) - smoothstep(-2.14, -1.94, q.x);
  float top = smoothstep(2.78, 3.04, q.y);
  float lit = smoothstep(.38, .67, q.y) - smoothstep(2.24, 2.50, q.y)
            + top - smoothstep(4.53, 4.84, q.y);
  float shade = .5 + .5 * sin(5.3*q.x + 3.*q.y + sin(3.*q.x - q.y));
  vec3 cool = mix(vec3(.037, .037, .037), vec3(.067, .071, .045), shade);
  vec3 warm = mix(vec3(.05, .065, .025), vec3(.104, .092, .056), shade);
  warm += vec3(.068, .031, .049) * smoothstep(6.84, 7.02, -q.x);
  vec3 upper = mix(vec3(.106, .119, .065), vec3(.177, .14, .114), smoothstep(5.24, 6.06, -q.x));
  cool += top * vec3(.03, .021, .024);
  warm = mix(warm, upper, top);
  outgoingLight += (left * cool + right * warm) * lit * smoothstep(.01, .24, doorRay.x);
`

function setupGrip(model) {
  model.scene.traverse(mesh => {
    if (!mesh.isMesh) return
    const isGrip = mesh.name.startsWith('BowGrip')
    if (!isGrip && !mesh.name.startsWith('Frost')) return
    const material = mesh.material = mesh.material.clone()
    material.customProgramCacheKey = () => isGrip ? '32-grip' : '32-frost'
    material.onBeforeCompile = shader => {
      const header = 'centroid varying vec3 doorPoint;\n'
      shader.vertexShader = header + shader.vertexShader.replace('#include <begin_vertex>', `
        #include <begin_vertex>
        doorPoint = (modelMatrix * vec4(transformed, 1.)).xyz;
      `)
      shader.fragmentShader = header + shader.fragmentShader.replace('#include <opaque_fragment>', `
        vec3 doorRay = cameraPosition - doorPoint;
        ${isGrip ? grip : frost}
        #include <opaque_fragment>
      `)
    }
  })
}

// Veiling light only reaches the edge of a window when the eye can
// see the sun through its transom. Test in metres along the solar ray.
function windowLight(mesh) {
  if (!/^(Pleated_curtains|Horizontal_sash|Vertical_sash)/.test(mesh.name)) return
  const material = mesh.material = mesh.material.clone()
  material.customProgramCacheKey = () => '32-window'
  material.onBeforeCompile = shader => {
    const header = 'centroid varying vec3 windowRay;\n'
    shader.vertexShader = header + shader.vertexShader.replace('#include <begin_vertex>', `
      #include <begin_vertex>
      windowRay = (modelMatrix * vec4(transformed, 1.)).xyz - cameraPosition;
    `)
    shader.fragmentShader = header + shader.fragmentShader.replace('#include <opaque_fragment>', `
      const vec3 sun = vec3(.68192, .20212, -.70295);
      vec2 pane = cameraPosition.yz + sun.yz * ((3.82 - cameraPosition.x) / sun.x);
      float h = abs(pane.x - 2.57);
      float w = abs(mod(pane.y - .1, 3.9) - 1.95);
      float clear = (1. - smoothstep(.25, .38, h)) * (1. - smoothstep(.85, 1.19, w));
      vec3 d = normalize(windowRay) - sun;
      float r2 = dot(d,d);
      outgoingLight += vec3(1.,.74,.42) * clear * (.7*exp(-650.*r2) + .16*exp(-100.*r2));
      #include <opaque_fragment>
    `)
  }
}

// At the wall, even a zero-radius blur is still a quarter-size image.
// Crossfade the actual geometry over it before changing render paths.
function exteriorFocus(exterior, haze) {
  const weight = { value: 0 }
  const size = { value: [1, 1] }
  const materials = new Map()
  for (const mesh of exterior.children) {
    if (!materials.has(mesh.material)) {
      const material = mesh.material.clone()
      materials.set(mesh.material, material)
      material.customProgramCacheKey = () => '32-focus'
      material.onBeforeCompile = shader => {
        shader.uniforms.defocus = weight
        shader.uniforms.viewSize = size
        shader.uniforms.softView = { value: haze.texture }
        shader.fragmentShader = `
          uniform float defocus;
          uniform vec2 viewSize;
          uniform sampler2D softView;
        ` + shader.fragmentShader.replace('#include <opaque_fragment>', `
          if (defocus > 0.) {
            vec3 soft = texture2D(softView, gl_FragCoord.xy / viewSize).rgb;
            outgoingLight = mix(outgoingLight, soft, defocus);
          }
          #include <opaque_fragment>
        `)
      }
    }
    mesh.material = materials.get(mesh.material)
  }
  return (amount, width, height) => {
    weight.value = amount
    size.value[0] = width
    size.value[1] = height
  }
}

// Resolve the distant buildings and trees separately. Their silhouettes
// soften behind the sash without smearing foreground rails or curtain hems.
export function setup32(model, world, renderer, signal) {
  setupGrip(model)
  model.scene.traverse(windowLight)
  const exterior = new Scene()
  const sky = world.background
  exterior.background = sky
  const distance = new WebGLRenderTarget(1, 1, {
    generateMipmaps: true, minFilter: LinearMipmapLinearFilter,
  })
  const haze = new WebGLRenderTarget(1, 1, { depthBuffer: false })
  const blur = new ShaderMaterial({
    depthTest: false, depthWrite: false,
    uniforms: { image: { value: distance.texture }, radius: { value: 1 } },
    vertexShader: /* glsl */ `
      varying vec2 v;
      void main() {
        v = uv;
        gl_Position = vec4(position.xy, 0., 1.);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 v;
      uniform sampler2D image;
      uniform float radius;
      void main() {
        vec2 s = radius / vec2(textureSize(image, 0));
        float lod = log2(max(1., radius * 1.32));
        vec3 light = textureLod(image, v, lod).rgb * 2.;
        for (int i = 0; i < 8; ++i) {
          float a = float(i) * .78539816;
          light += textureLod(image, v + vec2(cos(a), sin(a))*s, lod).rgb;
        }
        gl_FragColor = vec4(light * .1, 1.);
      }`,
  })
  const quad = new FullScreenQuad(blur)
  signal?.addEventListener('abort', () => {
    distance.dispose()
    haze.dispose()
    blur.dispose()
    quad.dispose()
  }, { once: true })
  for (const mesh of [...model.scene.children]) {
    if (mesh.userData.exterior) exterior.add(mesh)
  }
  const focus = exteriorFocus(exterior, haze)
  return (camera, dirty) => {
    if (!dirty) return false
    const { x, y, z } = camera.position
    const { width, height } = renderer.domElement
    const depth = Math.min(4.15 - Math.abs(x), y, 3.2 - y, z, 12 - z)
    // The depth pass must always use the original surface colours.
    focus(0, width, height)
    if (depth <= 0) {
      // A visitor can also move outside and look back through the glazing.
      if (!exterior.parent) world.add(exterior)
      world.background = sky
      return true
    }
    exterior.removeFromParent()
    distance.setSize(Math.ceil(width / 2), Math.ceil(height / 2))
    haze.setSize(Math.ceil(width / 4), Math.ceil(height / 4))
    // As the eye crosses the wall, smoothly bring the surroundings into focus.
    blur.uniforms.radius.value = Math.max(width, height) * .00135 * Math.min(1, depth * 2.5)
    const previous = renderer.getRenderTarget()
    try {
      renderer.setRenderTarget(distance)
      renderer.render(exterior, camera)
      renderer.setRenderTarget(haze)
      quad.render(renderer)
    } finally {
      renderer.setRenderTarget(previous)
    }
    world.background = haze.texture
    if (depth < .4) {
      const t = depth / .4
      focus(t*t*(3 - 2*t), width, height)
      world.add(exterior)
    }
    return true
  }
}
