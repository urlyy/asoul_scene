import { AdditiveBlending, BufferGeometry, DoubleSide, Float32BufferAttribute, RingGeometry, UnsignedByteType, Vector3 } from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'

const noise = /* glsl */ `
  float hash(vec2 p) {
    vec3 q = fract(p.xyx * vec3(.1031,.11369,.13787));
    q += dot(q, q.yzx + 19.19);
    return fract((q.x + q.y) * q.z);
  }
  float cloud(vec2 p) {
    vec2 cell = floor(p), f = fract(p);
    vec2 k = f * f * (3. - 2. * f);
    return mix(mix(hash(cell), hash(cell + vec2(1,0)), k.x),
               mix(hash(cell + vec2(0,1)), hash(cell + vec2(1,1)), k.x), k.y) - .5;
  }
`

// Share a reflection camera without covering the recessed enamel with
// a flat disc. Keep the actual heights and gaps from the GLB. Reflector
// works in local XY before the quarter turn onto the XZ plane.
function mirrorGeometry(tiles) {
  const water = new RingGeometry(6,18.75,192)
  const vertices = Array.from(water.attributes.position.array)
  const indices = Array.from(water.index.array)
  const p = new Vector3()
  for (const tile of tiles) {
    tile.updateWorldMatrix(true,false)
    const { attributes, index } = tile.geometry
    const offset = vertices.length/3
    for (let i=0;i<attributes.position.count;i++) {
      p.fromBufferAttribute(attributes.position,i).applyMatrix4(tile.matrixWorld)
      vertices.push(p.x,-p.z,p.y)
    }
    const count = index ? index.count : attributes.position.count
    for (let i=0;i<count;i++) indices.push(offset+(index ? index.getX(i) : i))
  }
  return new BufferGeometry()
    .setAttribute('position',new Float32BufferAttribute(vertices,3))
    .setIndex(indices)
}


const mirror = {
  name: 'Moon court',
  uniforms: Reflector.ReflectorShader.uniforms,
  vertexShader: /* glsl */ `
    uniform mat4 textureMatrix;
    varying vec4 mirrorCoord;
    varying vec2 court;
    #include <common>
    #include <logdepthbuf_pars_vertex>
    void main() {
      court = position.xy;
      mirrorCoord = textureMatrix * vec4(position, 1.);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      #include <logdepthbuf_vertex>
    }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse, enamel;
    uniform float phase;
    varying vec4 mirrorCoord;
    varying vec2 court;
    #include <logdepthbuf_pars_fragment>
    ${noise}
    void main() {
      #include <logdepthbuf_fragment>
      vec2 uv = mirrorCoord.xy / mirrorCoord.w;
      vec3 view = normalize(cameraPosition - vec3(court.x,0.,-court.y));
      float pond = smoothstep(5.974, 6., length(court));
      vec2 p = court * vec2(1.6, 3.6);
      float t = phase*.48;
      float detail = 1.-smoothstep(.17,.82,length(fwidth(p)));
      float h = cloud(p+vec2(t,-t))+.46*cloud(2.3*p-t)
              + .31*detail*cloud(4.7*p+vec2(-t,t));
      float v = cloud(p.yx*.92+t)+.31*cloud(p*3.8-2.*t);
      vec2 fringe = min(uv,1.-uv);
      uv += pond * vec2(.009*v,.026*h)*smoothstep(0.,.04,min(fringe.x,fringe.y));
      // Only the flower silhouettes write a low alpha to the reflection.
      // Pool ripples diffuse their fine edges into a soft pink glint.
      vec4 reflected = texture2D(tDiffuse,uv);
      vec3 image = min(reflected.rgb,vec3(1.72));
      vec3 lacquer = texture2D(enamel, court*vec2(1.,-1.)/12.+.5).rgb;
      float fresnel = pow(1.-clamp(view.y,0.,1.),4.);
      vec3 water = mix(vec3(.20,.24,.8),vec3(.26,.36,.968),fresnel)+h*.056;
      if (reflected.a<.999 && pond>0.) {
        vec3 glint = water+vec3(.32,.026,.11)*(.72+.46*h);
        image = mix(glint,image,reflected.a);
      }
      vec3 base = mix(lacquer, water, pond);
      float weight = mix(.085+.226*fresnel,.156+.314*fresnel,pond);
      if (cameraPosition.y < 0.) weight = 0.;
      vec3 rgb = mix(base,image,weight);
      if (cameraPosition.y > 0.) rgb += max(image-1.,0.)*.26;
      gl_FragColor = vec4(rgb,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
}

// Uniform cubic B-spline in time. Every strand travels outwards through
// its own fade, including across the loop. Reposition only in darkness.
function sampleMist({ paths, step }, time, out) {
  const frame = time / step
  // Keep the first half aligned with the filmed curl. During the return,
  // ease into the next orientation with zero end velocity and acceleration.
  const cycle = frame / paths[0].length
  const n = Math.floor(cycle)
  const u = Math.max(0, 2*(cycle-n)-1)
  const angle = -(n+u**3*(10-15*u+6*u*u))*Math.PI/7
  const cos = Math.cos(angle), sin = Math.sin(angle)
  const at = Math.floor(frame)
  const t = frame-at
  const weights = [(1-t)**3, 4-6*t*t+3*t**3, 1+3*t+3*t*t-3*t**3, t**3]
  const blend = (a,b,c,d,t) => b + .5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))
  let offset = 0
  for (const keys of paths) {
    const key = n => keys[(at+n+keys.length)%keys.length]
    const [a,b,c,d] = [key(-1),key(0),key(1),key(2)]
    const row = b.map((v,j) => (a[j]*weights[0]+v*weights[1]+c[j]*weights[2]+d[j]*weights[3])/6)
    if (!row[0]) {
      out[offset+6*4+3] = 0
      offset += 13*4
      continue
    }
    for (let k=2;k<12;k+=2) {
      const x = row[k], y = row[k+1]
      row[k] = cos*x-sin*y
      row[k+1] = sin*x+cos*y
    }
    for (let i=0;i<=12;i++) {
      const j = Math.min(3,Math.floor(i/3))
      const s = i/12
      for (let axis=0;axis<2;axis++) {
        const coord = k => row[2+2*Math.max(0,Math.min(4,k))+axis]
        out[offset++] = .01*blend(coord(j-1),coord(j),coord(j+1),coord(j+2),i/3-j)
      }
      out[offset++] = row[1]*.01*(1.44-.54*Math.sin(Math.PI*s))
      out[offset++] = row[0]*Math.pow(Math.sin(Math.PI*s),.72)*(.7+.3*Math.exp(-(((s-.5)/.17)**2)))
    }
  }
}

const effects = {
  sky: `
    vec3 dir = normalize(point);
    float y = dir.y;
    vec2 p = dir.xz*4.4+vec2(1.2,-3.1)*y;
    float wisp = cloud(p)+.55*cloud(2.5*p)+.25*cloud(p*5.1);
    vec3 horizon = vec3(1.,.56,.89);
    vec3 zenith = mix(vec3(.45,.19,.89),vec3(.19,.098,.55),smoothstep(.19,1.,y));
    outgoingLight = mix(horizon,zenith,smoothstep(-.06,.27,y));
    outgoingLight += vec3(.081,.14,.14)*smoothstep(-.24,.68,wisp);
  `,
  mist: `
    outgoingLight = mix(vec3(.85,.5,.87), outgoingLight, smoothstep(-5.,9.,point.y));
  `,
  moon: `
    float d = cloud(point.xy*.36)+.46*cloud(point.xy*1.7)+.2*cloud(point.xy*3.8);
    outgoingLight = vec3(.884,.886,.979)+vec3(.114,.124,.049)*d;
  `,
  vortex: `
    // Image coordinates run downwards. Sample the inverse transform so the
    // long and short strokes move clockwise by 36 degrees in 2.4 seconds.
    vec2 p = (vMapUv-.5)*2.;
    float r = length(p);
    float turn = phase*.26179939;
    float c = cos(turn), s = sin(turn);
    vec2 q = mat2(c,-s,s,c)*p;
    // Each tip brightens at a different point along its path. Vary the
    // brush edge independently of the slower light circulating in the well.
    float w = cloud(vec2(q.x*5.5+phase*.5,q.y*5.5-phase*.61));
    vec2 warp = q*(1.+.024*w)+.008*vec2(w,cloud(q*9.+phase*.48));
    vec3 painted = texture2D(map,.5+.5*warp).rgb;
    vec3 purple = vec3(.13287,.08438,.47353);
    float longArc = smoothstep(-.04,.04,q.x*q.y);
    float bell = exp(-pow(abs(1.72*sin(.77*(phase-1.92))),2.));
    float late = .53+.5*exp(-pow(abs(1.82*sin(.79*(phase-3.18))),2.));
    float shortArc = .57+.43*exp(-pow(abs(1.94*sin(.83*(phase-1.33))),2.));
    float intensity = mix(shortArc,mix(late,.52+.67*bell,smoothstep(-.16,.16,q.x)),longArc);
    intensity *= mix(mix(2.12,1.36,smoothstep(-.12,.12,q.x)),1.28,longArc);
    float tip = length(q-vec2(-.248,-.553));
    intensity += .12*w+.79*exp(-320.*tip*tip)*(.5+.5*cos(3.41*phase));
    vec3 outer = purple+(painted-purple)*intensity;
    float edge = (r-.323)/.025;
    float well = .69*exp(-11.2*r*r)+.27*exp(-edge*edge)-.11*exp(-900.*(r-.286)*(r-.286));
    float halo = length(p+vec2(.009*cos(phase),.016*sin(phase*.72)))-.446-.025*w;
    float haze = (.6+cloud(q*3.5+vec2(.28,-.2)*phase))*exp(-357.*halo*halo);
    vec3 inner = purple+well*vec3(.044,.071,.218)+vec3(.052,.052,.046)*haze;
    float mist = 0.;
    if (r < .55) {
      for (int j=0;j<strandCount;j++) {
        if (mistPath[13*j+6].w <= 0.) continue;
        float glow = 0.;
        vec4 a = mistPath[13*j];
        for (int i=1;i<=12;i++) {
          vec4 b = mistPath[13*j+i];
          vec2 v = b.xy-a.xy;
          float u = clamp(dot(p-a.xy,v)/max(dot(v,v),1.e-7),0.,1.);
          vec4 k = mix(a,b,u);
          vec2 d = (p-k.xy)/k.z;
          float dist = dot(d,d);
          glow = max(glow,k.w*(.53*exp(-dist)+.47*exp(-.12755*dist)));
          a = b;
        }
        mist += glow;
      }
    }
    inner += vec3(.403,.358,.217)*mist;
    inner += vec3(.029,.028,.015)*mist*cloud(p*19.-phase);
    float glint = .016+.053*pow(.5+.5*cos(4.28*phase),4.);
    vec2 spark = p-vec2(.24*cos(phase*1.7+1.66),.32*sin(phase*1.7-1.13));
    inner += glint*vec3(1.,.86,.5)*exp(-486.*dot(spark,spark));
    outgoingLight = mix(inner,outer,smoothstep(.418,.533,r));
    outgoingLight += vec3(.044,.065,.154)*(1.-smoothstep(.29,.68,r));
  `,
  foliage: `
    if (cameraPosition.y<0.) outgoingLight *= vec3(1.09,1.22,1.16);
  `,
  petal: `
    outgoingLight += vec3(.108,.03,.079)*exp(-point.y*14.);
  `,

  poolGlow: `
    float radius = length(vUv-.5);
    diffuseColor.a *= .79*exp(-6.*radius*radius)*(1.-smoothstep(.39,.5,radius));
  `,
  bark: `
    float rim = 1.-abs(dot(normalize(surfNormal),normalize(cameraPosition-point)));
    outgoingLight += vec3(.33,.53,.7)*rim*rim;
  `,
  jade: `
    vec3 v = normalize(cameraPosition-point);
    float rim = pow(1.-abs(dot(normalize(surfNormal),v)),2.4);
    outgoingLight += rim*vec3(.16,.105,.12);
    outgoingLight += .07*max(0.,dot(normalize(surfNormal),normalize(vec3(.74,.49,.41))));
  `,

  lanternGlow: `
    vec3 view = normalize(cameraPosition-point);
    diffuseColor.a *= smoothstep(.36,.86,view.z);
  `,
  lamp: `
    float center = abs(dot(normalize(surfNormal),normalize(cameraPosition-point)));
    outgoingLight *= vec3(.75,.62,.78)+vec3(.24,.29,.22)*center*center;
  `,
  ripple: `
    vec2 radial = normalize(vUv-.5);
    vec2 sight = normalize(cameraPosition.xz-point.xz);
    float crest = smoothstep(-.12,.97,dot(radial,sight*vec2(1.,-1.)));
    float twinkle = .5+.5*sin(phase*2.67+point.x*9.+point.z*5.);
    float inner = 1.-smoothstep(.42,.485,length(vUv-.5));
    outgoingLight *= .88+.97*twinkle*twinkle;
    diffuseColor.a *= (.052+.91*crest)*(.23+.77*inner);
  `,
  glaze: `
    vec3 n = normalize(surfNormal);
    vec3 v = normalize(cameraPosition-point);
    float rim = 1.-abs(dot(n,v));
    outgoingLight += vec3(.108,.134,.183)*rim*rim;
  `,
  tile: `
    vec3 n = normalize(surfNormal);
    vec3 v = normalize(cameraPosition-point);
    vec3 h = normalize(normalize(vec3(1.,.96,-.52))+v);
    float sheen = pow(abs(dot(n,h)),33.);
    if (point.y>7.48 && point.z< -18.) {
      float fresnel = 1.-abs(dot(n,v));
      sheen = min(.568,sheen+.61*pow(abs(dot(n,normalize(v+vec3(.36,1.,-.71)))),19.));
      outgoingLight += vec3(.083,.091,.127)*fresnel*fresnel;
    }
    outgoingLight += vec3(.92,.96,1.16)*sheen;
  `,
  metal: `
    vec3 n = normalize(surfNormal);
    vec3 v = normalize(cameraPosition-point);
    float rim = pow(1.-abs(dot(n,v)),3.);
    float shine = pow(abs(dot(n,normalize(v+vec3(.42,.91,.2)))),24.);
    outgoingLight += vec3(1.,.76,.65)*(.118*rim+.42*shine);
  `,
  porcelain: `
    float edge = pow(1.-abs(dot(normalize(surfNormal),normalize(cameraPosition-point))),2.);
    outgoingLight += edge*vec3(.21,.23,.31);
  `,
}

export function setupMoongate(model, world, renderer) {
  const phase = { value: 0 }
  const mistPath = { value: null }
  let mist
  const seen = new Set()
  let texture
  const tiles = []
  model.scene.traverse(node => {
    const mat = node.material
    if (!mat) return
    if (mat.name === 'pond' || mat.name === 'enamel') {
      node.visible = false
      if (mat.name === 'enamel') {
        tiles.push(node)
        texture = mat.map
      }
    }
    if (mat.name === 'poolGlow' || mat.name === 'ripple' || mat.name === 'lanternGlow') {
      mat.transparent = true
      mat.depthWrite = false
      mat.forceSinglePass = true
      mat.defines = { USE_UV: '' }
      if (mat.name !== 'ripple') mat.blending = AdditiveBlending
    }
    if (mat.name === 'ribbon') {
      mat.depthWrite = false
      mat.forceSinglePass = true
    }
    if (mat.name === 'mountains') {
      mat.transparent = true
      mat.opacity = .58
      mat.depthWrite = false
      mat.forceSinglePass = true
    }
    if (mat.name === 'vortex') {
      mist = mat.userData.mist
      mistPath.value = new Float32Array(mist.paths.length*13*4)
    }
    const flower = ['petal','petalRim','pollen'].includes(mat.name)
    const effect = effects[mat.name]
    if ((!effect && !flower) || seen.has(mat)) return
    seen.add(mat)
    mat.customProgramCacheKey = () => 'court-' + mat.name
    mat.onBeforeCompile = shader => {
      shader.uniforms.phase = phase
      if (mat.name === 'vortex') shader.uniforms.mistPath = mistPath
      const header = 'centroid varying vec3 point, surfNormal;\n'
      shader.vertexShader = 'uniform float phase;\n' + header + shader.vertexShader.replace('#include <begin_vertex>', `
        #include <begin_vertex>
        point = position;
        ${mat.name === 'ripple' ? `
          vec2 delta = (uv-.5)*vec2(1.,-1.);
          float beat = phase*2.8+dot(position.xz-delta,vec2(.39,.49));
          transformed.xz += delta*.082*sin(beat+length(delta)*14.);
        ` : ''}
        surfNormal = normal;`)
      const paths = mat.name === 'vortex'
        ? `const int strandCount = ${mist.paths.length}; uniform vec4 mistPath[13*strandCount];\n` : ''
      const coverage = flower ? '\nif (cameraPosition.y < 0.) gl_FragColor.a = .08;' : ''
      shader.fragmentShader = header + paths + 'uniform float phase;\n' + noise + shader.fragmentShader
        .replace('#include <opaque_fragment>', (effect ?? '') + '\n#include <opaque_fragment>' + coverage)
    }
  })
  const surface = new Reflector(mirrorGeometry(tiles), {
    shader: mirror, textureWidth: 1536, textureHeight: 864, multisample: 0,
  })
  if (!renderer.extensions.has('EXT_color_buffer_float')) surface.getRenderTarget().texture.type = UnsignedByteType
  surface.material.uniforms.phase = phase
  surface.material.uniforms.enamel = { value: texture }
  surface.material.side = DoubleSide
  surface.rotation.x = -Math.PI / 2
  world.add(surface)
  let last = performance.now()
  return (camera, dirty) => {
    const now = performance.now()
    if (document.hidden && !dirty) {
      last = now
      return false
    }
    // Present each available animation frame, even when the camera is idle.
    phase.value += Math.min(.1, Math.max(0,now-last)*.001)
    if (mist) sampleMist(mist,phase.value,mistPath.value)
    last = now
    return true
  }
}
