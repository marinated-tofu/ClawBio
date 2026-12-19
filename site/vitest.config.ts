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
      include: ['.vitepress/scripts/generate.mts', '.vitepress/theme/components/**/*.vue', 'checks/tokens.mts'],
      reporter: ['text-summary', 'json-summary', 'json', 'html'],
      reportsDirectory: 'test-results/coverage',
      thresholds: {
        // Components: every branch of the templates and filters.
        '.vitepress/theme/components/**/*.vue': { statements: 95, branches: 90, functions: 95, lines: 95 },
        // Whole run: at least 95% of lines.
        lines: 95,
        // Generator: the unit tests cover its pure functions and one full main() run (the same
        // writes as `npm run generate`); floors at today's level.
        '.vitepress/scripts/generate.mts': { statements: 95, branches: 84, functions: 94, lines: 96 },
        // Token check: all but its command-line entry block.
        'checks/tokens.mts': { statements: 93, branches: 83, functions: 100, lines: 93 },
      },
    },
  },
})
