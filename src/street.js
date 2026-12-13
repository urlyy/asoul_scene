// 2.blend's glazed pavers. The diffuse pools are already baked. The
// four spherical sources below supply the view-dependent highlights.
function glazedPaving(shader) {
  const varying = 'varying vec3 pavingPosition;\n'
  shader.vertexShader = varying + shader.vertexShader.replace(
    '#include <project_vertex>', '#include <project_vertex>\npavingPosition = (modelMatrix * vec4(transformed,1.)).xyz;')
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
    if (N.y > .75 && dot(N,V) > 0.) {
      // The narrow rounded bevels occupy a fraction of one pixel from
      // street level. Reduce their peak to avoid bright, broken lines.
      float edge = smoothstep(.81,.99,N.y);
      N = normalize(N + .03 * vec3(fine,0.,fine));
      vec3 tangent = cross(N,V);
      vec3 across = dot(tangent,tangent) > 1e-7 ? normalize(tangent) : vec3(1.,0.,0.);
      float gloss = streetLight(vec3(-.32,1.69,-26.),.59,42.,N,V,across,alpha)
                  + streetLight(vec3(-.32,2.90,-27.),.41,64.,N,V,across,alpha)
                  + streetLight(vec3(-.30,5.56,-26.),.29,40.,N,V,across,alpha)
                  + streetLight(vec3(0.,2.53,-26.),1.49,62.,N,V,across,alpha);
      float glaze = .82 + .42*(1.-smoothstep(.085,.145,V.y)) + .18*smoothstep(.25,.36,V.y);
      outgoingLight += vec3(1.,.708,.32) * mix(.27,1.,edge) * min(1.65,glaze*gloss);
      // The bake misses some indirect warm fill under the 5.1 m disk.
      vec2 pool = (uv - vec2(0.,-27.5)) / 2.55;
      outgoingLight += vec3(.073,.05,.025) * exp(-dot(pool,pool));
    }
    #include <opaque_fragment>`)
}

// Instance transforms are local to the parent tree. Bind the fill light to
// the street in world space and preserve the painted variation in each sprig.
function foliage(shader, shrub) {
  const varying = 'centroid varying vec3 streetFill;\n'
  shader.vertexShader = varying + shader.vertexShader.replace('#include <project_vertex>', /* glsl */`
    #include <project_vertex>
    vec3 p = (modelMatrix * instanceMatrix * vec4(transformed,1.)).xyz;
    float pool = smoothstep(12.,28.,-p.z);
    ${shrub ? `
      streetFill = mix(vec3(.215,.226,.25),vec3(.57,.43,.32),pool)
                 * (.68 + .52 * smoothstep(.16,.73,p.y));
    ` : `
      vec3 dr = vec3(abs(p.x),p.y,p.z) - vec3(2.28,5.64,-27.7);
      streetFill = vec3(.005,.002,.002) + vec3(.23,.082,.082) / (1.+.25*dot(dr,dr));
    `}
  `)
  shader.fragmentShader = varying + shader.fragmentShader.replace('#include <color_fragment>', `
    #include <color_fragment>
    diffuseColor.rgb ${shrub ? '*=' : '+='} streetFill;
  `)
}

// Reproduce the linear Mist pass in the original camera compositor.
// Compute distance per fragment so the long facades and ground stay smooth.
function mist(shader) {
  const varying = 'centroid varying vec3 streetView;\n'
  shader.vertexShader = varying + shader.vertexShader.replace(
    '#include <project_vertex>', '#include <project_vertex>\nstreetView = mvPosition.xyz;')
  shader.fragmentShader = varying + shader.fragmentShader.replace(
    '#include <opaque_fragment>', `
      float haze = .208 * clamp((length(streetView) - 3.) / 52., 0., 1.);
      outgoingLight = mix(outgoingLight, vec3(.0999,.11954,.26225), haze);
      #include <opaque_fragment>`)
}

export function setupStreet(model) {
  const seen = new Set()
  model.scene.traverse(({ material, isInstancedMesh, instanceColor }) => {
    if (!material || seen.has(material)) return
    seen.add(material)
    if (material.userData.wet) {
      material.onBeforeCompile = glazedPaving
      material.customProgramCacheKey = () => 'street-glaze'
    } else if (isInstancedMesh) {
      const shrub = material.userData.shade && material.color.g > material.color.r
      if (shrub || instanceColor) {
        material.onBeforeCompile = shader => foliage(shader, shrub)
        material.customProgramCacheKey = () => shrub ? 'street-hedge' : 'street-blossoms'
      }
    }
    const compile = material.onBeforeCompile
    const key = material.customProgramCacheKey() + ':street-mist'
    material.customProgramCacheKey = () => key
    material.onBeforeCompile = (shader, renderer) => {
      compile.call(material, shader, renderer)
      mist(shader)
    }
  })
}
