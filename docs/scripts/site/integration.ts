// The site's own steps: turns the Markdown into pages before the Astro build, and finishes the output after it.
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { AstroIntegration } from 'astro'
import { siteMarkdown } from '../../.vitepress/markdown-config.ts'
import { prerenderDiagrams } from '../../.vitepress/mermaid.ts'
import { astroPage } from './compile.ts'
import { finish } from './finish.ts'
import { ROOT, pageFiles, renderPage } from './pages.ts'
import { sitePlugins } from './vite.ts'

const PAGES = join(ROOT, 'site/pages')

export function clawbio(): AstroIntegration {
  let pages: Awaited<ReturnType<typeof renderPage>>[] = []
  return {
    name: 'clawbio',
    hooks: {
      'astro:config:setup': async ({ addWatchFile, injectScript, updateConfig }) => {
        await prerenderDiagrams(ROOT)
        const md = await siteMarkdown()
        pages = await Promise.all(pageFiles().map((file) => renderPage(md, file)))
        rmSync(PAGES, { recursive: true, force: true })
        for (const page of pages) {
          const file = join(PAGES, `${page.path}.astro`)
          mkdirSync(dirname(file), { recursive: true })
          writeFileSync(file, astroPage(page))
          // The development server starts again when its Markdown changes.
          addWatchFile(join(ROOT, page.file))
        }
        injectScript('page', `import '/site/client/main.ts'`)
        updateConfig({ vite: { plugins: sitePlugins(pages.map(({ html }) => html).join('\n')) } })
      },
      'astro:build:done': ({ dir }) => {
        finish(fileURLToPath(dir), pages)
      },
    },
  }
}
