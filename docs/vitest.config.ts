import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'
import { builtTheme, siteModule } from './scripts/site/theme.ts'

export default defineConfig({
  // The theme as the build draws it (tests/unit/site-frame.test.ts).
  plugins: [builtTheme(), siteModule(), vue()],
  test: {
    // A test without an assertion fails, a forgotten .only fails, and the tests run in a new order every
    // time, so that none can depend on the one before it.
    expect: { requireAssertions: true },
    allowOnly: false,
    sequence: { shuffle: true },
    // Without the cache on disk: after a change to a stylesheet that components share (skills/themes.css),
    // it serves the component from the cache and the Vue plugin then fails on the stylesheet.
    fsModuleCache: false,
    server: { deps: { inline: ['vitepress'] } },
    // Generator tests run in Node; component tests in happy-dom.
    projects: [
      { extends: true, test: { name: 'unit', include: ['tests/unit/**/*.test.ts'], environment: 'node' } },
      {
        extends: true,
        test: { name: 'components', include: ['tests/{client,components}/**/*.test.ts'], environment: 'happy-dom' },
      },
    ],
    coverage: {
      provider: 'v8',
      // All of the site's own code and its build steps, so a new file without tests lowers the figures.
      // The checks are programs that the whole build runs; the ones listed also have unit tests.
      include: [
        '.vitepress/**/*.{ts,mts,vue}',
        'site/{client,theme}/**/*.ts',
        'scripts/site/*.ts',
        'checks/{colour,html-findings,old-text,prose,tokens}.{ts,mts}',
      ],
      // Run only by the build: the loaders fetch live data (their functions are in the files beside
      // them), and the Layout is checked in the built site (test:e2e).
      exclude: ['**/*.d.ts', '.vitepress/data/{*.data,home-facts}.ts', '.vitepress/theme/Layout.vue'],
      reporter: ['text-summary', 'json-summary', 'json', 'html'],
      reportsDirectory: 'test-results/coverage',
      // Each floor is today's level, rounded down: raise it when the tests cover more, never lower it.
      thresholds: {
        // Whole run. The lowest parts are the diagram plugin and the build steps, which the build itself runs.
        statements: 94,
        branches: 86,
        functions: 95,
        lines: 93,
        '.vitepress/theme/components/**/*.vue': { statements: 98, branches: 90, functions: 97, lines: 98 },
        '.vitepress/theme/components/**/*.ts': { statements: 99, branches: 88, functions: 99, lines: 99 },
        '.vitepress/theme/*.ts': { statements: 90, branches: 90, functions: 75, lines: 90 },
        '.vitepress/data/*.ts': { statements: 100, branches: 96, functions: 100, lines: 100 },
        '.vitepress/scripts/generate.mts': { statements: 97, branches: 94, functions: 100, lines: 96 },
        'site/{client,theme}/*.ts': { statements: 100, branches: 92, functions: 100, lines: 100 },
        'scripts/site/*.ts': { statements: 97, branches: 93, functions: 95, lines: 97 },
        'checks/*.{ts,mts}': { statements: 98, branches: 86, functions: 100, lines: 97 },
      },
    },
  },
})
