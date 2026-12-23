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
      include: [
        '.vitepress/scripts/generate.mts',
        '.vitepress/theme/components/**/*.vue',
        'checks/tokens.mts',
        // The root pages: their data modules, composables and interactive pages.
        '.vitepress/data/leaderboard.ts',
        '.vitepress/data/site-facts.ts',
        '.vitepress/theme/components/deck/*.ts',
        '.vitepress/theme/components/{home,skills,community}/**/*.ts',
        '.vitepress/prune-tokens.ts',
        '.vitepress/md-images.ts',
        '.vitepress/md-links.ts',
        '.vitepress/one-site.ts',
        '.vitepress/data/luma.ts',
        '.vitepress/theme/components/events/from-luma.ts',
        '.vitepress/scripts/agent-files.mts',
        'checks/{html-findings,old-text,prose}.ts',
        '.vitepress/md-sections.ts',
        '.vitepress/lazy-theme.ts',
        '.vitepress/theme-trim.ts',
        '.vitepress/theme/lazy-hydration.ts',
        '.vitepress/theme/appearance.ts',
      ],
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
        // Root pages: every statement of the pages, their data and composables; branches at today's
        // level (the touch-event fallbacks of the slide deck are not reachable from happy-dom).
        '.vitepress/theme/components/deck/*.ts': { statements: 100, branches: 70, functions: 100, lines: 100 },
        '.vitepress/data/*.ts': { statements: 100, branches: 92, functions: 100, lines: 100 },
        // Token check: all but its command-line entry block.
        'checks/tokens.mts': { statements: 93, branches: 83, functions: 100, lines: 93 },
      },
    },
  },
})
