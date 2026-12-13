import { chromium } from 'playwright-core'

export async function launchBrowser(channel) {
  let cause
  for (const candidate of channel ? [channel] : ['chrome', 'msedge', undefined]) {
    try {
      return await chromium.launch({ channel: candidate, args: ['--enable-unsafe-swiftshader'] })
    } catch (error) {
      cause = error
    }
  }
  throw new Error('无法启动浏览器。请检查本机的 Chrome、Edge 或 Playwright Chromium。', { cause })
}
