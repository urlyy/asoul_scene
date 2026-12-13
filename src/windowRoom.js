import { ConstantColorFactor, CustomBlending, OneFactor, ZeroFactor } from 'three'

// Reconstruct the directional part of 19.blend's lights on their receivers.
// Distances use metres in the exported room, with +Y up and +Z into the room.
const room = /* glsl */`
  float pool(vec3 d) {
    return exp(-dot(d,d));
  }
  float strip(float d) {
    return 1. / (1. + d*d*280.);
  }
  float grain(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973));
    q += dot(q, q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
  }
  float nap(vec2 uv) {
    vec2 i = floor(uv), s = smoothstep(0.,1.,fract(uv));
    return mix(mix(grain(i), grain(i+vec2(1,0)), s.x),
               mix(grain(i+vec2(0,1)), grain(i+1.), s.x), s.y) - .5;
  }
  vec3 illuminate(vec3 base, vec3 p) {
    vec2 footprint = fwidth(p.xz);
    if (p.z < 0. || p.z > 8. || p.y < -.001 || p.y > 3.43) return base;

    // Four recessed area lights, 55 mm below the plaster. The shadow
    // gap is separate from both the plaster and the painted return.
    if (p.y > 3.235) {
      vec2 edge = min(p.xz - vec2(-3.0975, .6525), vec2(2.8775, 7.7625) - p.xz);
      float rim = smoothstep(-.14,-.08,min(edge.x,edge.y));
      if (p.y > 3.42) {
        float cove = strip(edge.x) + strip(edge.y);
        vec3 bounce = min(base * 1.31 + vec3(.36,.235,.15) * cove, vec3(1.04,.93,.72));
        return mix(base,bounce,rim);
      }
      if (p.y > 3.344 && p.y < 3.361) return base + vec3(.021,.009,.005)*rim;
      return mix(base,vec3(.221,.097,.057),.68*rim);
    }

    if (p.z > 4.65) return base;
    // Warm graze from the floor light onto the six angled walnut slats.
    if (p.x > 3.035 && p.x < 3.325 && p.z > .14 && p.z < 1.464 && p.y < 2.81 && p.y > .0001) {
      vec3 ray = p - vec3(2.762,.386,.875);
      float wash = pool(ray/vec3(.53,.41,.44));
      float edge = 1.-smoothstep(3.04,3.15,p.x);
      float mask = mix(.16,1.,edge) * smoothstep(.0,.05,p.y);
      vec3 spill = vec3(.76,.113,.002)*wash + vec3(.017,.007,.009)*smoothstep(.59,1.59,p.y);
      float wood = nap(vec2((p.z-p.x)*241.,p.y*3.));
      return (base * vec3(1.25,1.04,.94) + spill*mask) * (1.+.13*wood);
    }
    if (p.y < .013) {
      // The original woven rug carries a warm pool beneath the champagne
      // pedestal. Keep the fine nap in world space as the camera moves.
      if (p.y > .0119 && p.x > -2.08 && p.x < 2.20 && p.z > .338 && p.z < 4.638) {
        vec2 uv = vec2(326.,440.) * p.xz;
        float detail = nap(uv)/(1. + 85. * length(footprint));
        float mottling = nap(uv * .34);
        float falloff = length((p.xz-vec2(2.087,1.24))*vec2(1.69,1.13));
        base += vec3(.060,.022,.002) * (1.-smoothstep(.21,.55,falloff));
        return base * (1.12 + 1.16*detail + .59*mottling);
      }
      vec3 d = p - vec3(2.82,.135,.63);
      vec3 e = p - vec3(-3.62,.18,2.12);
      return base + vec3(.21,.057,.002) * pool(d / vec3(.4,.35,.54))
                  + vec3(.094,.023,.001) * pool(e / vec3(.56,.35,.72));
    }

    if (p.x < -3.095 && p.x > -4.3 && p.z > 1.11 && p.z < 2.51 && p.y < 1.64) {
      // The shelf has two warm spots aimed at the glaze and lip plus a
      // short horizontal bounce for the folded linen.
      vec3 lip = p - vec3(-3.761,.918,1.798);
      if (p.y > .856 && p.y <= .9181 && p.z > 1.145 && p.x > -4.275) {
        // Reunite the large baked faces with their small edge triangles.
        float under = smoothstep(1.40,1.56,p.z) + smoothstep(-3.58,-3.41,p.x);
        float top = smoothstep(.912,.918,p.y);
        float wood = nap(vec2(p.x*3.,(p.z+p.y)*123.));
        vec3 oak = vec3(.062,.022,.008) * (1.-.42*top + .18*wood);
        float contact = pool((p-vec3(-3.955,.918,1.433))/vec3(.09,.012,.10))
                      + pool((p-vec3(-3.55,.918,1.39))/vec3(.23,.012,.21));
        vec3 shelf = mix(base,oak * (1.-.84 * contact),min(1.,under));
        return shelf + vec3(.83,.18,.007) * pool(lip / vec3(.18,.093,.123));
      }
      if (p.z > 1.15 && p.z < 1.67 && p.x < -3.32 && p.x > -4.24 && p.y > .918) {
        vec3 vase = p - vec3(-3.955,1.002,1.433);
        if (length(vase.xz) < .085 && p.y < 1.135)
          return min(vec3(1.), base * (1.44 + 1.79*pool((vase-vec3(.026,0.,.064))/vec3(.11,.11,.10))));
        if (p.y < 1.19 && p.x > -3.82) {
          float fibre = nap((p.xy+vec2(.58,.19)*p.z)*vec2(255.,320.));
          float bounce = pool((p-vec3(-3.602,1.035,1.53))/vec3(.31,.206,.19));
          return base * (1.25 + 1.24*bounce + .32*fibre);
        }
        return base * vec3(2.74,2.62,2.49) + vec3(.011,.0036,.0026);
      }
      if ((p.z < 1.146 || p.x < -4.27) && p.y > .046) {
        float bounce = pool((p - vec3(-3.62,.42,2.12))/vec3(.92,.86,1.15));
        float dark = (1.-smoothstep(.62,1.03,p.y))*(1.-smoothstep(2.3,2.5,p.z));
        vec3 walnut = base * vec3(.64,.16,.05) + vec3(.039,.005,.0002)*bounce;
        return mix(base, walnut, dark);
      }
    }

    if (p.x > 1.478 && p.x < 2.441 && p.z > .254 && p.z < 1.217 && p.y < .584) {
      // On the curved brass waist the reflection moves relative to the
      // baked gold gradient. The foot and lip have their own centres.
      vec2 centre = mix(vec2(1.912,.593),vec2(1.96,.735),smoothstep(.37,.562,p.y));
      float foot = 1.-smoothstep(.019,.094,p.y);
      centre = mix(centre,vec2(1.949,.696),foot);
      vec2 radial = p.xz-centre;
      vec2 reflected = reflect(p.xz-cameraPosition.xz,radial/max(.001,length(radial)));
      vec2 ray = vec2(2.558,.836) - p.xz;
      float alignment = dot(reflected,ray) / max(.001,length(reflected)*length(ray));
      float gleam = pow(clamp(alignment,0.,1.),13.);
      if (p.y > .561) {
        vec3 trim = vec3(.93,.414,.051)*smoothstep(.48,.494,length(radial))*gleam;
        // Soft amber bounce from the books, saucer and crystal foot.
        float contact = pool((p-vec3(2.109,.584,.624))/vec3(.17,.012,.13))
                      + pool((p-vec3(1.68,.584,.58))/vec3(.087,.013,.063))
                      + pool((p-vec3(1.763,.584,.415))/vec3(.078,.013,.055));
        return base * (1.-.32*contact) + vec3(.082,.024,.0003)*contact + trim;
      }
      vec3 plinth = base + vec3(.27,.09,.017)*pool((p-vec3(1.89,.019,.993))/vec3(.19,.06,.19));
      vec3 waist = base * vec3(.83,.99,1.06) + vec3(.38,.170,.036)*gleam;
      return mix(waist,plinth,foot);
    }
    return base;
  }
`

// The frosted globes mix an upward-facing tint and a brighter core that
// tracks the eye. Use the two ramps from the original material.
const globe = /* glsl */`
  vec3 illuminate(vec3 base, vec3 p) {
    vec3 n = normalize(globeNormal);
    float f = abs(dot(n,normalize(cameraPosition-p)));
    vec3 shell = mix(vec3(.37,.186,.07),vec3(.81,.56,.107),smoothstep(0.,.56,n.y));
    shell = mix(shell,vec3(.843,.76,.368),smoothstep(.56,.98,n.y));
    vec3 lamp = mix(vec3(.388,.182,.085),vec3(.86,.595,.114),smoothstep(.02,.8,f));
    lamp = mix(lamp,vec3(.91,.695,.24),smoothstep(.80,.915,f));
    lamp = mix(lamp,vec3(1.15,1.15,1.04),smoothstep(.922,.987,f));
    return mix(shell,lamp,.15+.09*smoothstep(.39,.785,f)+.76*smoothstep(.785,.93,f));
  }
`

// The ground glass becomes opaque towards the sill. Evaluate its two
// noise bands in metres on the pane, filtering crystals below a pixel.
const frost = /* glsl */`
  float frostSeed(vec2 p) {
    vec3 q = fract(p.xyx * vec3(.1031,.103,.0973));
    q += dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z) - .5;
  }
  float frostNoise(vec2 p) {
    vec2 i = floor(p), t = fract(p);
    t = t*t*(3.-2.*t);
    return mix(mix(frostSeed(i),frostSeed(i+vec2(1.,0.)),t.x),
               mix(frostSeed(i+vec2(0.,1.)),frostSeed(i+1.),t.x),t.y);
  }
  float frostBand(vec2 p, float footprint, int count) {
    p += .42*vec2(frostNoise(p+17.3),frostNoise(p-12.8));
    float sum = 0., weight = 1.;
    for (int i = 0; i < count; i++) {
      if (footprint > 1.2) break;
      sum += weight * (1.-smoothstep(.24,1.2,footprint)) * frostNoise(p);
      footprint *= 2.;
      p *= 2.;
      weight *= .67;
    }
    return sum;
  }
  vec4 paneLight(vec2 p) {
    float stepSize = max(length(dFdx(p)),length(dFdy(p)));
    if (p.y > .84) return vec4(.011,.010,.017,.034);
    float a = frostBand(p*9.,stepSize*9.,8)*.20;
    float b = frostBand(p*92.,stepSize*92.,4)*.29;
    float s = .925*(.50 + mix(a,b,.49)) - p.y;
    float ice = .010 + .103*clamp(s/.131,0.,1.)
        + .176*clamp((s-.131)/.109,0.,1.)
        + .383*clamp((s-.240)/.075,0.,1.)
        + .244*clamp((s-.315)/.075,0.,1.)
        + .082*clamp((s-.390)/.065,0.,1.);
    vec3 amber = mix(vec3(.027,.018,.019),vec3(.145,.062,.012),clamp(p.x,0.,1.));
    vec3 lit = mix(amber,vec3(.028,.024,.041),.95*clamp((p.y-.07)/.25,0.,1.));
    float alpha = .024 + .976*ice;
    return vec4(lit * ice / alpha, alpha);
  }
`

function glass(material) {
  material.forceSinglePass = true
  material.depthWrite = false
  material.customProgramCacheKey = () => 'frosted-pane'
  material.onBeforeCompile = shader => {
    const header = 'centroid varying vec2 panePosition;\n'
    shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>', `
      #include <project_vertex>
      panePosition = (modelMatrix * vec4(transformed, 1.)).xy;`)
    shader.fragmentShader = header + frost + shader.fragmentShader.replace('#include <opaque_fragment>', `
      vec4 pane = paneLight(panePosition);
      outgoingLight = pane.rgb;
      diffuseColor.a = pane.a;
      #include <opaque_fragment>`)
  }
}

function sign(material) {
  // The LED is an additive emitter on tinted glass. The lettering must
  // coexist with the lit offices behind it, including through the gaps.
  material.forceSinglePass = true
  material.depthWrite = false
  material.blending = CustomBlending
  material.blendSrc = OneFactor
  material.blendDst = ConstantColorFactor
  material.blendColor.setRGB(.68, .74, .87)
  material.blendSrcAlpha = ZeroFactor
  material.blendDstAlpha = OneFactor
  material.color.setRGB(2.64, 2.00, 1.87)
}

export function setupWindowRoom(model) {
  model.scene.traverse(({ geometry, material }) => {
    if (!material) return
    const { surface, glow, shade } = material.userData
    const box = geometry.boundingBox
    if (shade && material.transparent && box && Math.abs(box.min.z + .012) < .0001 &&
        box.max.z === box.min.z && box.min.x < -3 && box.max.x > 3) {
      glass(material)
      return
    }
    if (material.transparent && material.map && glow === 1.35 && box?.max.z < -120) {
      sign(material)
      return
    }
    // Limit multiple layers of glass over the red drink and the tea light.
    if (shade && material.transparent && box?.min.x > 1.70 && box.max.x < 2.14 &&
        box.min.y > .66 && box.max.y < .74 && box.max.z < .65) {
      if (material.color.b > .92) {
        material.opacity = .034
        material.forceSinglePass = true
      } else {
        material.color.multiplyScalar(.26)
      }
      return
    }
    const lamp = shade && glow === 1.35
    if (!lamp && !(surface && glow === 1)) return
    if (lamp) geometry.computeVertexNormals()
    material.customProgramCacheKey = () => lamp ? 'window-globe' : 'window-room'
    material.onBeforeCompile = shader => {
      const vary = 'centroid varying vec3 roomPosition;\n' +
        (lamp ? 'centroid varying vec3 globeNormal;\n' : '')
      shader.vertexShader = vary + shader.vertexShader.replace('#include <project_vertex>',
        '#include <project_vertex>\nroomPosition = (modelMatrix * vec4(transformed,1.)).xyz;\n' +
        (lamp ? 'globeNormal = mat3(modelMatrix) * normal;' : ''))
      shader.fragmentShader = vary + (lamp ? globe : room) + shader.fragmentShader.replace(
        '#include <opaque_fragment>',
        'outgoingLight = illuminate(outgoingLight, roomPosition);\n#include <opaque_fragment>')
    }
  })
}
