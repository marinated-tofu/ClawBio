// Turns the site's Markdown into Astro pages (site/pages/) and Vue components (site/generated/).
import { existsSync, globSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { siteMarkdown } from '../../.vitepress/markdown-config.ts'
import { prerenderDiagrams } from '../../.vitepress/mermaid.ts'
import { ROOT, renderPages } from './pages.ts'
import type { Page } from './pages.ts'
import { pageOutput } from './template.ts'

/** Writes an Astro page for each Markdown file. */
export async function writePages(): Promise<Page[]> {
  await prerenderDiagrams(ROOT)
  const pages = await renderPages(await siteMarkdown())
  const outputs = new Map(pages.flatMap((page) => pageOutput(page)).map(({ path, text }) => [path, text]))
  for (const file of globSync('site/{pages,generated}/**/*.{astro,vue}', { cwd: ROOT })) {
    if (!outputs.has(file)) {
      rmSync(join(ROOT, file))
    }
  }
  for (const [path, text] of outputs) {
    const file = join(ROOT, path)
    // An untouched file keeps its date, so that the development server compiles only what changed.
    if (!existsSync(file) || readFileSync(file, 'utf8') !== text) {
      mkdirSync(dirname(file), { recursive: true })
      writeFileSync(file, text)
    }
  }
  return pages
}
