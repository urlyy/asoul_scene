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
      material.color.multiplyScalar(.98)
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
    float height = p.y;
    vec3 lit = c * 1.14;
    float grain = p.x * 127. + .39 * sin(p.y * 5. + p.x * 7.) + 1.6 * sin(p.x * 36.);
    float weave = 1. + (.12 * sin(grain) + .08 * sin(grain * 2.3) + .047 * sin(grain * .41)) *
                        (1. - smoothstep(1., 3., fwidth(grain)));
    float fleck = p.z * 313. + 1.15 * sin(p.z * 24. + p.x * 1.4) + .8 * sin(p.z * 73.);
    float fiber = (1. - smoothstep(.85, 3.5, fwidth(fleck))) *
                  (.14 * sin(fleck) + .09 * sin(fleck * .46) + .07 * sin(fleck * 1.57));
    if (height < .0006) {
      // Horizontal wax streaks across the boards. Suppress subpixel grain at grazing angles.
      lit *= vec3(1.24,1.06,.91) * (1. + fiber);
      if (height < 0. && height > -.05) lit += vec3(.009,.003,.001);
    } else if (height > .003) {
      float trimTop = p.z < -2.54 ? 3.046 : 3.17;
      if (p.z >= -2.661 && p.z < -2.44 && height >= 2.018 && height < trimTop && x < 3.15) {
        lit = mix(woodRelief(p) * vec3(.46,.41,.39), lit, smoothstep(trimTop - .085, trimTop, height));
      } else if (height > 3.17 && p.z > -4.2) {
        // The two hanging shades sit in front of the timber, clear of the shelf.
        // Recover the hot centre lost in the diffuse atlas only inside the glass.
        vec3 lamp = p.x < 0. ? vec3(-2.25635,5.97009,-1.654) : vec3(2.19667,5.98029,-1.654);
        vec3 local = p - lamp;
        float r = length(local.xz);
        float along = abs(local.y);
        float shade = (1. - smoothstep(.149,.155,r)) * (1. - smoothstep(.216,.249,along));
        float core = 1. - smoothstep(.018,.238,abs(local.y+.03));
        vec3 amber = vec3(1.58,.59,.072) + vec3(4.6,3.50,1.22)*core*core;
        // Reflected light tapers across the woodwork, strongest on the right.
        float shelf = smoothstep(4.45,5.42,height) * (1. - smoothstep(6.48,7.51,height));
        shelf *= smoothstep(.47,1.81,-p.z) * (1. - smoothstep(2.21,3.42,x));
        float spill = exp(-1.48*dot(local,local));
        float side = smoothstep(2.60,3.47,p.x) * smoothstep(4.18,5.14,height);
        float bounce = (.29 + .11*smoothstep(-1.,1.6,p.x)) * shelf + .38*side;
        lit *= 1. + bounce * vec3(1.,.91,.75);
        lit += vec3(.037,.017,.006)*shelf + vec3(.012,.006,.003)*side;
        lit += vec3(.138,.064,.012)*spill;
        lit = mix(lit,amber,shade);
        float wood = smoothstep(.085,.29,c.r-c.b) * (1.-smoothstep(.38,.81,peak));
        lit *= 1. + .39 * wood * (weave - 1.);
        if (p.z > 1.18 && p.z < 1.51 && height < 4.24 && x < 5.3) lit *= .57;
      } else if (p.z < -1.32 && p.z > -2.33 && height < 2.32 && x < 3.26) {
        // The bright brass signs and the recessed bottles do not share the same light.
        float spill = 1. - smoothstep(.06,.36,abs(height - 1.83));
        float key = .58 + .42 * cos(1.96 * (p.x - .34));
        lit *= vec3(1.13,1.02,.94) + vec3(.32,.19,.07) * spill * key;
        lit *= mix(weave,1.,smoothstep(.17,.47,peak));
        if (height > 1.701 && height < 1.953) {
          float relief = .56 + .44 * smoothstep(1.70,1.78,height) * (1. - smoothstep(1.89,1.952,height));
          float front = 1. - smoothstep(.0001,.003,abs(p.z + 1.627));
          lit = mix(lit, vec3(.138,.044,.022) * weave * relief * (.61 + .39 * key), front);
        }
        float shelf = p.x < 0. ? p.x + 3.223 : p.x;
        if (height >= 1.979 && height < 2.265 && p.z > -1.97 && p.z < -1.66 &&
            (abs(shelf - .181) < .128 || (shelf > .746 && shelf < 1.335))) {
          float across = shelf > 1. ? height : p.x;
          float grainLine = sin(across * 347. + .36 * sin(p.y * 21.));
          lit *= 1. + smoothstep(.06,.21,c.r) * (.07 + .13 * grainLine);
        }
      } else if (x < 3.4 && height < 1.121 && p.z > -.74 && p.z < .82) {
        float panels = 1. - smoothstep(.0005,.0018,abs(p.z + .009));
        float vertical = smoothstep(.22,.27,height) * (1. - smoothstep(.81,.87,height));
        lit *= 1. + panels * vertical * (weave - .86) * 1.4;
        if (height > 1.04) lit *= 1. + fiber;
        if (p.z > .22 && height > .78 && height < .88) {
          // Soft reflections where the red leather curves over the welt.
          float welt = 1. - smoothstep(.002,.019,abs(height - .853));
          float seatX = p.x < -1.7 ? -2.426 : p.x < -.4 ? -1.032 : p.x < 1. ? .187 : 1.732;
          float shine = 1. - smoothstep(.02,.21,abs(p.x - seatX + .047));
          lit += vec3(.048,.022,.018) * welt * shine;
        }
      } else if (p.x > 2.13 && p.x < 3.07 && height < 1.65 && height > 1.121 && p.z > -.69 && p.z < .01) {
        float side = 1. - smoothstep(.00025,.003,abs(abs(p.x - 2.573) - .415));
        float red = smoothstep(.008,.04,c.r - 2. * c.g);
        // One continuous lacquer highlight across the flat side and its bevel.
        float edge = smoothstep(.04,.26,-p.z) * (.68 + .32 * smoothstep(1.14,1.55,height));
        vec3 enamel = mix(vec3(.048,.002,.006), vec3(.22,.005,.016), edge);
        lit = mix(lit, enamel, red * side);
      } else if (p.z > -1.09 && p.z < -.50 && height > 2.145 && height < 2.295) {
        // Each silver shade has a broad warm reflection facing the centre of the room.
        vec2 bulb = p.x < -2. ? vec2(-3.58,-.588) : p.x < 0. ? vec2(-.747,-.793) :
                    p.x < 2. ? vec2(1.434,-.980) : vec2(3.38,-.588);
        vec2 radial = p.xz - bulb;
        float r = length(radial);
        if (r < .083) {
          float facing = dot(radial / max(r,.001), vec2(-sign(bulb.x)*.94,.341));
          float light = smoothstep(.57,.99,facing);
          float roll = smoothstep(.026,.043,r) * (1. - smoothstep(2.26,2.29,height));
          float lip = smoothstep(.073,.08,r);
          float silver = .084 + .046 * facing + .50 * light + .22 * lip;
          lit = mix(lit, vec3(silver) * vec3(1.,.97,.93) + vec3(.0,.0,.023), roll);
          lit += vec3(.065,.058,.042) * lip;
        }
      } else if (x > 3.72 && height < 3.) {
        float seat = smoothstep(.65,.95,c.g/max(c.r,.001)) * (1. - smoothstep(.88,1.27,c.b/max(c.g,.001)));
        float timber = 1. - smoothstep(1.1,1.4,height);
        lit *= mix(mix(1.,weave,timber),1.22,seat);
      }
    }
    outgoingLight = lit;
    #include <opaque_fragment>`)
}
