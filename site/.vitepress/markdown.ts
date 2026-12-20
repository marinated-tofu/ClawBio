// The site's own markdown-it plugins, in the order the config applies them.
import { join } from 'node:path'
import type { MarkdownRenderer } from 'vitepress'
import { imageSizes } from './md-images.ts'
import { rowHeaders } from './md-row-headers.ts'
import { mermaidFigures } from './mermaid.ts'
import { codeGroupGroup } from './theme-aria.ts'

/** Row headers for matrix tables, pre-rendered Mermaid diagrams, sized, lazy images, and code groups
 * whose choices are a named radio group. */
export function sitePlugins(md: MarkdownRenderer): void {
  md.use(rowHeaders)
  md.use(mermaidFigures)
  md.use(imageSizes({ repo: join(import.meta.dirname, '../..'), site: join(import.meta.dirname, '..') }))
  codeGroupGroup(md)
}
