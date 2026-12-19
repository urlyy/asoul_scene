import { chromium } from 'playwright-core'

export async function launchBrowser(channel, { discrete = false, headless = true } = {}) {
  let cause
  const args = discrete ? ['--force-high-performance-gpu'] : ['--enable-unsafe-swiftshader']
  if (!headless) args.push('--start-maximized')
  for (const candidate of channel ? [channel] : ['chrome', 'msedge', undefined]) {
    try {
      return await chromium.launch({ channel: candidate, args, headless, chromiumSandbox: !headless })
    } catch (error) {
      cause = error
    }
  }
  throw new Error('无法启动浏览器。请检查本机的 Chrome、Edge 或 Playwright Chromium。', { cause })
}
