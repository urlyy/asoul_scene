// Unpacked preview only. Let the viewer compute bounds from the current GLB.
export function preloadBounds() {}

export async function loadModel(scene, progress, signal) {
  const response = await fetch('/models/' + scene.code + '.glb', { signal })
  if (!response.ok) throw new Error('HTTP ' + response.status)
  const bytes = await response.arrayBuffer()
  progress?.(1)
  return bytes
}
