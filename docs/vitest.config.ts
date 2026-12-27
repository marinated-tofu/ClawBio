import process from 'node:process'
import { getViteConfig } from 'astro/config'
import type { ViteUserConfig } from 'vitest/config'

const BASE_URL = '/preview/'
Object.assign(process.env, { SITE_BASE: BASE_URL, SITE_LIVE_NUMBERS: '0' })

const test: ViteUserConfig['test'] = {
  // The Vue plugin only knows a component's <style src> once it has read the component itself, not a kept copy.
  fsModuleCache: false,
  env: { BASE_URL },
  expect: { requireAssertions: true },
  allowOnly: false,
  sequence: { shuffle: true },
  projects: [
    { extends: true, test: { name: 'unit', include: ['tests/unit/**/*.test.ts'], environment: 'node' } },
    {
      extends: true,
      test: { name: 'components', include: ['tests/{client,components}/**/*.test.ts'], environment: 'happy-dom' },
    },
  ],
  coverage: {
    provider: 'v8',
    include: ['src/**/*.{ts,vue}', 'checks/{colour,old-text,prose,tokens}.{ts,mts}'],
    exclude: ['**/*.d.ts'],
    reporter: ['text-summary', 'json-summary', 'json', 'html'],
    reportsDirectory: 'test-results/coverage',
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
