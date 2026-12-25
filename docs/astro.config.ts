import mdx from '@astrojs/mdx'
import vue from '@astrojs/vue'
import { defineConfig } from 'astro/config'
import { markdown } from './src/markdown/index.ts'
import { BASE, SITE } from './src/site.ts'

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
  integrations: [mdx(), vue()],
  vite: {
    // Font files stay files (the default inlines those under 4 KB into the stylesheet, as base64).
    build: { assetsInlineLimit: (file) => (/\.woff2?$/u.test(file) ? false : undefined) },
  },
})
