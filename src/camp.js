// The camp's balloons and vehicles carry diffuse lighting on their surfaces.
// Reflect the sky and the Blender lights in world space as the viewer walks.
function campGloss(shader, finish) {
  const varyings = /* glsl */`
    centroid varying vec3 campOffset;
    centroid varying vec3 campNormal;
  `
  shader.vertexShader = varyings + shader.vertexShader.replace(
    '#include <project_vertex>', /* glsl */`
      #include <project_vertex>
      #if !defined( USE_ENVMAP ) && !defined( USE_SKINNING )
        #include <beginnormal_vertex>
        #include <defaultnormal_vertex>
      #endif
      campOffset = mvPosition.xyz * mat3(viewMatrix);
      campNormal = transformNormalByInverseViewMatrix(transformedNormal, viewMatrix);`)
  // Filter each small light over the pixel footprint. Preserve its energy as
  // it recedes to a fraction of a pixel instead of blinking on and off.
  shader.fragmentShader = varyings + /* glsl */`
    float glint(vec3 ray, vec3 lightDir, float spread, float footprint) {
      vec3 delta = ray - lightDir;
      float width = spread * spread;
      float variance = width + footprint;
      return (width / variance) * exp(-.5 * dot(delta, delta) / variance);
    }
  ` + shader.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
    vec3 p = cameraPosition + campOffset;
    vec3 n = normalize(campNormal);
    vec3 ray = reflect(normalize(campOffset), n);
    vec3 dx = dFdx(ray), dy = dFdy(ray);
    float footprint = (dot(dx,dx) + dot(dy,dy)) / 24.;
    vec3 lamp = normalize(vec3(-1.09, 2.99, 3.21) - p);
    vec3 bulb = normalize(vec3(.96, 3.14, 6.8) - p);
    vec3 sheen;
    if (${finish === 'glass' || finish === 'cream' || finish === 'paint'}) {
      float horizon = smoothstep(-.13, .61, ray.y);
      float rim = pow(max(0.,1.-abs(dot(n,normalize(campOffset)))),3.);
      float wrap = smoothstep(-.25,.95,dot(n,lamp));
      if (${finish === 'glass'}) {
        outgoingLight *= vec3(.81,.84,.90);
        sheen = vec3(.019,.034,.065)*(.08+.82*rim)*horizon;
        sheen += vec3(.028,.012,.003)*glint(ray,lamp,.41,footprint);
      } else {
        // Distances along the two vans' trim, in metres relative to the badge.
        // Keep the contact shadows on the enamel even at a grazing angle.
        bool pickup = p.z > 4.94;
        vec2 axis = pickup ? vec2(.65606,.75471) : vec2(.93969,.34202);
        vec2 delta = p.xz - (pickup ? vec2(1.193,5.9174) : vec2(4.0861,4.1735));
        float across = abs(dot(delta,axis));
        float depth = abs(dot(delta,vec2(-axis.y,axis.x)));
        float nose = (1.-smoothstep(.05,.16,depth)) * (1.-smoothstep(.65,.73,across));
        float shadow;
        if (${finish === 'cream'}) {
          outgoingLight *= vec3(1.75,1.65,1.95);
          outgoingLight += vec3(.049,.016,.004)*wrap;
          // The roof light above the board warms the side of the cab.
          vec3 d = (p - vec3(.94,1.78,5.41)) / vec3(.39,.45,.58);
          outgoingLight += vec3(.14,.061,.026)*exp(-dot(d,d));
          float badge = length(vec2(across,p.y-.96));
          shadow = .31 * exp(-abs(badge-.128)*44.) * nose;
          shadow += .43 * nose * (1. - smoothstep(.62, .915, p.y));
          shadow += .22 * exp(-abs(p.y-1.129)*39.);
        } else {
          outgoingLight *= mix(vec3(.90,1.44,1.68),vec3(1.12,1.02,.89),wrap);
          float head = length(vec2(across-.49,p.y-.68));
          float signal = length(vec2(across-.51,p.y-.927));
          shadow = nose * (.39*exp(-abs(head-.129)*55.) + .22*exp(-abs(signal-.057)*62.));
          // Roll seams between the three stamped sheets on the nose.
          float seam = min(abs(p.y-.69),abs(p.y-.849));
          shadow += .18*nose*exp(-seam*280.);
          shadow += .18 * exp(-abs(p.y-1.129)*49.);
        }
        outgoingLight *= 1.-shadow;
        sheen = vec3(.008,.012,.021)*(.31+.69*rim)*horizon;
        sheen += vec3(.029,.015,.006)*glint(ray,lamp,.26,footprint);
        sheen += vec3(.048,.027,.012)*glint(ray,bulb,.28,footprint);
      }
    } else if (${finish === 'lens'}) {
      // The headlamp, amber indicator and red tail lens share a mesh. The
      // colour ratios survive the scalar lighting baked into its vertices.
      float green = outgoingLight.g/max(.0001,outgoingLight.r);
      vec3 tint = green > .55 ? vec3(.131,.111,.098)
                : green > .14 ? vec3(.156,.040,.012) : vec3(.115,.007,.005);
      outgoingLight = tint * (.92 + .28*n.y + .12*dot(n,lamp));
      sheen = vec3(.17,.068,.028)*glint(ray,lamp,.19,footprint)
            + vec3(.04,.044,.048)*glint(ray,bulb,.14,footprint);
    } else if (${finish === 'gold' || finish === 'chrome'}) {
      // Brushed trim sees broad bands of sand and sky. Sampling the bouquet
      // probe here projected the striped mat and floodlight onto the van.
      vec3 sand = vec3(.036,.023,.014) * smoothstep(.0,.58,-ray.y);
      vec3 sky = vec3(.037,.059,.097) * smoothstep(.0,.72,ray.y);
      vec3 lampPost = normalize(vec3(-.54,1.38,2.8) - p);
      float band = exp(-pow(abs(ray.y-.26)*9.,2.));
      sheen = (sand + sky + vec3(.015,.016,.019) + band*vec3(.029,.031,.037)
        + vec3(.26,.146,.046)*glint(ray,lampPost,.14,footprint)
        + vec3(.72,.45,.21)*glint(ray,lamp,.12,footprint)
        + vec3(.39,.27,.16)*glint(ray,bulb,.095,footprint)) * smoothstep(.03,.37,p.y);
      if (${finish === 'gold'}) sheen *= vec3(1.,.64,.28);
    } else if (${finish === 'satin'}) {
      vec3 sky = normalize(vec3(-4.7, 4.4, -4.7) - p);
      sheen = vec3(.69,.85,1.) * (.021 * glint(ray, sky, .38, footprint)
                                  + .12 * glint(ray, sky, .048, footprint));
    } else {
      // Opaque coloured latex. Keep the diffuse colour across the whole
      // balloon, with only broad highlights from the two local lights.
      vec3 bank = normalize(vec3(1.255,3.14,6.8) - p);
      sheen = vec3(.020,.013,.008)*glint(ray,lamp,.265,footprint)
            + vec3(.018,.019,.020)*glint(ray,bank,.164,footprint);
    }
    outgoingLight += max(vec3(0.), 1. - outgoingLight) * sheen / (1. + sheen);
    #include <opaque_fragment>`)
}

export function setupCamp(model) {
  const seen = new Set()
  model.scene.traverse(object => {
    const mat = object.material
    if (!mat) return
    const { balloon, van } = mat.userData
    const finish = balloon || van
    if (!finish) return
    if (!object.geometry.hasAttribute('normal')) object.geometry.computeVertexNormals()
    if (seen.has(mat)) return
    seen.add(mat)
    mat.customProgramCacheKey = () => 'camp:' + finish
    mat.onBeforeCompile = shader => campGloss(shader, finish)
  })
}
