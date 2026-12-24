import vue from '@astrojs/vue'
import { defineConfig } from 'astro/config'
import { base } from './.vitepress/one-site.ts'
import { clawbio } from './scripts/site/integration.ts'

const noExternal = ['vitepress', '@vueuse/core']

export default defineConfig({
  site: 'https://clawbio.ai',
  base,
  srcDir: './site',
  outDir: './.vitepress/dist',
  scopedStyleStrategy: 'class',
  // Folder home/public/ is the site's public folder; the docs' public/ is copied to docs/ (integration.ts).
  publicDir: './home/public',
  // Files docs/usage.html and docs/skills/index.html: the addresses the site has always had.
  build: { format: 'preserve', assets: 'assets' },
  // The next page starts to load when the pointer or the focus reaches its link.
  prefetch: { prefetchAll: true, defaultStrategy: 'hover' },
  server: { port: 5173 },
  integrations: [vue({ appEntrypoint: './site/theme/app.ts' }), clawbio()],
  vite: {
    resolve: { dedupe: ['vue'] },
    // Vite compiles the theme for the build (prerender) and for the development server (ssr).
    environments: { prerender: { resolve: { noExternal } }, ssr: { resolve: { noExternal } } },
    // Font files stay files (the default inlines those under 4 KB into the stylesheet, as base64).
    build: { cssCodeSplit: false, assetsInlineLimit: (file) => (/\.woff2?$/u.test(file) ? false : undefined) },
  },
})
