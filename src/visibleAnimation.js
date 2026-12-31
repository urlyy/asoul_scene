import { Box3, Frustum, Matrix4 } from 'three'

// The bounds enclose the whole animation. A camera change always gets a
// frame. While looking away, let the viewer finish its stationary samples.
export function visibleAnimation(mesh, interval, update, localBounds) {
  mesh.updateWorldMatrix(true, false)
  const bounds = localBounds ? localBounds.clone().applyMatrix4(mesh.matrixWorld) : new Box3().setFromObject(mesh)
  const frustum = new Frustum(), clip = new Matrix4()
  const start = performance.now()
  let visible = true, last = -Infinity
  return (camera, dirty) => {
    const now = performance.now()
    if (dirty) {
      camera.updateMatrixWorld()
      clip.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
      frustum.setFromProjectionMatrix(clip, camera.coordinateSystem, camera.reversedDepth)
      visible = frustum.intersectsBox(bounds)
    } else if (!visible || !mesh.visible || now - last < interval) return false
    last = now
    update(now - start)
    return true
  }
}
