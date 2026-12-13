import { MathUtils, Quaternion, Vector3 } from 'three'

// Lateral step, yaw (degrees), centre dolly, pitch (degrees), side dolly,
// centre rise. Distances are in scene units. Keep the original sensor shift.
const offsets = {
   1: [1.20, 13, 2.85,  4,  .45, .20],
   2: [1.55, 26, 3.20, 13,  .85, .28],
   3: [1.20, 20, 2.05,  7,  .45, .10],
   4: [ .56, 10, 1.25, -5,  .22, .25],
   5: [2.50, 29, 4.10, -6, 1.24, .45],
   6: [ .68, 13, 1.68, -4,  .60, .36],
   7: [ .80, 17, 1.64,  9,  .48, .20],
   8: [ .85, 17, 1.45,  7,  .58, .45],
   9: [1.10, 9.5,3.48,  4,  .76, .26],
  10: [1.50, 18, 2.50,  5,  .63, .20],
  11: [2.65, 25, 4.28, -7, 1.06, .32],
  12: [1.90, 14, 3.35,  5, 1.20, .26],
  13: [1.24, 27, 2.53, -5,  .88, .33],
  14: [ .81, 16, 1.55,  4,  .65, .30],
  15: [4.00, 31, 6.70,  6, 2.30, .30],
  16: [2.30, 19, 4.45, -4,  .90, .56],
  17: [ .57, 14, 1.32, -6,  .32, .16],
  18: [1.35, 22, 3.35, 13, 1.15, .15],
  19: [1.04, 29, 2.10, -6,  .91, .29],
  20: [1.50, 15, 3.80,  8, 1.10, .28],
  21: [ .85, 24, 1.35,  7,  .56, .13],
}

export function extraViews(code, camera) {
  if (!offsets[code]) throw new Error('请在 poses.mjs 中设置场景 ' + code + ' 的补充机位')
  const [side, yaw, forward, pitch, distance, height] = offsets[code]
  const q = new Quaternion().fromArray(camera.quaternion).normalize()
  const unit = (x, z) => new Vector3(x, 0, z).applyQuaternion(q).setY(0).normalize()
  const turn = (x, y, degrees) => new Quaternion().setFromAxisAngle(
    new Vector3(x, y, 0), MathUtils.degToRad(degrees))
  return [-1, 1, 0].map((sign, i) => {
    const pos = new Vector3().fromArray(camera.position)
      .addScaledVector(unit(1, 0), sign * side)
      .addScaledVector(unit(0, -1), sign ? distance : forward)
    pos.y += [-.055, .13, height][i]
    const rot = turn(0, 1, -sign * yaw).multiply(q)
      .multiply(turn(1, 0, [1.2, 2.1, pitch][i])).normalize()
    return { ...camera, position: pos.toArray(), quaternion: rot.toArray() }
  })
}
