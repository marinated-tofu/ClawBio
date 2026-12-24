// The site's own step in the Astro build: turns the Markdown into pages before the build, and
// finishes the output after it.
import { watch } from 'node:fs'
import { fileURLToPath } from 'node:url'
import type { AstroIntegration } from 'astro'
import { copyDocsPublic } from '../../.vitepress/one-site.ts'
import { start } from '../../site/client/dom.ts'
import { finish, pruneStylesheets } from './finish.ts'
import { ROOT } from './pages.ts'
import type { Page } from './pages.ts'
import { sitePlugins } from './vite.ts'
import { writePages } from './write-pages.ts'

export function clawbio(): AstroIntegration {
  let pages: Page[] = []
  return {
    name: 'clawbio',
    hooks: {
      'astro:config:setup': async ({ injectScript, updateConfig }) => {
        injectScript('page', `import '/site/client/main.ts'`)
        pages = await writePages()
        updateConfig({ vite: { plugins: await sitePlugins(() => pages.map(({ html }) => html).join('\n')) } })
      },
      'astro:server:setup': ({ server }) => {
        let timer: NodeJS.Timeout | undefined
        const watcher = watch(ROOT, { recursive: true }, (_event, file) => {
          if (file?.endsWith('.md') === true && !file.startsWith('node_modules')) {
            clearTimeout(timer)
            timer = setTimeout(() => {
              start(async () => {
                await writePages()
                server.ws.send({ type: 'full-reload' })
              })
            }, 100)
          }
        })
        server.httpServer?.once('close', () => {
          watcher.close()
        })
      },
      'astro:build:done': async ({ dir, logger }) => {
        const dist = fileURLToPath(dir)
        copyDocsPublic(dist)
        pruneStylesheets(dist)
        logger.info(`search index of ${String(await finish(dist, ROOT, pages))} pages`)
      },
    },
  }
}
