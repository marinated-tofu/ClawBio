import process from 'node:process'
import { getViteConfig } from 'astro/config'
import type { ViteUserConfig } from 'vitest/config'

// The site is served from a folder, as a preview is, so that an address without it fails a test; and its numbers
// are the same each time (src/data/github.ts).
const BASE_URL = '/preview/'
Object.assign(process.env, { SITE_BASE: BASE_URL, SITE_LIVE_NUMBERS: '0' })

const test: ViteUserConfig['test'] = {
  // The Vue plugin only knows a component's <style src> once it has read the component itself, not a kept copy.
  fsModuleCache: false,
  // A test without an assertion fails, a forgotten .only fails, and the tests run in a new order every
  // time, so that none can depend on the one before it.
  env: { BASE_URL },
  expect: { requireAssertions: true },
  allowOnly: false,
  sequence: { shuffle: true },
  // Astro components and what the build runs in Node; Vue components and the browser's scripts in happy-dom.
  projects: [
    { extends: true, test: { name: 'unit', include: ['tests/unit/**/*.test.ts'], environment: 'node' } },
    {
      extends: true,
      test: { name: 'components', include: ['tests/{client,components}/**/*.test.ts'], environment: 'happy-dom' },
    },
  ],
  coverage: {
    provider: 'v8',
    // All of the site's own code, so a new file without tests lowers the figures.
    // The checks are programs that the whole build runs; the ones listed also have unit tests.
    include: ['src/**/*.{ts,vue}', 'checks/{colour,old-text,prose,tokens}.{ts,mts}'],
    exclude: ['**/*.d.ts'],
    reporter: ['text-summary', 'json-summary', 'json', 'html'],
    reportsDirectory: 'test-results/coverage',
    // Each floor is today's level, rounded down: raise it when the tests cover more, never lower it.
    thresholds: {
      'src/components/**/*.vue': { statements: 98, branches: 90, functions: 97, lines: 98 },
      'src/components/**/*.ts': { statements: 99, branches: 90, functions: 99, lines: 99 },
      'src/{data,pages}/**': { statements: 100, branches: 96, functions: 100, lines: 100 },
      'src/scripts/**': { statements: 100, branches: 92, functions: 100, lines: 100 },
      'src/{*,markdown/*}.ts': { statements: 93, branches: 90, functions: 89, lines: 94 },
      'checks/**': { statements: 99, branches: 87, functions: 100, lines: 99 },
    },
  },
}

export default getViteConfig({ test })
