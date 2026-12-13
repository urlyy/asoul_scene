// The room's surface atlas and baked vertex colours undersample the procedural
// timber and the thin drawer bevels. Re-evaluate them in the cabinet frames,
// retaining the baked light on the fittings and the indirect-light pass.
export const cabinetShader = /* glsl */`
  float grainNoise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f *= f * (3. - 2. * f);
    vec4 x = i.x + vec4(0.,1.,0.,1.);
    vec4 y = i.y + vec4(0.,0.,1.,1.);
    vec4 h = fract(x * .1031 + y * .3177);
    h = fract((h + 33.33) * h * (x * .031 + y * .07 + 3.)) - .5;
    return mix(mix(h.x,h.y,f.x), mix(h.z,h.w,f.x), f.y);
  }

  float grain(vec2 uv, float footprint) {
    // Local axes in metres, matching the long and short axes of the
    // Blender grain. Fade the fine fibres first as they go subpixel.
    vec2 q = uv * vec2(18.,249.);
    q.y += 1.3 * grainNoise(q * vec2(.34,.06));
    vec3 band = 1. - smoothstep(.35,1.7, vec3(.5,1.,2.) * footprint * 249.);
    return 1. + dot(band, vec3(.11 * grainNoise(q*.5),
                                .21 * grainNoise(q),
                                .13 * grainNoise(q*2.)));
  }

  // Small brass details reflect the warm overhead light. Derive normals
  // from the geometry so the glint moves when the camera goes around it.
  vec3 brassPull(vec3 light, vec3 point, vec3 n) {
    vec3 v = normalize(cameraPosition-point);
    vec3 h = normalize(v + normalize(vec3(.6,.85,.65)));
    float glint = pow(max(0.,dot(n,h)),38.);
    return light * (.57+.32*n.y) + vec3(.51,.29,.115) * glint;
  }

  vec3 cabinetWood(vec3 light, vec3 point) {
    vec3 dx = dFdx(point), dy = dFdy(point);
    if (point.x > -2.12 || point.y > 1.5 || point.y < .003) return light;
    float footprint = abs(dx.y) + abs(dy.y);
    vec3 n = normalize(cross(dx,dy));

    // Bow-front maple television stand. The curved drawer fronts stop
    // short of the brass bails and the dark enamel side panels.
    vec3 p = point - vec3(-2.551575,0.,-.359035);
    const mat2 local = mat2(.6822,.73115,-.73115,.6822);
    p.xz = local * p.xz;
    float x = abs(p.x);
    if (x < .345 && p.y < .846 && p.z > -.213 && p.z < .26) {
      vec2 localDx = local * dx.xz;
      vec2 localDy = local * dy.xz;
      vec2 uv = p.xz + .018 * p.y;
      float upright = grain(vec2(p.y,uv.x+.7*uv.y),
                            abs(localDx.x+.7*localDx.y)+abs(localDy.x+.7*localDy.y));
      if (p.y < .4225) {
        if (x < .188 || abs(p.z) < .075 || p.y < .016) return light;
        return light * (1.+1.35*(upright-1.));
      }
      if (p.z < -.190) return light;
      float shade = smoothstep(-.14,.196,p.x) * (1. - smoothstep(.52,.75,p.y));
      vec3 maple = vec3(.484,.137,.051) * (1. - .115*p.x)
                  * mix(vec3(1.),vec3(.29,.24,.29),shade);
      float horizontal = 1. + 1.33 * (grain(p.xy,footprint) - 1.);
      if (p.y > .446 && p.y < .8215 && x > .3005) {
        if (p.z < .1738) return light * vec3(.38,.45,.67);
        return maple * upright * (.85 - .2*smoothstep(.318,.326,x))
             * (.45 + .55*smoothstep(.301,.306,x)) * (.78+.22*(local*n.xz).y);
      }
      float y = p.y - (p.y < .637 ? .542 : .731);
      float front = p.z + .24444*p.x*p.x;
      if (front > .21625 && abs(y)<.042 && x<.085) return brassPull(light,point,n);
      if (p.y <= .446 || p.y >= .8215) {
        // Thin stepped lips top and bottom. Keep the existing contact
        // shadows on the horizontal surfaces under the television.
        if (abs(n.y) > .9) {
          if (n.y > 0. && p.y < .447 && p.z > .175)
            return maple * horizontal * (.33 + .48*smoothstep(.214,.237,front));
          return light * horizontal;
        }
        vec3 trim = maple * (.75 + .27*n.y) * grain(vec2(p.x+p.z,p.y),footprint);
        trim *= .54 + .46*smoothstep(.21,.234,front);
        return mix(trim, light, .20);
      }
      if (abs(p.y-.637) <= .0061 && front > .211)
        return maple * horizontal * (.40 + .75*smoothstep(.631,.643,p.y));
      if (front < .193 || front > .2163 || x > .3001 || abs(y) > .0921) return light;
      float edge = min(.30-x, .092-abs(y));
      vec2 mount = vec2(x-.068,y);
      float pull = y + .018 + .022 * (1. - pow(min(x/.068,1.),2.));
      float occlusion = (1. - .80*exp(-max(0.,edge)*245.)) *
                        (1. - .28*exp(-pull*pull*3100.) * (1.-smoothstep(.05,.089,x))) *
                        (1. - .6*exp(-dot(mount,mount)*2350.));
      return maple * occlusion * horizontal;
    }

    // Walnut chest. Four long drawers and a split top row share one
    // frame. The sloping moulding, recessed centre and the pull sockets
    // use different amounts of occlusion.
    float u = point.x + 2.782;
    if (abs(u) < .563 && abs(u) > .547 && point.y > .118 && point.y < 1.447 &&
        point.z < -2.002 && point.z > -2.522) {
      // Stiles on the sides of the chest run perpendicular to the fronts.
      float panel = smoothstep(.552,.562,abs(u));
      float vertical = grain(point.yz,abs(dx.z)+abs(dy.z));
      vec3 timber = vec3(.038,.0054,.0031) * mix(vertical,grain(point.zy,footprint),panel);
      return mix(light,timber,.65);
    }
    if (abs(u) < .508 && point.y > .156 && point.y < 1.435 &&
        point.z >= -1.994 && point.z < -1.962) {
      if (point.z > -1.9855 && abs(abs(u)-.241) < .0161) return brassPull(light,point,n);
      bool split = point.y > 1.236;
      float v = point.y - (split ? 1.337 : .285 + .271*floor((point.y-.285)/.271+.5));
      float edge = min(split ? .238-abs(abs(u)-.241) : .4795-abs(u),
                       (split ? .097 : .1285)-abs(v));
      if (edge < 0. || (abs(point.z+1.9915)<.0001 && edge < .0125))
        return mix(light,vec3(.041,.0065,.004),.76);
      vec2 pull = vec2(abs(u)-.241,v);
      float shade = 1. + dot(n.xy,vec2(.68,.69));
      shade *= 1. - .41*exp(-edge*115.);
      shade *= 1. - .18*exp(-abs(edge-.042)*100.);
      shade *= 1. - .52*exp(-dot(pull,pull)*2000.);
      vec3 walnut = vec3(.051,.0076,.0045) * (.9+.1*smoothstep(.63,.98,point.y)+.18*u);
      walnut += vec3(.015,.006,.004) * smoothstep(-.14,.46,u) * smoothstep(.69,1.43,point.y);
      return walnut * shade * mix(1.,grain(point.xy,footprint),.76);
    }
    return light;
  }
`
