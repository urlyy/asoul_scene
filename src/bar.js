// Cycles' bar has separate area lights on each level. Restore the bounce
// lost in the diffuse bake in linear light, leaving the contact masks intact.
export function setupBar(model) {
  const seen = new Set()
  model.scene.traverse(({ material }) => {
    if (!material || seen.has(material)) return
    seen.add(material)
    if (material.userData.surface) {
      material.customProgramCacheKey = () => 'barTimber'
      material.onBeforeCompile = lightBar
    } else if (material.map && !material.transparent) {
      // Painted glass receives cool sky light through the blue rose pattern.
      material.color.multiplyScalar(1.045)
    }
  })
}

// Four elliptical mouldings sit on the first-floor back wall. Some faces
// of each panel use the light atlas and the rest interpolate vertex light.
// Evaluate the entire relief together so the internal triangle edges vanish.
const wallRelief = /* glsl */`
  float arcDistance(vec2 p, float radius, float top) {
    vec2 q = vec2(p.x, min(p.y - top, 0.));
    vec2 gradient = q / vec2(radius * radius, .52 * .52);
    float d = (dot(q, gradient) - 1.) / max(2. * length(gradient), .001);
    return length(vec2(d, max(0., p.y - top)));
  }

  vec3 woodRelief(vec3 p) {
    float center = p.x < -1.4 ? -2.05 : p.x < .1 ? -.66 : .94;
    float base = abs(center) < .7 ? 2.03 : 2.13;
    vec2 local = p.xy - vec2(center, base);
    float shade = 1. - .26 * smoothstep(2.91, 3.08, p.y);
    vec3 wood = vec3(.042,.0205,.033);
    if (p.z < -2.59) {
      float rim = min(min(arcDistance(p.xy, 3.13, 2.60), arcDistance(p.xy, 2.97, 2.68)),
                      min(arcDistance(p.xy, 2.85, 2.72), arcDistance(p.xy, 2.59, 3.10)));
      // Contact under the rolled lip and the broad shadow of each pilaster.
      float gap = max(abs(local.x) + .14 * local.y - .41, .325 * abs(local.x) - local.y);
      shade *= 1. - .36 * exp(-max(gap, 0.) * 23.);
      shade *= 1. - .39 * exp(-abs(rim - .019) * 83.);
      wood = mix(vec3(.045,.022,.034), vec3(.049,.021,.032), smoothstep(2.58,2.74,p.y));
    } else if (p.z > -2.494 && local.y < .23 && local.x >= -.015) {
      wood = vec3(.075,.025,.031);
      shade = .92 + 2.2 * (p.z + 2.5);
    } else {
      // Rose and mahogany facets with narrow raised vertical beads.
      if (p.z >= -2.5261 && p.z <= -2.5089) {
        bool middle = abs(center) < .7;
        bool rose = middle ? p.x < -.56 - .073 * (p.y - 2.08) : local.x < .1 - .08 * local.y;
        wood = rose ? vec3(.085,.025,.031) : vec3(.051,.021,.034);
        if (middle) {
          // Match the soft warm bounce in each sloping wood facet's local frame.
          vec2 delta = p.xy - vec2(rose ? -.651 : -.520, 2.737);
          vec2 offset = mat2(1., -.073, .073, 1.) * delta;
          float glow = 1. - smoothstep(0., 1., length(offset / vec2(rose ? .045 : .052, .168)));
          wood += vec3(.037,.018,.007) * glow;
        }
      }
      if (p.z > -2.507) wood = vec3(.056,.025,.038);
      float edge = abs(local.x) + .14 * local.y;
      shade *= 1. - .24 * smoothstep(.32,.41,edge);
    }
    return wood * shade;
  }
`

function lightBar(shader) {
  const varying = 'centroid varying vec3 barPoint;\n'
  shader.vertexShader = varying + shader.vertexShader.replace(
    '#include <project_vertex>', `#include <project_vertex>
    barPoint = (modelMatrix * vec4(transformed, 1.)).xyz;`)
  shader.fragmentShader = varying + wallRelief + shader.fragmentShader.replace(
    '#include <opaque_fragment>', /* glsl */`
    vec3 p = barPoint;
    float x = abs(p.x);
    vec3 c = outgoingLight;
    float peak = max(max(c.r, c.g), c.b);
    float shade = 1. - smoothstep(.04, .45, peak);
    float height = p.y;
    float grain = p.x * 127. + .39 * sin(p.y * 5. + p.x * 7.) + 1.6 * sin(p.x * 36.);
    float weave = 1. + (.12 * sin(grain) + .08 * sin(grain * 2.3) + .047 * sin(grain * .41)) *
                        (1. - smoothstep(1., 3., fwidth(grain)));
    vec3 lit = c * 1.16;
    // The fine inlaid joints receive light reflected by the maple floor.
    if (height < 0. && height > -.05) lit += vec3(.096,.031,.011) * shade;
    if (height > .003) {
      vec3 ambient = c * 1.21 + vec3(.008,.003,.003) * shade;
      lit = ambient;
      // Keep the cornice above the panels separate from the pilaster tips.
      float trimTop = p.z < -2.54 ? 3.046 : 3.17;
      if (p.z >= -2.661 && p.z < -2.44 && height >= 2.018 && height < trimTop && x < 3.15) {
        lit = mix(woodRelief(p), ambient, smoothstep(trimTop - .085, trimTop, height));
      } else if (height > 3.39 && p.z > -4.2) {
        // Honey diffusers above both ends of the upper liquor cabinet.
        vec2 diffuser = (vec2(x,height) - vec2(2.2,5.9)) * vec2(.8,.55);
        float warm = exp(-dot(diffuser,diffuser));
        lit = c * (1.36 + .18 * warm) + vec3(.019,.009,.006) * shade;
        float rim = (1. - smoothstep(.045,.055,abs(height - 3.86))) *
                    (1. - smoothstep(3.34,3.42,abs(p.x + .1)));
        lit += vec3(.066,.046,.020) * rim * (1. - smoothstep(.56,.65,abs(p.z + .72)));
      } else if (height > 3.0 && height <= 3.39) {
        float edge = smoothstep(1.08, 1.3, p.z) * (1. - smoothstep(1.45,1.65,p.z));
        vec3 fascia = c * 1.38 + mix(vec3(.012,.006,.004), vec3(.038,.022,.019), edge) * shade;
        lit = mix(ambient, fascia, smoothstep(3.,3.13,height));
      } else if (p.z > -2.49 && height < 3.) {
        if (x > 3.76) {
          // Timber behind the banquettes, brighter under the right sconce.
          float bounce = mix(.011,.046,smoothstep(-4.7,4.7,p.x));
          float timber = 1. - smoothstep(1.17,1.32,height);
          float seat = smoothstep(.55,.9, c.g / max(c.r,.001));
          vec3 amber = mix(vec3(1.,.31,.18), vec3(.47,.29,.05), seat);
          float grainLight = mix(1., weave, timber * (1. - seat));
          vec3 panel = c * 1.49 + amber * bounce * (.45 + .55 * timber) * shade * grainLight;
          float side = smoothstep(3.76,4.13,x) * (1. - smoothstep(2.82,3.,height));
          lit = mix(ambient, panel, side * smoothstep(-2.49,-2.17,p.z));
        } else if (height < 1.025 && p.z > -.74 && p.z < .82) {
          // The counter panels are recessed behind the stiles and lip.
          float panels = 1. - smoothstep(.0005,.0018,abs(p.z + .009));
          float key = 1. - smoothstep(-.6, 3.1, p.x);
          float frame = smoothstep(.02,.25,height) * (1.-smoothstep(.83,.98,height));
          lit = c * 1.48 + vec3(.014,.005,.003) * shade * (.4 + .6 * frame);
          lit += panels * vec3(.064,.024,.014) * (.13 + .87 * key) * weave;
        } else if (p.x > 2.14 && p.x < 3.01 && height < 1.55 && height > 1.13 && p.z > -.56) {
          // Red enamel still carries a cool varnish highlight.
          lit = c * 1.66 + vec3(.068,.014,.018) * shade;
        } else if (p.z < -1.33 && height < 2.3) {
          lit = c * 1.28 + vec3(.020,.007,.003) * shade;
          // Warm spill from the name plates fades towards the lower shelves.
          float light = 1. - smoothstep(.10,.43,abs(height - 1.83));
          lit += vec3(.023,.014,.006) * light * shade;
          if (height > 1.701 && height < 1.953 && x < 3.198) {
            float relief = .7 + .3 * smoothstep(1.70,1.78,height) * (1. - smoothstep(1.89,1.952,height));
            float front = 1. - smoothstep(.0001,.003,abs(p.z + 1.627));
            lit = mix(lit, vec3(.154,.053,.032) * weave * relief, front);
          }
          // Oak casks, with alternating vertical and horizontal staves.
          float shelf = p.x < 0. ? p.x + 3.223 : p.x;
          if (height >= 1.979 && height < 2.265 && p.z > -1.97 && p.z < -1.66 &&
              (abs(shelf - .181) < .128 || (shelf > .746 && shelf < 1.335))) {
            float across = shelf > 1. ? height : p.x;
            float grainLine = sin(across * 347. + .36 * sin(p.y * 21.));
            float oak = smoothstep(.08,.24,c.r);
            lit *= 1. + oak * (.22 + .1 * grainLine);
          }
        } else if (p.z > -.668 && p.z < -.509 && height > 2.161 && height < 2.291) {
          // Soft rectangular reflections in the four silver bell shades.
          float bulb = p.x < -2. ? -3.579 : p.x < 0. ? -.734 : p.x < 2. ? 1.391 : 3.381;
          float glint = 1. - smoothstep(.009,.032,abs(p.x - bulb + .006));
          glint *= 1. - smoothstep(.017,.042,abs(height - 2.222));
          lit += vec3(.28,.235,.207) * glint;
        }
      }
    }
    outgoingLight = mix(lit,c, smoothstep(.44,1.,peak));
    #include <opaque_fragment>`)
}
