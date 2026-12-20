// surface.py gives each baked triangle a private UV island. The longest
// edge is horizontal, with the third vertex above it. A rectangular panel
// therefore has two independent rows of lighting along the same diagonal.
import { BufferAttribute, Vector3 } from 'three'

export function atlasEdges(geometry) {
  const { index, attributes: { position, uv } } = geometry
  if (!index || !uv || index.count > position.count) return
  // A shared vertex cannot carry different links for neighbouring faces.
  // Some exports leave unused vertices after removing a set of triangles.
  const used = new Uint8Array(position.count)
  for (let t = 0; t < index.count; t++) {
    const vertex = index.getX(t)
    if (used[vertex]) return
    used[vertex] = 1
  }
  const edges = new Map()
  const a = new Vector3(), b = new Vector3(), c = new Vector3()
  const normal = new Vector3()
  const read = (v, i) => v.fromBufferAttribute(position, i)
  const key = v => v.x + ',' + v.y + ',' + v.z
  let links
  function link([i, j, k], [u, v]) {
    // The other island runs backwards. Store the reflected U origin
    // and both edge rows, constant across all three private vertices.
    const sum = uv.getX(i) + uv.getX(v)
    for (const vertex of [i, j, k]) {
      links[3 * vertex] = sum
      links[3 * vertex + 1] = uv.getY(i)
      links[3 * vertex + 2] = uv.getY(u)
    }
  }
  for (let t = 0; t < index.count; t += 3) {
    let i = index.getX(t), j = index.getX(t + 1), k = index.getX(t + 2)
    if (uv.getY(i) < uv.getY(j)) [i, j, k] = [j, k, i]
    else if (uv.getY(j) < uv.getY(k)) [i, j, k] = [k, i, j]
    if (uv.getY(i) !== uv.getY(j) || uv.getY(k) >= uv.getY(i)) continue
    const width = uv.getX(j) - uv.getX(i)
    if (width <= 0 || uv.getX(k) < uv.getX(i) || uv.getX(k) > uv.getX(j)) continue
    const start = key(read(a, i)), end = key(read(b, j))
    const other = edges.get(end + '/' + start)
    if (!other) {
      edges.set(start + '/' + end, [i, j, k])
      continue
    }
    edges.delete(end + '/' + start)
    if (uv.getX(other[1]) - uv.getX(other[0]) !== width) continue
    if (uv.getY(i) === uv.getY(other[0]) &&
        Math.abs(uv.getX(i) - uv.getX(other[0])) <= width) continue
    // Reject creases, folded faces and coincident duplicates.
    b.sub(a)
    normal.crossVectors(b, read(c, k).sub(a)).normalize()
    if (normal.dot(read(c, other[2]).sub(a).cross(b).normalize()) < .99999) continue
    links ??= new Float32Array(position.count * 3)
    link([i, j, k], other)
    link(other, [i, j])
  }
  if (links) return new BufferAttribute(links, 3)
}

export function joinAtlas(shader) {
  const varying = 'varying vec3 vAtlasEdge;\n'
  shader.vertexShader = varying + 'attribute vec3 atlasEdge;\n' +
    shader.vertexShader.replace('#include <uv_vertex>', '$&\n vAtlasEdge = atlasEdge;')
  shader.fragmentShader = varying + shader.fragmentShader.replace('#include <map_fragment>', /* glsl */`
    vec4 paint = texture2D(map, vMapUv);
    float rows = float(textureSize(map, 0).y);
    float gap = (vAtlasEdge.y - vMapUv.y) * rows;
    if (vAtlasEdge.x > 0. && gap < 2.5) {
      vec2 here = vec2(vMapUv.x, vAtlasEdge.y);
      vec2 there = vec2(vAtlasEdge.x - vMapUv.x, vAtlasEdge.z);
      // Sample inside the three-texel padding budget. Interpolate between
      // the two inner rows instead of extending denoiser errors at the rim.
      vec2 inset = vec2(0., 2. / rows);
      vec3 a = textureLod(map, here - inset, 0.).rgb;
      vec3 b = textureLod(map, there - inset, 0.).rgb;
      vec3 bridge = mix(b, a, .5 + .5 * clamp(gap / 2., 0., 1.));
      vec3 rimA = textureLod(map, here, 0.).rgb;
      vec3 rimB = textureLod(map, there, 0.).rgb;
      // Leave continuous texture detail alone, especially on printed rugs.
      float mismatch = length((rimA - rimB) / (.025 + rimA + rimB));
      float weight = smoothstep(0., .075, mismatch);
      vec3 joined = mix(.5 * (rimA + rimB), bridge, weight);
      paint.rgb = mix(joined, paint.rgb, smoothstep(0., mix(.25, 2.5, weight), gap));
    }
    diffuseColor *= paint;
  `)
}
