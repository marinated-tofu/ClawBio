import { defineConfig } from '@playwright/test'
import { launchOptions } from './lib.ts'

const port = Number(process.env['VISUAL_PORT'] ?? 4174)
const viewports = {
  phone: { width: 390, height: 844 },
  laptop: { width: 1100, height: 800 },
  desktop: { width: 1280, height: 800 },
}

export default defineConfig({
  testDir: 'visual',
  testMatch: '*.spec.ts',
  outputDir: '../.cache/test-results/visual',
  snapshotPathTemplate: '{testDir}/__screenshots__/{projectName}-{platform}/{arg}{ext}',
  fullyParallel: true,
  workers: Number(process.env['VISUAL_WORKERS'] ?? 2),
  retries: 0,
  forbidOnly: true,
  reporter: [
    ['list'],
    ['json', { outputFile: '../.cache/test-results/visual.json' }],
    ['html', { open: 'never', outputFolder: '../.cache/test-results/visual-report' }],
  ],
  expect: {
    toHaveScreenshot: { animations: 'disabled', caret: 'hide', scale: 'css', maxDiffPixelRatio: 0.001, threshold: 0.2 },
  },
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    browserName: 'chromium',
    reducedMotion: 'reduce',
    deviceScaleFactor: 1,
    launchOptions: launchOptions(),
  },
  projects: (['phone', 'laptop', 'desktop'] as const).flatMap((size) =>
    (['light', 'dark'] as const).map((colorScheme) => ({
      name: `${size}-${colorScheme}`,
      use: { viewport: viewports[size], colorScheme, isMobile: size === 'phone', hasTouch: size === 'phone' },
    })),
  ),
  webServer: {
    command: `node checks/serve.ts`,
    cwd: '..',
    env: { PORT: String(port) },
    url: `http://127.0.0.1:${port}${(process.env['SITE_BASE'] ?? '/').replace(/\/?$/u, '/')}`,
    reuseExistingServer: !process.env['CI'],
  },
})
