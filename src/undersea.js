import {
  BackSide, BufferGeometry, Float32BufferAttribute, InstancedMesh, Mesh,
  LatheGeometry, LinearMipmapLinearFilter, MeshStandardMaterial, Object3D, PlaneGeometry,
  Points, PointsMaterial, ShaderMaterial, SphereGeometry, SRGBColorSpace, Vector2, WebGLRenderTarget,
} from 'three'

// Coordinates are in metres. Evaluate the water column between the camera
// and each surface, so a shaft of light can pass behind the vegetation.
const seawater = /* glsl */ `
  uniform float seaTime;
  varying vec3 seaPoint;
  #ifdef SEA_Turtle
    varying float paleSkin;
  #endif
  float mottling(vec2 p) {
    float t = seaTime * .37;
    p += .71 * sin(p.yx * .89 + t);
    vec2 a = p * vec2(1.9, 1.42);
    float b = sin(a.x + t + sin(a.y)) + cos(a.y * 1.65 - t + cos(a.x));
    float v = abs(b + .54 * sin(3.1 * p.x + 2.37 * p.y + t));
    return .04 * b + .116 * exp(-v*v*19.);
  }
  // Oblique skylight through the broken gallery. Use the same cross section
  // for scattering in the water and light arriving at a surface.
  vec2 galleryBeam(vec3 p) {
    vec2 q = mat2(.66913,-.74314,.74314,.66913)*p.xz + vec2(.92,6.52);
    return q + vec2(-.115,.415)*p.y + .063*sin(.41*seaTime+p.y*.85+q.yx*1.3);
  }
  vec3 water(vec3 ray, float depth) {
    float y = clamp(.43 + .93 * ray.y + .039 * cameraPosition.y, 0., 1.);
    vec3 haze = mix(vec3(.022,.098,.318), vec3(.105,.329,.666), y);
    // Integrate a small number of broad, nearly vertical bands. Anchor the
    // sampling interval in the water, including when the endpoint is the sky.
    vec3 p = cameraPosition;
    vec3 stepRay = ray * min(depth, 24.) * .125;
    float beams = 0.;
    for (int i=0; i<8; i++) {
      p += stepRay;
      vec2 q = p.xz + p.y * vec2(.114,-.076);
      float u = q.x + .32 * q.y + .18 * sin(q.y * .74 + seaTime * .18);
      float v = q.y - .23 * q.x + .09 * seaTime;
      beams += pow(.5+.5*sin(u*2.72+.52*sin(u*5.2)+.42*cos(v)), 5.)
             + .62*pow(.5+.5*sin(v*1.73-.5*cos(2.*u)), 6.);
    }
    vec3 volume = haze + vec3(.009,.015,.023) * beams * (.6 + y);
    vec2 crossRay = mat2(.66913,-.74314,.74314,.66913)*ray.xz + vec2(-.115,.415)*ray.y;
    float nearest = -dot(galleryBeam(cameraPosition),crossRay)/max(.0001,dot(crossRay,crossRay));
    vec2 lightPath = galleryBeam(cameraPosition+ray*clamp(nearest,0.,depth));
    volume += vec3(.085,.155,.163)*exp(-dot(lightPath,lightPath)*1.98)
            * smoothstep(.0,1.62,depth)*(.83+.17*cos(8.*lightPath.x+.22*seaTime));
    vec2 flow = cameraPosition.xz + ray.xz*14. + ray.y*vec2(.52,.85);
    float shafts = sin(3.2*flow.x+flow.y+.53*sin(4.3*flow.y)) + .62*sin(5.4*flow.x+.153*seaTime);
    float veil = .5+.5*sin(1.94*flow.x+.68*flow.y+.37*sin(flow.y)+.10*seaTime);
    volume += vec3(.008,.012,.014)*shafts+vec3(.027,.036,.041)*pow(veil,3.);
    return mix(volume, vec3(.097,.326,.768),.28)+vec3(.008,.018,.029)*smoothstep(5.,19.,depth);
  }
`

const surface = /* glsl */ `
  vec3 path = seaPoint - cameraPosition;
  float depth = max(.001, length(path));
  vec3 ray = path/depth;
  vec3 mist = water(ray, depth);
  vec3 N = inverseTransformDirection(normal, viewMatrix);
  float upLight = dot(N, normalize(vec3(-.45,1.,.39)));
  float edge = pow(1.-clamp(dot(-ray,N),0.,1.),3.);
  float shine = mottling(seaPoint.xz*2.33 + seaPoint.y*.64);
  vec3 tint = diffuseColor.rgb;
  vec2 beam = galleryBeam(seaPoint);
  float sun = exp(-dot(beam,beam)*1.41);
  float scatter = exp(-dot(beam,beam)*.31);
  float incident = smoothstep(-.13,.96,dot(N,normalize(vec3(.4,1.,-.25))));
  vec3 shaded = tint*(.71+.43*upLight+.075*edge) + vec3(.06,.36,.55)*shine*tint;
  float density = smoothstep(7.6,26.,depth);
  #ifdef SEA_Sand
    float shelf = smoothstep(.04,.55,-seaPoint.y);
    vec2 sand = seaPoint.xz;
    float pool = mottling(sand*.86 + .31*sin(sand.yx*2.2));
    float focus = smoothstep(.59,.995,sin(3.5*sand.x+2.8*sand.y+sin(sand.y*3.8)+seaTime*.27));
    vec2 swell = sand + .23*sin(sand.yx*2.94+.27*seaTime) + .11*cos(sand*4.23-sand.yx);
    float lace = pow(max(0.,1.-abs(sin(5.3*swell.y+sin(swell.x*3.4)+.21*seaTime)
                      +.89*cos(5.2*swell.x-1.54*swell.y))),2.);
    float poolEdge = 1.-smoothstep(-3.7,0.,sand.x);
    shaded = tint * (1.003 + .25*shine + .61*pool + .027*focus + (.028+.075*poolEdge)*lace)
             * mix(vec3(1.),vec3(.18,.31,.53),shelf);
    shaded += vec3(.026,.053,.055)*smoothstep(.3,.56,tint.b-tint.r)*smoothstep(-3.,4.,sand.x);
    shaded *= vec3(1.,.987,.983);
    shaded += (vec3(.043,.175,.115)*scatter+vec3(.031,.14,.104)*sun)
            * incident*(1.+.72*shine+1.4*lace);
    vec2 bounce = (beam-vec2(.035,2.36))*vec2(.62,.64);
    shaded += vec3(.064,.084,.057)*exp(-dot(bounce,bounce))*(.87+.61*lace+pool);
  #endif
  #ifdef SEA_Guardian
    vec3 local = vec3(dot(seaPoint.xz,vec2(.66913,.74314)),seaPoint.y-.21,
                      6.95-dot(seaPoint.xz,vec2(.74314,-.66913)));
    vec2 chin = vec2(local.x*5.5,(local.y-1.371)*6.25);
    float shadow = exp(-dot(chin,chin))*smoothstep(.08,.205,local.z);
    float facing = clamp(dot(N,-ray),0.,1.);
    float softbox = pow(max(0.,dot(N,normalize(vec3(.32,1.,.7)-ray))),19.);
    float fill = dot(N,normalize(vec3(-.18,1.,.275)));
    vec3 bounce = mix(vec3(.28,.345,.495),vec3(.96,.978,1.02),smoothstep(-.68,.79,fill));
    shaded = tint*(bounce+.052*facing+.045*shine);
    shaded *= (1.-.48*shadow)*(.76+.24*smoothstep(.0,.18,local.y));
    shaded += (.093*softbox+.044*edge)*vec3(.68,.88,1.);
    vec3 over = max(shaded-.88,vec3(0.));
    shaded = min(shaded,vec3(.88))+.113*(1.-exp(-over*9.));
  #endif
  #ifdef SEA_Gilt
    vec3 refl = reflect(ray,N);
    float strip = pow(max(.0,1.-abs(refl.y-.38)),11.);
    float pin = pow(max(.0,dot(refl,normalize(vec3(-.6,.83,.4)))),32.);
    shaded = tint*(.35+.43*smoothstep(-.23,.46,refl.y)+.22*upLight)
           + vec3(1.,.825,.57)*(.36*strip+.72*pin) + edge*vec3(.27,.23,.19);
  #endif
  #if defined(SEA_Fish) || defined(SEA_Turtle)
    float glint = pow(max(0.,dot(N,normalize(vec3(-.25,.93,.41)-ray))),32.);
    float facing = clamp(dot(N,-ray),0.,1.);
    vec3 iridescence = vec3(.48,.83,1.)*(.075*edge+.145*glint);
    #ifdef SEA_Turtle
      tint=mix(tint,vec3(.65,.79,.81),paleSkin);
    #endif
    shaded = tint*(.63+.47*upLight+.13*facing+.46*shine) + iridescence;
    #ifdef SEA_Turtle
      shaded *= vec3(.72,.932,1.16)*(.85+.15*smoothstep(-.4,.43,upLight));
      density *= .71;
    #endif
  #endif
  #ifdef SEA_Alabaster
    // Broad skylight on the outward side, with fill from the lagoon.
    vec3 key = normalize(vec3(.99*tanh(.57*seaPoint.x),.24,.37));
    float daylight = smoothstep(-.61,.91,dot(N,key));
    vec3 fill = mix(vec3(.422,.48,.608),vec3(.982,1.019,1.055),daylight);
    float sheen = pow(max(0.,dot(N,normalize(key-ray))),14.);
    shaded = tint*(fill+.042*shine+.119*N.y)+.029*sheen*vec3(.69,.87,1.);
    shaded *= .91+.09*smoothstep(.25,.92,seaPoint.y);
  #endif
  #ifdef SEA_Bronze
    vec3 R = reflect(ray,N);
    float band = pow(max(0.,1.-abs(R.y-.59)),6.);
    float flare = pow(max(0.,dot(R,normalize(vec3(-.42,.79,.49)))),46.);
    float stripe = pow(max(0.,dot(R.xz/max(.001,length(R.xz)),vec2(.28,.96))),27.);
    float env = .24+.36*smoothstep(-.55,.55,R.y)+.18*upLight;
    shaded = tint*env+vec3(1.,.9,.83)*(.69*band*(.119+stripe)+.95*flare+.053*stripe);
    shaded += vec3(.027,.025,.034)*edge+vec3(.009,.008,.022);
  #endif
  #ifdef SEA_Porcelain
    float wash = .5+.5*sin(seaPoint.x*2.34+seaPoint.z*2.9+.49);
    float bounce = .79+.074*N.x+.31*N.y+.248*wash;
    vec3 under = mix(vec3(.62,.68,.94),vec3(.96,.986,1.045),smoothstep(-1.,-.2,N.y));
    shaded = tint*under*(bounce+.25*shine);
    // Shade the plinth under the actual square footprint and the soffit
    // over the capital. The four arcs share the same centre and radius.
    if (abs(N.y)>.5 && seaPoint.y<2.57) {
      float a = mod(degrees(atan(seaPoint.x,-seaPoint.z))+360.,360.);
      float axis = a<32. ? 26.55 : a<48. ? 37.14 : a<64. ? 59. : a<110. ? 70. :
                   a<158. ? 149. : a<200. ? 166. : a<240. ? 233. : a<280. ? 247. :
                   a<326. ? 321.28 : 331.5;
      vec2 v = vec2(sin(radians(axis)),-cos(radians(axis)));
      vec2 foot = abs(vec2(dot(seaPoint.xz,v)-7.75,dot(seaPoint.xz,vec2(-v.y,v.x))));
      float gap = length(max(vec2(0.),foot-.244));
      shaded *= 1.-.53*exp(-gap*16.);
    }
    shaded *= .87+.13*smoothstep(0.,.29,seaPoint.y);
    shaded = min(shaded,vec3(.93,.96,1.));
    shaded += vec3(.18,.21,.193)*sun*(.31+.69*incident);
  #endif
  #ifdef SEA_Lapis
    vec2 local = mat2(.66913,-.74314,.74314,.66913)*seaPoint.xz + vec2(0.,6.95);
    vec3 strata = seaPoint*vec3(5.1,25.,4.3);
    float layer = sin(dot(strata,vec3(.71,1.,.3)) + sin(strata.z));
    float skylight = smoothstep(.05,.87,N.y);
    shaded = tint * (.84+.23*skylight+.09*upLight+.054*layer+.66*shine);
    vec2 crest = (local-vec2(-.68,.12))*vec2(2.9,3.5);
    shaded += vec3(.052,.34,.38)*exp(-dot(crest,crest))*(.35+.65*skylight)*smoothstep(.17,.34,seaPoint.y);
    float strataGlow = mottling(seaPoint.xz*4. + layer*.28);
    shaded *= .94+.34*strataGlow+.08*layer;
    shaded += vec3(.012,.033,.052)*pow(max(0.,dot(N,normalize(vec3(-.29,1.,-.51)-ray))),13.);
    shaded += (vec3(.064,.275,.32)*sun+vec3(.048,.101,.221)*scatter)
            * (.07+.93*incident)*smoothstep(.055,.34,tint.b)*(1.+1.83*strataGlow);
    // Shadows of the feet and staff, in the local plane of the stone steps.
    vec2 foot = vec2(abs(local.x)-.212,local.y-.073);
    vec2 fork = local-vec2(.525,.11);
    shaded *= 1.-.64*exp(-dot(foot,foot)*56.)-.53*exp(-dot(fork,fork)*250.);
  #endif
  #ifdef SEA_Reef
    shaded = tint*(.73+.28*upLight+.67*shine);
    shaded += vec3(.04,.17,.27)*pow(max(0.,dot(N,normalize(vec3(-.48,1.,.12)-ray))),10.);
    shaded += vec3(.071,.15,.23)*smoothstep(.68,.998,N.y);
    density += .085*(1.-density);
  #endif
  #ifdef SEA_Bamboo
    float rolled = dot(N,normalize(vec3(.54,.32,.84)));
    float through = smoothstep(.13,.96,abs(rolled));
    float tip = pow(max(0.,dot(N,normalize(vec3(-.63,.53,.13)-ray))),8.);
    shaded = tint*(.65+.29*through+.16*upLight+.31*shine);
    shaded += vec3(.036,.018,.029)*edge + vec3(.108,.061,.053)*tip;
    density += .038*(1.-density);
  #endif
  #ifdef SEA_Kelp
    float fold = pow(max(0.,dot(N,normalize(vec3(-.45,.23,.34)-ray))),5.);
    float height = smoothstep(.07,1.52,seaPoint.y);
    shaded = tint*(.66+.255*upLight+.31*shine)+vec3(.015,.027,.072)*edge;
    float band = smoothstep(.64,.99,sin(seaPoint.y*5.5+seaPoint.x*4.+seaPoint.z*2.6+.16*seaTime));
    float backlit = abs(dot(N,normalize(vec3(-.73,.32,.66))));
    shaded += vec3(.085,.72,.84)*(.89*fold+.69*band)*height;
    shaded += vec3(.099,.53,.64)*height*scatter*(.24+backlit)*(band+.42);
    shaded += vec3(.012,.033,.10);
    density += .21*(1.-density);
  #endif
  #if defined(SEA_Kelp) || defined(SEA_Bamboo) || defined(SEA_Reef)
    shaded *= .74+.26*smoothstep(-.012,.20,seaPoint.y);
  #endif
  #ifdef SEA_Shoal
    shaded = vec3(.034,.105,.203);
    density = .16+.84*smoothstep(9.,22.,depth);
  #endif
  #ifdef SEA_Distance
    density = .75+.25*smoothstep(12.,24.,depth);
  #endif
  #ifdef SEA_Horizon
    density = 1.;
  #endif
  outgoingLight = mix(max(vec3(.0),shaded),mist,density);
  outgoingLight += vec3(.031,.071,.075)*sun*smoothstep(.7,5.,depth);
`

function submerge(material, clock) {
  const kind = material.name
  material.customProgramCacheKey = () => 'undersea:' + kind
  material.onBeforeCompile = shader => {
    shader.uniforms.seaTime = clock
    shader.defines['SEA_' + kind] = 1
    shader.vertexShader = 'varying vec3 seaPoint; uniform float seaTime;\n' +
      (kind === 'Turtle' ? 'varying float paleSkin;\n' : '') +
      shader.vertexShader.replace('#include <beginnormal_vertex>', /* glsl */ `
        #include <beginnormal_vertex>
        #ifdef SEA_Turtle
          // Only the skin chart contains paddles. Rotate around the shoulders,
          // lagging the tips of the long foreflippers behind the power stroke.
          float span = abs(position.z);
          bool paddle = uv.x < .626 && uv.y < .43 && span > .153;
          paleSkin = 0.;
          if (uv.x < .626 && uv.y < .43) {
            if (paddle) {
              paleSkin = .08+.67*smoothstep(-.31,.79,-objectNormal.y);
            } else {
              paleSkin = .79-.72*smoothstep(.51,.69,position.x);
            }
          }
          float side = sign(position.z);
          float blade = smoothstep(.218,.38,span);
          float stroke = .94*sin(seaTime*2.15-.92*span)-.087;
          float angle = paddle ? -side*blade*(position.x>0. ? stroke : .21*sin(seaTime*2.15+.91)) : 0.;
          mat2 flap = mat2(cos(angle),sin(angle),-sin(angle),cos(angle));
          objectNormal.yz = flap*objectNormal.yz;
        #endif
        #ifdef SEA_Fish
          float beat = seaTime*8.1+position.x*12.;
          #ifdef USE_INSTANCING
            beat += float(gl_InstanceID)*2.173;
          #endif
          float angle = .38*smoothstep(.0,.133,-position.x)*sin(beat);
          mat2 sweep = mat2(cos(angle),sin(angle),-sin(angle),cos(angle));
          objectNormal.xz = sweep*objectNormal.xz;
        #endif
      `).replace('#include <project_vertex>', /* glsl */ `
        #if defined(SEA_Bamboo) || defined(SEA_Kelp)
          float h = max(0., position.y);
          transformed.x += .017*h*sin(seaTime*.67+position.z+h*1.36);
          transformed.z += .018*h*cos(seaTime*.72+position.x+h);
        #endif
        #ifdef SEA_Fish
          transformed.xz = sweep*transformed.xz;
          if (uv.x<.035 && position.x<.055 && abs(position.z)>.021)
            transformed.z += sign(position.z)*.009*sin(beat*.79)*smoothstep(.021,.049,abs(position.z));
        #endif
        #ifdef SEA_Turtle
          vec2 joint = vec2(-.052,.277*side);
          transformed.yz = joint+flap*(transformed.yz-joint);
        #endif
        #include <project_vertex>
        seaPoint = (modelMatrix * vec4(transformed,1.)).xyz;
        #ifdef USE_INSTANCING
          seaPoint = (modelMatrix * instanceMatrix * vec4(transformed,1.)).xyz;
        #endif
      `)
    // Transmit optical path length in the unused alpha of solid surfaces.
    shader.fragmentShader = seawater + shader.fragmentShader.replace(
      '#include <opaque_fragment>', surface + `
        #include <opaque_fragment>
        gl_FragColor.a = smoothstep(.25, 8.9, depth);
      `)
  }
}

// Soft plankton and hollow bubbles share one draw call. Diameter is a world
// length so they shrink in the distance and are occluded by the real columns.
function particles(world, clock, rand) {
  const positions = [], sizes = []
  for (let i = 0; i < 1760; i++) {
    const bubble = i < 425
    const a = bubble ? Math.floor(rand()*19)*.331 + rand()*.083 : 6.28*rand()
    const r = bubble ? 5.9+rand()*.54 : 2+rand()*14
    positions.push(Math.sin(a)*r, rand()*8, Math.cos(a)*r)
    sizes.push(bubble ? .022+.078*rand()**3 : -(.013+rand()**5*.035))
  }
  const geometry = new BufferGeometry()
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3))
  geometry.setAttribute('diameter', new Float32BufferAttribute(sizes, 1))
  const mat = new PointsMaterial({ transparent: true, depthWrite: false })
  mat.onBeforeCompile = shader => {
    shader.uniforms.seaTime = clock
    shader.vertexShader = 'uniform float seaTime; attribute float diameter; varying float drop;\n' +
      shader.vertexShader.replace('#include <begin_vertex>', /* glsl */ `
        drop = diameter;
        vec3 transformed = position;
        transformed.y = mod(position.y + seaTime*(diameter>0. ? .23+diameter : .056),8.);
        transformed.x += .134*sin(transformed.y*3.+position.z);
        transformed.z += .083*sin(position.x+seaTime*.54);
      `).replace('gl_PointSize = size;', 'gl_PointSize = abs(diameter)*projectionMatrix[1][1];')
    shader.fragmentShader = 'varying float drop;\n' + shader.fragmentShader.replace(
      '#include <opaque_fragment>', /* glsl */ `
        vec2 q = gl_PointCoord*2.-1.;
        float r = length(q);
        float glint = 1.-smoothstep(0.,.43,length(q+vec2(.41,.44)));
        float rim = 1.-smoothstep(.0,.25,abs(r-.75));
        float shine = .11+.76*pow(abs(.73*q.x+.67*q.y),2.);
        diffuseColor.a = drop>0. ? rim*shine+glint : .77*(1.-smoothstep(.0,1.,r));
        outgoingLight = vec3(.76,.98,1.);
        #include <opaque_fragment>
      `)
  }
  world.add(new Points(geometry, mat))
}

// Smaller, slender fish cruise beyond the colonnade.
function distantSchool(world, clock, rand) {
  const profile = [[0,-129],[24,-128],[18,-118],[6,-93],[5,-81],[9,-64],
    [16,-39],[21,-12],[22,9],[20,34],[14,57],[8,70],[0,79]]
  const g = new LatheGeometry(profile.map(([r,x]) => new Vector2(r*.001,x*.001)),24)
  g.rotateZ(-Math.PI/2)
  const pos = g.getAttribute('position')
  for (let i=0; i<pos.count; i++) pos.setZ(i,pos.getZ(i)*(pos.getX(i)<-.076 ? .09 : .54))
  g.computeVertexNormals()
  const mat = new MeshStandardMaterial({name:'Shoal'})
  submerge(mat, clock)
  const shoal = new InstancedMesh(g, mat, 106)
  const pose = new Object3D()
  for (let i=0; i<shoal.count; i++) {
    const u=rand()*2-1
    pose.position.set(1.95*u, (.54*rand()-.27)*(1.-u*u)+.17*u, rand()*1.8-.9)
    pose.rotation.set(.12, rand()-.5, rand()*.56-.28)
    pose.scale.setScalar(.43+rand()*.65)
    pose.updateMatrix()
    shoal.setMatrixAt(i,pose.matrix)
  }
  world.add(shoal)
  return shoal
}

// Integrate the image through moving water after resolving geometry. In
// particular a joint, its highlight and the view through a bronze opening
// follow one continuous ray field, regardless of the underlying triangles.
function createRefraction(renderer, world, clock) {
  const frame = new WebGLRenderTarget(1, 1, {
    samples: 4, resolveDepthBuffer: false, colorSpace: SRGBColorSpace,
    generateMipmaps: true, minFilter: LinearMipmapLinearFilter,
  })
  const lens = new Mesh(new PlaneGeometry(2, 2, 256, 144), new ShaderMaterial({
    depthTest: false, depthWrite: false,
    uniforms: { image: { value: frame.texture }, seaTime: clock },
    vertexShader: /* glsl */ `
      uniform float seaTime;
      uniform sampler2D image;
      varying vec2 sampleUV;
      void main() {
        gl_Position = vec4(position.xy, 0., 1.);
        vec2 focal = vec2(projectionMatrix[0][0], projectionMatrix[1][1]);
        vec2 slope = (position.xy + projectionMatrix[2].xy) / focal;
        vec3 ray = normalize(vec3(slope,-1.) * mat3(viewMatrix));
        // Sample a moving layer in world metres. A crest travels about
        // 60 pixels/s down the column in the original 1080p wide shot.
        vec3 p = cameraPosition + 5.4*ray;
        p.y += .155*seaTime;
        vec3 q = vec3(p.x,.78*p.y,p.z) + .069*sin(3.7*p.zxy + 2.1*p + .064*seaTime);
        vec3 swell = sin(4.3*q + 3.1*q.yzx - 2.6*q.zxy)
                   + .77*sin(5.1*q.yzx - 4.8*q + 2.3*q.zxy + 1.4);
        vec3 ripple = sin(9.5*q + 10.3*q.yzx - 7.8*q.zxy + .09*seaTime)
                    + .66*sin(15.6*p.zxy + 8.2*p - 11.3*p.yzx);
        vec3 fine = sin(23.1*p + 18.2*p.yzx - 19.1*p.zxy + ripple);
        // A crossing current lifts different parts of the same lintel.
        vec3 flow = swell + .285*ripple + .105*fine;
        flow.y += .64*sin(dot(q,vec3(6.6,6.2,4.1))) + .27*sin(dot(p,vec3(11.,-13.,9.)));
        vec3 bend = mat3(viewMatrix) * (flow * vec3(.00306,.00221,.00306));
        // Average the path over a small cone to prevent doubled contours
        // where a nearby flipper overlaps the more distant colonnade.
        float level = log2(float(textureSize(image,0).y)*.024);
        float path = textureLod(image, uv, level).a;
        // Grazing rays at the margins swim more than the centre. Cap
        // magnification together on both axes when the user zooms in.
        float angle = length(position.xy * vec2(.98,.68));
        float strength = .22 + smoothstep(.10,1.06,angle)*(.56+.22*smoothstep(-.3,.96,position.y));
        vec2 shift = .5 * focal * min(1.,5.6/focal.y) * (bend.xy + slope*bend.z);
        vec2 border = smoothstep(vec2(0.), vec2(.008) + 1.75*abs(shift), min(uv,1.-uv));
        sampleUV = uv + shift*border*path*strength;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D image;
      varying vec2 sampleUV;
      void main() {
        gl_FragColor = vec4(textureLod(image,sampleUV,0.).rgb,1.);
        #include <colorspace_fragment>
      }
    `,
  }))
  lens.frustumCulled = false
  return {
    render(camera) {
      const { width, height } = renderer.domElement
      frame.setSize(width, height)
      renderer.setRenderTarget(frame)
      try {
        renderer.render(world, camera)
      } finally {
        renderer.setRenderTarget(null)
      }
      renderer.render(lens, camera)
    },
    dispose() {
      lens.geometry.dispose()
      lens.material.dispose()
      frame.dispose()
    },
  }
}

export function setupUndersea(model, world, renderer) {
  const clock = { value: 0 }
  let seed = 23
  const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647
  const horizon = new Mesh(new SphereGeometry(81, 32, 16),
    new MeshStandardMaterial({ side: BackSide, name: 'Horizon' }))
  const materials = new Set([horizon.material])
  let fish, turtle
  model.scene.traverse(node => {
    if (!node.material) return
    materials.add(node.material)
    if (node.material.name === 'Fish') fish = node
    if (node.material.name === 'Turtle') turtle = node
    if (['Kelp', 'Bamboo'].includes(node.material.name)) {
      node.geometry.computeBoundingSphere()
      node.geometry.boundingSphere.radius += .32
      node.geometry.computeBoundingBox()
      node.geometry.boundingBox.expandByScalar(.32)
    }
  })
  for (const mat of materials) submerge(mat, clock)
  // Keep swimmers outside the static model's visibility cache.
  fish.removeFromParent()
  world.add(horizon, turtle)
  particles(world, clock, rand)
  const school = new InstancedMesh(fish.geometry, fish.material, 17)
  const pose = new Object3D()
  const offsets = Array.from({ length: school.count }, (_, i) =>
    [(i-8)*.052, rand()*.76-.38, (i%3-1)*.255, .72+rand()*.45])
  school.frustumCulled = false
  world.add(school)
  const farFish = distantSchool(world,clock,rand)
  let last = performance.now()
  function animate(camera, dirty) {
    if (document.hidden) return false
    const now = performance.now()
    if (!dirty && now-last < 1000/40) return false
    clock.value += Math.min(.1, (now-last)/1000)
    last = now
    const t = clock.value
    horizon.position.copy(camera.position)
    const bearing = .133 + t*.022
    farFish.position.set(14*Math.sin(bearing), 4.64+.32*Math.sin(t*.14), -14*Math.cos(bearing))
    farFish.rotation.y = -bearing
    const u = -1.32 + t*.061
    turtle.position.set(9.4*Math.sin(u), 2.18+.41*Math.cos(1.6*u), -9.4*Math.cos(u))
    turtle.rotation.set(.105+.24*Math.sin(t*.7), -u, .13*Math.sin(t*.81), 'YXZ')
    turtle.scale.setScalar(1.17)
    offsets.forEach(([angle, height, radial, size], i) => {
      const a = 1.32 + angle - t*.134 + .026*Math.sin(i+t*.74)
      const r = 5.18 + radial + .13*Math.sin(t*.83+i*.31)
      pose.position.set(r*Math.sin(a), 1.44+height+.19*Math.sin(t*1.19+i), -r*Math.cos(a))
      const turn = Math.sin(i*2.4+t*1.53)
      pose.rotation.set(0, Math.PI-a+.32*turn+.41*turn**7, .16*Math.cos(i+t*1.19))
      pose.scale.setScalar(size)
      pose.updateMatrix()
      school.setMatrixAt(i, pose.matrix)
    })
    school.instanceMatrix.needsUpdate = true
    return true
  }
  return { animate, ...createRefraction(renderer, world, clock) }
}
