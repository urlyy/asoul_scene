// A tile records a depth only if a single opaque triangle covers it entirely.
// Missing a potential occluder costs a draw. An uncertain cell must stay open.
import { DoubleSide, Vector3 } from 'three'

const cols = 128, rows = 72

export function createOcclusion(root) {
  const points = []
  const a = new Vector3(), b = new Vector3(), c = new Vector3()
  const ab = new Vector3(), ac = new Vector3()
  root.traverseVisible(mesh => {
    if (!mesh.isMesh || mesh.isInstancedMesh || mesh.isSkinnedMesh || mesh.morphTargetInfluences) return
    const g = mesh.geometry, m = mesh.material
    // Only static architectural surfaces. Exclude decals, foliage, the sky
    // sphere and anything that might discard or displace fragments.
    if (g.drawRange.start !== 0 || g.drawRange.count !== Infinity || !g.index || g.index.count > 150000 || g.groups.length || !m.visible ||
        m.side !== DoubleSide || !m.depthWrite || m.transparent || m.alphaTest ||
        !m.userData.surface || m.alphaHash || m.displacementMap || m.isShaderMaterial) return
    const pos = g.attributes.position, ids = g.index.array
    for (let i = 0; i < ids.length; i += 3) {
      a.fromBufferAttribute(pos, ids[i]).applyMatrix4(mesh.matrixWorld)
      b.fromBufferAttribute(pos, ids[i+1]).applyMatrix4(mesh.matrixWorld)
      c.fromBufferAttribute(pos, ids[i+2]).applyMatrix4(mesh.matrixWorld)
      ab.subVectors(b, a)
      ac.subVectors(c, a)
      if (ab.cross(ac).lengthSq() < 64) continue
      points.push(a.clone(), b.clone(), c.clone())
    }
  })
  if (!points.length) return null
  const tiles = new Float32Array(cols * rows)
  let m

  // Clip w is positive camera-space distance for this perspective camera.
  function project(p, v, near, far) {
    const { x, y, z } = p
    const w = m[3] * x + m[7] * y + m[11] * z + m[15]
    if (!(w > near && w < far)) return false
    v.x = (1 + (m[0] * x + m[4] * y + m[8] * z + m[12]) / w) * (cols / 2)
    v.y = (1 + (m[1] * x + m[5] * y + m[9] * z + m[13]) / w) * (rows / 2)
    v.z = w
    return true
  }

  function update(clip, camera) {
    m = clip.elements
    tiles.fill(Infinity)
    const near = camera.near + .001, far = camera.far * .999
    for (let i = 0; i < points.length; i += 3) {
      if (!project(points[i], a, near, far) || !project(points[i + 1], b, near, far) ||
          !project(points[i + 2], c, near, far)) continue
      const left = Math.max(0, Math.ceil(Math.min(a.x, b.x, c.x)))
      const right = Math.min(cols, Math.floor(Math.max(a.x, b.x, c.x)))
      const bottom = Math.max(0, Math.ceil(Math.min(a.y, b.y, c.y)))
      const top = Math.min(rows, Math.floor(Math.max(a.y, b.y, c.y)))
      if (left >= right || bottom >= top) continue

      // Inset each edge by the tile's half extent projected onto its
      // normal, plus a safety margin. Use the farthest vertex for depth.
      const side = Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x))
      if (!side) continue
      const x0 = (a.y - b.y) * side, y0 = (b.x - a.x) * side
      const x1 = (b.y - c.y) * side, y1 = (c.x - b.x) * side
      const x2 = (c.y - a.y) * side, y2 = (a.x - c.x) * side
      const k0 = x0 * a.x + y0 * a.y + .51 * (Math.abs(x0) + Math.abs(y0))
      const k1 = x1 * b.x + y1 * b.y + .51 * (Math.abs(x1) + Math.abs(y1))
      const k2 = x2 * c.x + y2 * c.y + .51 * (Math.abs(x2) + Math.abs(y2))
      const depth = Math.max(a.z, b.z, c.z) * 1.001 + .002
      for (let y = bottom; y < top; y++) {
        for (let x = left; x < right; x++) {
          const u = x + .5, v = y + .5
          if (x0 * u + y0 * v > k0 && x1 * u + y1 * v > k1 && x2 * u + y2 * v > k2) {
            const j = y * cols + x
            if (depth < tiles[j]) tiles[j] = depth
          }
        }
      }
    }
  }

  function hidden(box) {
    // Most boxes contain an uncovered tile. Test the centre first.
    box.getCenter(b)
    if (!project(b, a, .001, Infinity)) return false
    if (a.x >= 0 && a.x < cols && a.y >= 0 && a.y < rows &&
        tiles[Math.floor(a.y) * cols + Math.floor(a.x)] >= a.z) return false
    let left = cols, right = 0, bottom = rows, top = 0, depth = Infinity
    const { min, max } = box
    for (let i = 0; i < 8; i++) {
      b.set(i & 1 ? max.x : min.x, i & 2 ? max.y : min.y, i & 4 ? max.z : min.z)
      if (!project(b, a, .001, Infinity)) return false
      left = Math.min(left, a.x)
      right = Math.max(right, a.x)
      bottom = Math.min(bottom, a.y)
      top = Math.max(top, a.y)
      depth = Math.min(depth, a.z)
    }
    // Near the camera even a small box can project far outside the grid.
    left = Math.max(0, Math.floor(left))
    right = Math.min(cols, Math.ceil(right))
    bottom = Math.max(0, Math.floor(bottom))
    top = Math.min(rows, Math.ceil(top))
    if (left >= right || bottom >= top) return false
    for (let y = bottom; y < top; y++) {
      for (let x = left; x < right; x++) {
        if (tiles[y * cols + x] >= depth) return false
      }
    }
    return true
  }
  return { update, hidden }
}
