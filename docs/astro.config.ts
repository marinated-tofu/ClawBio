import mdx from '@astrojs/mdx'
import vue from '@astrojs/vue'
import { defineConfig } from 'astro/config'
import type { Plugin } from 'vite'
import { markdown } from './src/markdown/index.ts'
import { BASE, SITE } from './src/site.ts'

/**
 * Before a build Astro reads the pages with a development server, which leaves the Vue plugin in its development
 * form: larger templates that look every name up as they run. This takes the server off it again.
 */
const vueForProduction: Plugin = {
  name: 'vue-for-production',
  apply: 'build',
  configResolved({ plugins }) {
    const vuePlugin: Plugin<{ options: { devServer?: unknown } }> | undefined = plugins.find(
      (p) => p.name === 'vite:vue',
    )
    delete vuePlugin?.api?.options.devServer
  },
}

export default defineConfig({
  site: SITE,
  base: BASE,
  outDir: './.output',
  // Where the dev server and the tests look for the content that `astro sync` reads.
  cacheDir: './.astro',
  // Files docs/usage.html and docs/skills/index.html: the addresses the site has always had.
  build: { format: 'preserve', assets: 'assets' },
  // The next page starts to load when the pointer or the focus reaches its link.
  prefetch: { prefetchAll: true, defaultStrategy: 'hover' },
  scopedStyleStrategy: 'class',
  markdown,
  // Every component is a <script setup>, so the older way to write one stays out of Vue.
  integrations: [mdx(), vue({ features: { optionsAPI: false } })],
  vite: {
    plugins: [vueForProduction],
    // Font files stay files (the default inlines those under 4 KB into the stylesheet, as base64).
    build: { assetsInlineLimit: (file) => (/\.woff2?$/u.test(file) ? false : undefined) },
  },
})
