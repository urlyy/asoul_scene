// 2.blend's glazed pavers. The diffuse pools are already baked. The
// four spherical sources below supply the view-dependent highlights.
function glazedPaving(shader, junction) {
  const varying = 'varying vec3 pavingPosition;\n'
  shader.vertexShader = varying + shader.vertexShader.replace(
    '#include <project_vertex>', '#include <project_vertex>\npavingPosition = (modelMatrix * vec4(transformed,1.)).xyz;')
  const reflection = /* glsl */`
      float gloss = streetLight(vec3(-.32,1.69,-26.),.59,42.,N,V,across,alpha)
                  + streetLight(vec3(-.32,2.90,-27.),.41,64.,N,V,across,alpha)
                  + streetLight(vec3(-.30,5.56,-26.),.29,40.,N,V,across,alpha)
                  + streetLight(vec3(0.,2.53,-26.),1.49,62.,N,V,across,alpha);
      float glaze = .82 + .42*(1.-smoothstep(.085,.145,V.y)) + .18*smoothstep(.25,.36,V.y);
      outgoingLight += vec3(1.,.708,.32) * (1. - .92*smoothstep(8.,25.,cameraPosition.z)) * mix(.27,1.,edge) * min(1.65,glaze*gloss)${junction ? " * (1. - apron)" : ""};`
  shader.fragmentShader = varying + /* glsl */`
    float glazeGrain(vec2 uv) {
      vec3 p = fract(uv.xyx * vec3(.119, .137, .101));
      p += dot(p, p.yzx + 19.19);
      return fract((p.x + p.y) * p.z);
    }
    float glazeNoise(vec2 p) {
      vec2 i = floor(p), t = fract(p);
      t *= t * (3. - 2. * t);
      return mix(mix(glazeGrain(i), glazeGrain(i+vec2(1.,0.)),t.x),
                 mix(glazeGrain(i+vec2(0.,1.)), glazeGrain(i+1.),t.x),t.y);
    }

    float streetLight(vec3 lamp, float radius, float power, vec3 N, vec3 V, vec3 across, float alpha) {
      vec3 delta = lamp - pavingPosition;
      float d = length(delta);
      vec3 L = delta / d;
      float nl = dot(N,L);
      if (nl <= 0.) return 0.;
      vec3 H = normalize(L+V);
      float nh = max(0.,dot(N,H));
      float nv = max(.005,dot(N,V));
      float vh = max(.005,dot(V,H));

      // GGX in the local plane of incidence. The lamp's angular radius
      // broadens the half-vector distribution differently at grazing angles.
      vec2 size = (.43 * radius/d) * vec2(1.,1./vh);
      vec2 a2 = alpha * alpha + size * size;
      vec2 h = vec2(dot(H,cross(across,N)), dot(H,across));
      float r2 = nh*nh + dot(h,h/a2);
      float D = 1. / (3.141593 * sqrt(a2.x*a2.y) * r2*r2);
      float F = .021 + .979 * pow(1. - clamp(vh,0.,1.),5.);
      float visibility = .5 * nl / (nl*length(vec2(nv,alpha)) + nv*length(vec2(nl,alpha)));
      return power * D * F * visibility / (12.56637 * d*d);
    }
  ` + shader.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
    vec3 N = normalize(cross(dFdx(pavingPosition),dFdy(pavingPosition)));
    vec3 V = normalize(cameraPosition-pavingPosition);
    vec2 uv = pavingPosition.xz;
    float rough = .19 + .09 * (glazeNoise(uv*4.5)-.5);
    float filterWidth = length(fwidth(uv)*53.);
    float fine = (glazeNoise(uv*53.) - .5) / (1.+filterWidth);
    float alpha = rough * rough + .013 + .038 * fine;
    // The far view sees many of the old bevels in one pixel. Integrate
    // their response before evaluating the key, leaving the entry view
    // and all close interior views exactly as authored.
    float remote = smoothstep(8.,27.,cameraPosition.z) * smoothstep(.45,.96, 1.-V.y);
    float bevel = smoothstep(.2,8.1,cameraPosition.z) * smoothstep(.48,.894,1.-V.y);
    float transition = 1. - smoothstep(8.,12.,uv.y);
    remote *= transition;
    bevel *= transition;
    if (bevel > 0. && abs(uv.x)<3.80) {
      vec2 pattern = uv * vec2(.841,.704);
      float leaves = .65*glazeNoise(pattern) + .35*glazeNoise(pattern*2.561);
      float shadows = .46 + .54*smoothstep(.31,.72,leaves + .25*sin(.53*uv.y+1.18*uv.x));
      vec3 ambient = vec3(.176,.16,.166)*shadows;
      float glow = exp(-pow(abs(uv.x/.644),2.) - pow(abs((uv.y+13.)/9.),2.));
      outgoingLight = mix(outgoingLight, ambient + .23*outgoingLight +
        vec3(.255,.171,.086)*glow, .914*remote);
      // The long reflection runs across individual tiles, even at the
      // shallow angle from the island. Fade the grout below pixel size.
      float tiles = uv.y * 3.13;
      float dy = max(.001, filterWidth / 17.);
      float edgeDistance = .5-abs(fract(tiles)-.5);
      float strip = mix(smoothstep(.015,.08+.09*dy,edgeDistance),
                        .84,smoothstep(.12,.86,dy));
      vec2 glintPos = (uv - vec2(-.20,-13.35))/vec2(.726,4.68);
      float pool = exp(-dot(glintPos,glintPos));
      vec2 cell = uv*vec2(4.1,3.13);
      vec2 sub = .5-abs(fract(cell)-.5);
      float glint = mix(1.,.59+1.46*glazeGrain(floor(cell)),
                         smoothstep(.0,.15,min(sub.x,sub.y))*(1.-smoothstep(.27,1.,dy)));
      outgoingLight += vec3(1.24,.872,.481)*pool*strip*glint*remote;
      N = normalize(mix(N,vec3(0.,1.,0.),bevel));
      fine *= 1.-bevel;
      alpha = mix(alpha,.094+.037*remote,bevel);
    }
    if (N.y > .75 && dot(N,V) > 0.) {
      // The narrow rounded bevels occupy a fraction of one pixel from
      // street level. Reduce their peak to avoid bright, broken lines.
      float edge = smoothstep(.81,.99,N.y);
      N = normalize(N + .03 * vec3(fine,0.,fine));
      vec3 tangent = cross(N,V);
      vec3 across = dot(tangent,tangent) > 1e-7 ? normalize(tangent) : vec3(1.,0.,0.);
      ${junction ? /* glsl */`
      // Daylight across the outer crossing. Filter the highlights over
      // the grout so they remain continuous as the camera moves.
      vec2 tile = uv.y > 23. ? vec2(dot(uv,vec2(.7071,-.7071)),dot(uv,vec2(.7071))) : uv;
      float polish = .62 + .32 * glazeNoise(tile * 7.14) + .60 * fine;
      vec2 joints = (tile + vec2(11.702619,-11.702619)) / vec2(.1394,.17068);
      vec2 footprint = fwidth(joints);
      if (uv.y > 23.) {
        vec3 sun = normalize(vec3(.983,.182,-.073));
        vec3 H = normalize(sun + V);
        float glint = pow(max(0.,dot(N,H)),48.);
        vec2 q = .5-abs(fract(joints)-.5);
        vec2 seam = smoothstep(vec2(.024),vec2(.104)+footprint*.34,q);
        float mask = seam.x*seam.y*(.48+1.52*glazeGrain(floor(joints)));
        float enamel = mix(mask,.782,smoothstep(.13,.69,max(footprint.x,footprint.y)));
        outgoingLight += vec3(1.,.79,.48) * glint * glint * polish * enamel * (.467+.34*fine);
      } else {
        float apron = smoothstep(8.,17.,uv.y);
        float sun = smoothstep(9.,14.,uv.y);
        float gap = .57 + .23*glazeNoise(uv*1.84) + .16*glazeNoise(uv*7.12);
        float mottling = .23 + .77*smoothstep(.43,.89,gap-.24*sin(.966*uv.x+1.044*uv.y));
        outgoingLight *= 1. + sun * (mottling - .19);
        outgoingLight += vec3(.13,.117,.109) * sun * mottling;
        // Let the warm reflection taper across the join with the baked lane.
        ${reflection}
        float sky = pow(1. - clamp(dot(V,N),0.,1.),4.);
        float gleam = streetLight(vec3(.32,4.37,42.),1.6,44.,N,V,across,alpha+.018);
        outgoingLight += apron * polish * (vec3(.06,.069,.093)*sky +
                            vec3(1.,.84,.69) * min(.34,.68*gleam));
      }
      ` : /* glsl */`
      ${reflection}
      // The bake misses some indirect warm fill under the 5.1 m disk.
      vec2 pool = (uv - vec2(0.,-27.5)) / 2.55;
      outgoingLight += vec3(.073,.05,.025) * exp(-dot(pool,pool));`}
    }
    #include <opaque_fragment>`)
}

// The cherry sprays already carry their illumination in the Blender
// object colours. Only the hedges need the extra ground bounce.
function hedgeFill(shader) {
  const varying = 'centroid varying vec3 streetFill;\n'
  shader.vertexShader = varying + shader.vertexShader.replace('#include <project_vertex>', /* glsl */`
    #include <project_vertex>
    vec3 p = (modelMatrix * instanceMatrix * vec4(transformed,1.)).xyz;
    float pool = smoothstep(8.,27.,-p.z);
    streetFill = mix(vec3(.268,.285,.25),vec3(.57,.43,.32),pool)
               * (.68 + .52 * smoothstep(.16,.73,p.y));
  `)
  shader.fragmentShader = varying + shader.fragmentShader.replace('#include <color_fragment>', `
    #include <color_fragment>
    diffuseColor.rgb *= streetFill;
  `)
}

// The carried normals on the painted vehicles and round metalwork are
// split at the trim. The walls already have ambient visibility baked into
// the vertex colours and only receive a small view-dependent glass return.
function shopFinish(shader, surface) {
  const body = surface.startsWith('paint.') && surface !== 'paint.metal'
  const brushed = surface === 'paint.metal'
  const varying = 'centroid varying vec3 streetPoint;\n' +
    (body || brushed ? 'centroid varying vec3 streetNormal;\n' : '')
  shader.vertexShader = varying + shader.vertexShader.replace('#include <project_vertex>', `
    #include <project_vertex>
    streetPoint = (modelMatrix * vec4(transformed,1.)).xyz;
    ${body || brushed ? 'streetNormal = mat3(modelMatrix)*normal;' : ''}`)
  shader.fragmentShader = varying + /* glsl */`
    float sampleStreet(vec2 x) {
      vec3 h = fract(x.xyx * vec3(.1023,.1199,.1193));
      h += dot(h,h.yzx + 31.32);
      return fract((h.x+h.y)*h.z);
    }
    float noiseStreet(vec2 x) {
      vec2 i = floor(x);
      vec2 w = fract(x);
      w = w*w*(3. - 2.*w);
      return mix(mix(sampleStreet(i),sampleStreet(i+vec2(1.,0.)),w.x),
                 mix(sampleStreet(i+vec2(0.,1.)),sampleStreet(i+vec2(1.)),w.x),w.y);
    }
  ` + shader.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
    vec3 p = streetPoint;
    vec3 V = normalize(cameraPosition - p);
    vec3 N = normalize(${body || brushed ? 'streetNormal' : 'cross(dFdx(p),dFdy(p))'});
    if (dot(N,V) < 0.) N = -N;
    vec3 r = reflect(-V,N);
    float z = p.y / 1.36;
    // Coordinates stay on the surface and fade before the pixel
    // footprint exceeds a grain. No screen-space noise when strafing.
    vec2 wall = vec2(p.x-.87*p.z, p.y+.18*p.z+.22*p.x);
    float scale = length(fwidth(wall));
    float grain = .5 + (noiseStreet(wall*12.)-.5)*(1.-smoothstep(.023,.086,scale));
    vec3 rgb = outgoingLight;
    ${body ? /* glsl */`
      // The sill, glass and wheel wells meet different parts of the sky.
      float isGlass = smoothstep(.004,.032,rgb.b-rgb.r) * smoothstep(.66,.81,z);
      float silver = smoothstep(.02,.12,rgb.g) * (1. - isGlass);
      float coat = smoothstep(.027,.131,rgb.r) * (1. - isGlass);
      float rim = pow(max(0.,1. - dot(N,V)),3.);
      float skyline = smoothstep(-.14,.38,r.y+.031*grain);
      vec3 sky = mix(vec3(.024,.016,.029),vec3(.142,.198,.251),skyline);
      outgoingLight = rgb * (.78 + .33*skyline) + sky*(.087 + .43*rim) * (silver+.33*isGlass);
      outgoingLight += isGlass * vec3(.009,.013,.022) * (.48 + .53*sin(.64*p.x + 2.*r.z));
      float panel = exp(-pow(abs(z-.769)/.059,2.));
      float key = pow(max(0.,dot(r,normalize(vec3(.49,.32,-.81)))),74.);
      float windshield = isGlass * smoothstep(.65,.83,z);
      outgoingLight *= mix(vec3(1.),vec3(.89,.86,.82),windshield);
      // Dark rubber and arch liners do not carry the lacquer highlight.
      float lacquer = smoothstep(.008,.042,max(rgb.r,rgb.g));
      float sheen = .019*panel*coat + .027*panel*silver + .142*key*lacquer;
      outgoingLight *= 1. + .108*(grain-.5) + .087*(noiseStreet(wall*2.)-.5);
      float shoulder = smoothstep(.39,.73,rgb.g) * smoothstep(.55,.68,z) * (1.-smoothstep(.743,.814,z));
      sheen += shoulder * (.16+.25*skyline);
      outgoingLight += vec3(1.,.89,.71)*sheen * (.735+.265*grain);
      // The oblique light above the shop catches a much smaller part of
      // each fender than the broad sky reflection. Follow the body curvature.
      ${surface === 'paint.gold' || surface === 'paint.pewter' ? /* glsl */`
        vec3 focus = ${surface === 'paint.gold' ? 'vec3(25.61,1.019,38.98)' : 'vec3(16.54,1.016,31.44)'};
        vec3 d = (p-focus)/vec3(.41,.126,.39);
        float softBox = exp(-dot(d,d)) * smoothstep(.09,.34,rgb.r);
        outgoingLight += vec3(1.18,1.01,.8)*softBox*(.68+.32*max(0.,dot(N,V)));
      ` : ''}
      // Roll off the hood reflections before bloom so the lacquer keeps its colour.
      vec3 excess = max(outgoingLight - .59,vec3(0.));
      outgoingLight = min(outgoingLight,vec3(.59)) + .365*(1. - exp(-excess/.365));
    ` : brushed ? /* glsl */`
      float pearl = pow(max(0.,dot(r,normalize(vec3(-.25,.72,-.67)))),23.);
      float sky = pow(max(0.,r.y),3.);
      float paint = smoothstep(.006,.047,rgb.g);
      outgoingLight = rgb*(.91+.31*max(.0,N.y)) +
        vec3(1.,.82,.67)*(.12*sky+.69*pearl)*(.08+.74*paint);
      outgoingLight += vec3(.29,.27,.29) * sky * smoothstep(.19,.56,z) * (1.-smoothstep(.7,.78,z));
      vec3 varnish = vec3(.012,.009,.006) * (1.-paint);
      outgoingLight += varnish * (1.-smoothstep(.14,.79,max(0.,dot(N,V))));
      if (rgb.g > .54 && rgb.r < .18) outgoingLight *= 1.51;
      if (rgb.b > .87 && rgb.r < .2 && rgb.g > .38) outgoingLight = vec3(.144,.468,1.1);
    ` : /* glsl */`
      float dull = clamp((.35-rgb.r)*4.,0.,1.);
      float glass = smoothstep(.006,.045,rgb.b-rgb.r) * smoothstep(.018,.054,rgb.b) * dull * (1.-smoothstep(.094,.149,rgb.b));
      vec2 uv = wall;
      float cloud = noiseStreet(uv*vec2(.37,.85)+r.xy*1.53);
      float pores = (noiseStreet(uv*58.)-.5)*(1.-smoothstep(.005,.022,scale));
      float mineral = (noiseStreet(uv*3.91)-.5)*(1.-smoothstep(.066,.24,scale));
      float patina = noiseStreet(uv*vec2(.95,.43))-.5;
      float diffuse = .981 + (.111*(grain-.5) + .163*pores + .076*mineral +
                                     .089*patina)*(1.-.55*glass);
      float nv = clamp(dot(N,V),0.,1.);
      float gleam = smoothstep(.04,.48,r.y+.19*cloud);
      outgoingLight *= mix(1.,diffuse,dull);
      outgoingLight += glass * (.097 + .31*pow(1.-nv,3.)) *
        mix(vec3(.001,.004,.018),vec3(.13,.18,.23),gleam)*(.47+.67*cloud);
      float mint = smoothstep(.41,.74,rgb.g) * (1.-smoothstep(.09,.31,rgb.r));
      outgoingLight += vec3(.02,.27,.17) * mint;
      float window = smoothstep(.27,.58,rgb.r)*smoothstep(.073,.184,rgb.r-rgb.g);
      outgoingLight += vec3(.62,.29,.127) * window * smoothstep(4.,7.,z);
      // Enamel highlights are now authored per panel, never on red
      // brickwork, nearby posters or unrelated walls at the same height.
    `}
    #include <opaque_fragment>`)
}

// Reproduce the linear Mist pass in the original camera compositor.
// Compute distance per fragment so the long facades and ground stay smooth.
function mist(shader, leaf) {
  const varying = 'centroid varying vec3 streetView;\n'
  shader.vertexShader = varying + shader.vertexShader.replace(
    '#include <project_vertex>', '#include <project_vertex>\nstreetView = mvPosition.xyz;')
  shader.fragmentShader = varying + shader.fragmentShader.replace(
    '#include <opaque_fragment>', `
      float haze = .208 * clamp((length(streetView) - 3.) / 52., 0., 1.);
      ${leaf ? 'haze *= 1. - .59*smoothstep(1.44,2.88,localPoint.y);' : ''}
      outgoingLight = mix(outgoingLight, vec3(.0999,.11954,.26225), haze);
      #include <opaque_fragment>`)
}

function surfaceFinish(shader, surface) {
  const hedge = surface.startsWith('leaf')
  const paving = surface === 'asphalt'
  const varying = 'centroid varying vec3 localPoint;\n'
  shader.vertexShader = varying + shader.vertexShader.replace('#include <project_vertex>',
    '#include <project_vertex>\nlocalPoint=(modelMatrix*vec4(transformed,1.)).xyz;')
  shader.fragmentShader = varying + shader.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
    vec3 p = localPoint;
    ${hedge ? /* glsl */`
      float low = 1.-smoothstep(1.42,2.56,p.y);
      float edge = smoothstep(.17,1.02,p.y)*low;
      float wash = smoothstep(.045,.137,outgoingLight.g);
      outgoingLight *= mix(vec3(.673,.662,.592),vec3(1.),low);
      float trimmed = (1.-smoothstep(1.66,3.62,abs(p.x-8.4))) * (1.-smoothstep(1.86,4.,abs(p.z-18.8)));
      outgoingLight *= 1. + edge*(.26+.62*wash)*vec3(1.08,.88,.24) - .312*trimmed;
    ` : paving ? /* glsl */`
      vec2 q = (p.xz-vec2(18.3,40.8))/vec2(7.92,3.29);
      float field = sin(p.x*.9+p.z) + .58*sin(p.x*1.89-p.z*2.67)
                   + .22*sin(p.z*6.18+.84*p.x);
      float warm = exp(-dot(q,q))*(.27+.73*smoothstep(-1.12,.9,field));
      outgoingLight += vec3(.103,.08,.037)*warm;
    ` : /* glsl */`
      vec3 V = normalize(cameraPosition-p);
      vec3 N = normalize(cross(dFdx(p),dFdy(p)));
      vec3 r = reflect(-V,N);
      float sky = smoothstep(-.23,.49,r.y);
      float rim = pow(1.-clamp(abs(dot(V,N)),0.,1.),3.);
      outgoingLight += vec3(.031,.038,.048)*(.12+.74*rim)*sky;
    `}
    #include <opaque_fragment>`)
}

export function setupStreet(model) {
  const seen = new Set()
  model.scene.traverse(({ material, isInstancedMesh }) => {
    if (!material || seen.has(material)) return
    seen.add(material)
    if (/^(leaf|bloom)/.test(material.userData.street)) {
      if (material.userData.street.startsWith('leaf')) {
        material.color.r *= 1.19
        material.color.g *= 1.42
        material.color.b *= .824
      }
      const cutoff = material.alphaTest
      material.onBeforeRender = renderer => {
        // Only multisampled targets resolve fractional sample coverage.
        const multisampled = (renderer.getRenderTarget()?.samples ?? 0) >= 2
        if (multisampled === material.alphaToCoverage) return
        material.alphaToCoverage = multisampled
        material.alphaTest = multisampled ? .316 : cutoff
        material.needsUpdate = true
      }
    }
    if (material.userData.street === 'horizon') {
      // Project the sky at infinity. The reference cameras reach the two
      // extremes of the junction, beyond a stationary dome's far plane.
      material.depthWrite = false
      material.onBeforeCompile = shader => {
        shader.vertexShader = shader.vertexShader.replace('#include <project_vertex>', `
          vec3 ray = normalize(transformed - vec3(0.,0.,62.));
          vec4 mvPosition = vec4(mat3(viewMatrix) * ray * 410., 1.);
          gl_Position = projectionMatrix * mvPosition;`)
      }
      material.customProgramCacheKey = () => 'street-sky'
      return
    }
    if (['crossing', 'lane', 'wire', 'westRib', 'westBrick', 'westEnamel'].includes(material.userData.street)) {
      material.map.anisotropy = 4
    }
    if (material.userData.wet) {
      const junction = !material.userData.surface
      material.onBeforeCompile = shader => glazedPaving(shader, junction)
      material.customProgramCacheKey = () => junction ? 'street-apron' : 'street-glaze'
    } else if (material.userData.street?.startsWith('paint')) {
      const surface = material.userData.street
      material.onBeforeCompile = shader => shopFinish(shader, surface)
      material.customProgramCacheKey = () => 'street-coat:' + surface
    } else if (material.userData.street?.startsWith('traffic')) {
      material.onBeforeCompile = shader => {
        // Limit the peak radiance of the small LED signs before bloom.
        shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `
          vec3 over = max(vec3(0.),outgoingLight-.73);
          outgoingLight = min(vec3(.73),outgoingLight)+.29*(1.-exp(-over/.29));
          #include <opaque_fragment>`)
      }
      material.customProgramCacheKey = () => 'street-led'
    } else if (/^(leaf|asphalt|westDoor|westWindow)/.test(material.userData.street)) {
      const surface = material.userData.street
      material.onBeforeCompile = shader => surfaceFinish(shader, surface)
      material.customProgramCacheKey = () => 'street-surface:' + surface
    } else if (isInstancedMesh && material.userData.shade && material.color.g > material.color.r) {
      material.onBeforeCompile = hedgeFill
      material.customProgramCacheKey = () => 'street-hedge'
    }
    const compile = material.onBeforeCompile
    const key = material.customProgramCacheKey() + ':street-mist'
    material.customProgramCacheKey = () => key
    material.onBeforeCompile = (shader, renderer) => {
      compile.call(material, shader, renderer)
      mist(shader, material.userData.street?.startsWith('leaf'))
    }
  })
}
