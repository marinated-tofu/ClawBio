import mdx from '@astrojs/mdx'
import vue from '@astrojs/vue'
import { defineConfig } from 'astro/config'
import type { Plugin } from 'vite'
import { markdown } from './src/markdown/index.ts'
import { BASE, SITE } from './src/site.ts'
import { vitepressTheme } from './src/theme/vitepress.ts'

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

const noExternal = ['vitepress', '@vueuse/core']

export default defineConfig({
  site: SITE,
  base: BASE,
  outDir: './.output',
  // Where the dev server and the tests look for the content that `astro sync` reads.
  cacheDir: './.astro',
  build: { format: 'preserve', assets: 'assets' },
  prefetch: { prefetchAll: true, defaultStrategy: 'hover' },
  scopedStyleStrategy: 'class',
  markdown,
  integrations: [mdx(), vue({ appEntrypoint: '/src/theme/app.ts', features: { optionsAPI: false } })],
  vite: {
    plugins: [vueForProduction, vitepressTheme()],
    environments: { prerender: { resolve: { noExternal } }, ssr: { resolve: { noExternal } } },
    build: { assetsInlineLimit: (file) => (/\.woff2?$/u.test(file) ? false : undefined) },
  },
})
