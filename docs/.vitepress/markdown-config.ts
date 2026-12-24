// The site's Markdown: markdown-it with the site's plugins, as a page is rendered to HTML (pages.ts).
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import type { MarkdownRenderer } from 'vitepress'
import { groupIconMdPlugin } from 'vitepress-plugin-group-icons'
import { tabsMarkdownPlugin } from 'vitepress-plugin-tabs'
import { sitePlugins } from './markdown.ts'
import { PUBLIC, base, facts, intoDocs, isDocsPage, onLinkOpen, repoLinksPlugin, rewriteRepoHrefs } from './one-site.ts'

/** Replaces `{{ facts.<key> }}` with the generated value; an unknown key fails the build. */
const fillFacts = (text: string): string =>
  text.replaceAll(/\{\{\s*facts\.(\w+)\s*\}\}/gu, (_, key: string) => {
    if (!(key in facts)) {
      throw new Error(`Unknown fact "${key}" (see .vitepress/generated/facts.json)`)
    }
    return String(facts[key as keyof typeof facts])
  })

/** True when a root-relative URL names a file or folder in public/ (decks, slides, data), not a page. */
const isPublic = (url: string): boolean => {
  const path = url.replace(/[?#].*$/u, '')
  return path.startsWith('/') && !path.startsWith('//') && existsSync(join(PUBLIC, decodeURI(path)))
}

/** Raw HTML links get the base (and on docs pages docs/) prefixed (VitePress only rebases Markdown links). */
const rebase = (html: string, docs: boolean): string =>
  html.replaceAll(/<a\b([^>]*?)\bhref="(\/(?!\/)[^"]*)"/gu, (_, pre: string, url: string) => {
    const target = isPublic(url) && !/\btarget=/u.test(pre) ? ' target="_self"' : ''
    return `<a${pre}href="${base}${(docs ? intoDocs(url) : url).slice(1)}"${target}`
  })

/**
 * A docs page's root-relative image and clip sources point into the docs' public/ folder as /docs/<file>;
 * the clawbio:docs-public plugin keeps that URL (under the base) rather than bundling a copy.
 */
const rebaseImages = (html: string): string =>
  html.replaceAll(/(?<=<(?:img|video)\b[^>]*?\s(?:src|poster)=")\/(?!\/|docs\/)/gu, '/docs/')

/** The site's plugins and rules, in the order they apply. */
function configure(md: MarkdownRenderer): void {
  md.use(groupIconMdPlugin)
  md.use(tabsMarkdownPlugin)
  sitePlugins(md)
  repoLinksPlugin(md)
  // A code block without a language is plain text.
  md.core.ruler.push('clawbio_plain_code', (state) => {
    for (const token of state.tokens.filter((t) => t.type === 'fence' && t.info.trim() === '')) {
      token.info = 'text'
    }
  })
  // The root pages' headings keep their ids but get no permalink (clawbio.ai never showed one).
  md.core.ruler.after('anchor', 'clawbio_root_anchors', (state) => {
    if (isDocsPage(state.env)) {
      return
    }
    for (const token of state.tokens) {
      const kids = token.children ?? []
      const start = kids.findIndex((t) => t.type === 'link_open' && t.attrGet('class') === 'header-anchor')
      if (start !== -1) {
        const end = kids.findIndex((t, i) => i > start && t.type === 'link_close')
        kids.splice(start, end - start + 1)
      }
    }
  })
  // `{{ facts.pythonMin }}` anywhere in a page, code blocks included, becomes the value from
  // generated/facts.json (pyproject.toml, catalog.json), so pages never hand-type them.
  md.core.ruler.push('clawbio_facts', (state) => {
    for (const token of state.tokens) {
      for (const t of [token, ...(token.children ?? [])]) {
        if (t.content.includes('{{')) {
          t.content = fillFacts(t.content)
        }
      }
    }
  })
  // Decks, slides and data files live in public/. Links to them must skip the SPA router
  // and VitePress' .html -> clean-URL rewrite, so they get target="_self" (VitePress then
  // only prefixes the base). Raw HTML (cards, buttons) gets the base prefixed here too.
  // A docs page's root-relative links are written from the docs' root, so they move under docs/.
  onLinkOpen(md, (link, href, env) => {
    if (isPublic(href) && link.attrGet('target') === null) {
      link.attrSet('target', '_self')
    }
    if (isDocsPage(env)) {
      link.attrSet('href', intoDocs(href))
    }
  })
  const { image } = md.renderer.rules
  if (image) {
    md.renderer.rules['image'] = (tokens, idx, opts, env, self) => {
      const html = image(tokens, idx, opts, env, self)
      return isDocsPage(env) ? rebaseImages(html) : html
    }
  }
  for (const rule of ['html_block', 'html_inline'] as const) {
    const orig = md.renderer.rules[rule]
    if (orig) {
      md.renderer.rules[rule] = (tokens, idx, opts, env, self) => {
        const html = rebase(rewriteRepoHrefs(orig(tokens, idx, opts, env, self)), isDocsPage(env))
        return isDocsPage(env) ? rebaseImages(html) : html
      }
    }
  }
}

/** The renderer every page goes through. */
export const siteMarkdown = (): Promise<MarkdownRenderer> =>
  createMarkdownRenderer(
    join(import.meta.dirname, '..'),
    {
      // GitHub's own high-contrast colours: 7:1 or more on the code block (WCAG 2.2 1.4.6), once
      // its light comments, at 5:1, take the site's quiet text colour.
      theme: { light: 'github-light-high-contrast', dark: 'github-dark-high-contrast' },
      codeTransformers: [
        {
          name: 'clawbio:comment-colour',
          preprocess(_code, options) {
            options.colorReplacements = { 'github-light-high-contrast': { '#66707b': '#484848' } }
          },
        },
      ],
      // The headings that the lists "On this page" show.
      headers: { level: [2, 3] },
      config: configure,
    },
    base,
    console,
    join(import.meta.dirname, '../home/public'),
  )
