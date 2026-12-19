import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [vue()],
  test: {
    // Generator tests run in Node; component tests in happy-dom.
    projects: [
      { extends: true, test: { name: 'unit', include: ['tests/unit/**/*.test.ts'], environment: 'node' } },
      {
        extends: true,
        test: { name: 'components', include: ['tests/components/**/*.test.ts'], environment: 'happy-dom' },
      },
    ],
    coverage: {
      provider: 'v8',
      include: ['.vitepress/scripts/generate.mts', '.vitepress/theme/components/**/*.vue'],
      reporter: ['text-summary', 'json-summary', 'json', 'html'],
      reportsDirectory: 'test-results/coverage',
      thresholds: {
        // Components: every branch of the templates and filters.
        '.vitepress/theme/components/**/*.vue': { statements: 95, branches: 90, functions: 95, lines: 95 },
        // Generator: floors at today's level. The unit tests cover its pure functions (parsing,
        // sanitising, links, routes, checks); main() and the page writers write the whole site
        // and are exercised by `npm run generate` before every build.
        '.vitepress/scripts/generate.mts': { statements: 50, branches: 35, functions: 35, lines: 50 },
      },
    },
  },
})
