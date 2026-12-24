// The site's own markdown-it plugins, in the order the config applies them.
import { join } from 'node:path'
import type { MarkdownRenderer } from 'vitepress'
import { clips } from './md-clips.ts'
import { imageSizes } from './md-images.ts'
import { lists } from './md-lists.ts'
import { linkRules } from './md-links.ts'
import { rowHeaders } from './md-row-headers.ts'
import { quotes } from './md-quotes.ts'
import { sections } from './md-sections.ts'
import { mermaidFigures } from './mermaid.ts'

export { NEW_TAB_WORDS } from './md-links.ts'

/** A copy button's words: read out, and shown on the landing page's wide ones (styles.css). */
function copyWords(md: MarkdownRenderer): void {
  const { fence } = md.renderer.rules
  md.renderer.rules['fence'] = (tokens, idx, opts, env, self) => {
    const { relativePath } = env as { relativePath?: string }
    const html = fence ? fence(tokens, idx, opts, env, self) : self.renderToken(tokens, idx, opts)
    const landing = relativePath === 'index.md' || relativePath === 'home/index.md'
    const words = landing ? '<span class="word">Copy</span>' : '<span class="visually-hidden">Copy code</span>'
    return html.replace(
      /<button (?<attrs>[^>]*class="copy"[^>]*)><\/button>/u,
      `<button type="button" $<attrs>>${words}</button>`,
    )
  }
}

/**
 * Row headers for matrix tables, pre-rendered Mermaid diagrams, sized, lazy images, clips, one rule
 * for numbered lists (md-lists.ts), one for quotations and notes (md-quotes.ts), one for links and buttons (md-links.ts), the landing page's
 * sections (md-sections.ts) and the word on its copy buttons.
 */
export function sitePlugins(md: MarkdownRenderer): void {
  md.use(rowHeaders)
  md.use(mermaidFigures)
  md.use(linkRules)
  md.use(sections)
  md.use(lists)
  md.use(quotes)
  md.use(copyWords)
  const roots = { repo: join(import.meta.dirname, '../..'), site: join(import.meta.dirname, '..') }
  md.use(imageSizes(roots))
  md.use(clips(roots))
}
