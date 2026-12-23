// The site's own markdown-it plugins, in the order the config applies them.
import { join } from 'node:path'
import type { MarkdownRenderer } from 'vitepress'
import { clips } from './md-clips.ts'
import { imageSizes } from './md-images.ts'
import { linkRules } from './md-links.ts'
import { rowHeaders } from './md-row-headers.ts'
import { sections } from './md-sections.ts'
import { mermaidFigures } from './mermaid.ts'

/**
 * Row headers for matrix tables, pre-rendered Mermaid diagrams, sized, lazy images, clips, and one rule
 * for links and buttons (md-links.ts), and the landing page's sections (md-sections.ts).
 */
export function sitePlugins(md: MarkdownRenderer): void {
  md.use(rowHeaders)
  md.use(mermaidFigures)
  md.use(linkRules)
  md.use(sections)
  const roots = { repo: join(import.meta.dirname, '../..'), site: join(import.meta.dirname, '..') }
  md.use(imageSizes(roots))
  md.use(clips(roots))
}
