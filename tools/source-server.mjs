// Supply the current album to the real entry point without touching the
// generated manifest. Production builds never install this Vite plugin.
import { createServer } from 'vite'
import { fileURLToPath } from 'node:url'
import { imagePaths, loadCamera, loadCatalog } from './catalog.mjs'

export async function sourceServer() {
  const scenes = await loadCatalog()
  const catalog = await Promise.all(scenes.map(async scene => ({
    ...scene, ...imagePaths(scene.code), camera: await loadCamera(scene.code),
  })))
  const server = await createServer({
    configFile: false, cacheDir: '.work/source-vite',
    server: { host: '127.0.0.1', port: 0, open: false, hmr: false, watch: null },
    optimizeDeps: { entries: ['src/main.js', 'src/viewer.js'] },
    plugins: [{
      name: 'local-album',
      enforce: 'pre',
      resolveId(id, importer) {
        if (!importer?.endsWith('/src/main.js')) return
        if (id === './catalog.generated.json') return '\0source-catalog'
        if (id === './load.js') return fileURLToPath(new URL('./source-load.js', import.meta.url))
      },
      load(id) {
        if (id === '\0source-catalog') return 'export default ' + JSON.stringify(catalog)
      },
    }],
  })
  await server.listen()
  return server
}
