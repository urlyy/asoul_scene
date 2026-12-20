// The model already stores the broad fills. Add a small, view-dependent
// sheen across the yarns using the normals of the folds, including close up.
function satin(model) {
  const fabrics = new Set()
  model.scene.traverse(({ geometry, material }) => {
    if (material?.name !== 'satin') return
    geometry.computeVertexNormals()
    fabrics.add(material)
  })
  for (const fabric of fabrics) {
    fabric.customProgramCacheKey = () => 'summer-satin'
    fabric.onBeforeCompile = shader => {
      const fields = 'varying vec3 clothPoint, clothNormal;\n'
      shader.vertexShader = fields + shader.vertexShader.replace('#include <begin_vertex>', `
        #include <begin_vertex>
        clothPoint = (modelMatrix * vec4(position,1.)).xyz;
        clothNormal = mat3(modelMatrix) * normal;
      `)
      shader.fragmentShader = fields + shader.fragmentShader.replace('#include <color_fragment>', `
        #include <color_fragment>
        vec3 view = normalize(cameraPosition - clothPoint);
        vec3 n = normalize(clothNormal);
        vec3 halfLight = normalize(view + normalize(vec3(.85,.44,.28)));
        float catchLight = pow(clamp(abs(dot(n,halfLight)),0.,1.),22.);
        float rim = pow(1. - clamp(abs(dot(n,view)),0.,1.),3.);
        diffuseColor.rgb += (.084 * catchLight * vec3(1.,.83,.70)
            + .058 * rim * vec3(.53,.72,1.)) * sqrt(diffuseColor.rgb);
      `)
    }
  }
}

// Only the white filaments on the lounge display move. The upper third of
// the packed map is the complete still used by Blender and standalone GLB.
export function setupSummer(model) {
  satin(model)
  const display = model.scene.getObjectByName('Broadcast')
  const mat = display.material
  const phase = { value: 0 }
  mat.customProgramCacheKey = () => 'summer-display'
  mat.onBeforeCompile = shader => {
    shader.uniforms.phase = phase
    const fields = 'varying vec3 panelPoint;\n'
    shader.vertexShader = fields + shader.vertexShader.replace('#include <begin_vertex>', `
      #include <begin_vertex>
      panelPoint = (modelMatrix * vec4(position, 1.)).xyz;
    `)
    shader.fragmentShader = fields + 'uniform float phase;\n' + shader.fragmentShader.replace(
      '#include <map_fragment>', `
        vec2 st = vMapUv;
        vec3 plate = texture2D(map, vec2(st.x, clamp(st.y + 1./3., .335, .665))).rgb;
        vec2 wave = vec2(st.x / .72 - phase, clamp(st.y + 2./3., .668, .998));
        float mask = textureGrad(map, vec2(fract(wave.x),wave.y), dFdx(wave), dFdy(wave)).r;
        float a = sRGBTransferOETF(vec4(mask)).r;
        vec3 col = mix(sRGBTransferOETF(vec4(plate,1.)).rgb, vec3(.973,.984,1.), a);
        diffuseColor.rgb *= sRGBTransferEOTF(vec4(col,1.)).rgb;
        // Intersect the reflected sightline with the right-hand glazing.
        // A diffuse reflection leaves the logo legible even at grazing angles.
        vec3 ray = reflect(normalize(panelPoint-cameraPosition), vec3(0.,0.,1.));
        float dist = (5.193-panelPoint.x) / max(.001,ray.x);
        vec2 windowPt = panelPoint.yz + ray.yz * dist;
        vec2 aperture = smoothstep(vec2(-.12),vec2(.12),
            vec2(1.70,2.68)-abs(windowPt-vec2(1.844,4.29)));
        float bars = min(abs(windowPt.y-3.36),abs(windowPt.y-5.26));
        float pane = aperture.x*aperture.y * smoothstep(.02,.18,ray.x)
            * (.5+.5*smoothstep(.0,.14,min(bars,abs(windowPt.x-1.14))));
        float f = .016+.22*pow(1.-abs(ray.z),4.);
        diffuseColor.rgb = mix(diffuseColor.rgb,vec3(.46,.36,.44),f);
        diffuseColor.rgb += pane * vec3(.076,.056,.045);
      `)
  }
  const start = performance.now()
  let last = -Infinity
  return (camera, dirty) => {
    const now = performance.now()
    if (!dirty && (!display.visible || now - last < 32)) return false
    last = now
    phase.value = ((now - start) / 10067) % 1
    return true
  }
}
