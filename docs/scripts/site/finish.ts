// What the build adds to the finished pages: the sitemap, llms.txt, llms-full.txt and a .md file beside each page.
import { globSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import type { DefaultTheme } from 'vitepress'
import { base, copyDocsPublic, facts, sidebar } from '../../.vitepress/one-site.ts'
import { prune } from '../../.vitepress/prune-tokens.ts'
import { ROOT } from './pages.ts'
import type { Page, PageData } from './pages.ts'

const SITE = `https://clawbio.ai${base}`

/** The pages that search engines may list. */
export const sitemap = (pages: readonly PageData[]): string => `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${pages
  .filter(({ searched }) => searched)
  .map(({ address }) => `<url><loc>${SITE}${address}</loc></url>`)
  .join('\n')}
</urlset>
`

/** Code blocks, which stay; then what only the site reads: front matter, scripts, components' tags, and classes. */
const SITE_ONLY =
  /(^(`{3,}|~{3,})[\s\S]*?^\2$)|(?<![\s\S])---\n[\s\S]*?\n---\n|<(script|style)\b[\s\S]*?<\/\3>|<\/?(?:[A-Z]\w*|template)\b(?:"[^"]*"|'[^']*'|[^>"'])*>|[ \t]*\{(?:\s*(?:[.#][\w-]+|\w+="[^"]*"))+\}/gmu

/** A page's Markdown for a reader without the site. */
export const plainMarkdown = (source: string): string =>
  source
    .replaceAll(SITE_ONLY, (_, code: string | undefined) => code ?? '')
    .replaceAll(/\n{3,}/gu, '\n\n')
    .trim()

/** The table of contents: the pages under the sidebar's headings, each once, then the others. */
export function contents(bar: DefaultTheme.SidebarMulti, pages: readonly PageData[]): string {
  const left = new Map(
    pages.map(({ address, title, markdown = '', description }) => [
      `/${address}`,
      `- [${title}](${SITE}${markdown})${description === '' ? '' : `: ${description.replaceAll(/\s+/gu, ' ')}`}`,
    ]),
  )
  const list = (items: readonly DefaultTheme.SidebarItem[], depth: number): string[] =>
    items.flatMap(({ text = '', link = '', items: inner }) => {
      if (inner) {
        const lines = list(inner, depth + 1)
        return lines.length > 0 ? ['', `${'#'.repeat(depth)} ${text}`, '', ...lines] : []
      }
      const line = left.get(link)
      left.delete(link)
      return line === undefined ? [] : [line]
    })
  const sections = Object.values(bar).flatMap((part) => list(Array.isArray(part) ? part : part.items, 3))
  return [...sections, '', '### Other', '', ...left.values()]
    .join('\n')
    .replaceAll(/\n{3,}/gu, '\n\n')
    .trim()
}

function writeMarkdown(dist: string, pages: readonly Page[]): void {
  const listed = pages.filter(({ markdown }) => markdown !== undefined)
  const copies = listed.map(({ file, markdown = '', description }) => {
    const about = description === '' ? '' : `description: ${JSON.stringify(description)}\n`
    const text = `---\nurl: ${SITE}${markdown}\n${about}---\n${plainMarkdown(readFileSync(join(ROOT, file), 'utf8'))}\n`
    writeFileSync(join(dist, markdown), text)
    return text
  })
  const about = `> Bioinformatics-native AI agent skill library with ${String(facts.skillCount)} skills.`
  const index = ['# ClawBio', about, '## Table of Contents', contents(sidebar, listed)].join('\n\n')
  writeFileSync(join(dist, 'llms.txt'), `${index}\n`)
  writeFileSync(join(dist, 'llms-full.txt'), copies.join('\n'))
}

/** Drops the design tokens that no built file reads. */
export function pruneStylesheets(dist: string): void {
  const [sheets = [], rest = []] = [['assets/**/*.css'], ['assets/**/*.js', '**/*.html']].map((files) =>
    globSync(files, { cwd: dist, exclude: ['docs/presentations/**'] }).map((file) => join(dist, file)),
  )
  const [styles = [], others = []] = [sheets, rest].map((files) => files.map((file) => readFileSync(file, 'utf8')))
  for (const [i, css] of prune(styles, others).entries()) {
    writeFileSync(sheets[i] ?? '', css)
  }
}

/**
 * Valid HTML, without doubled scopes, empty styles, closed void elements and a <style> in the text (its one
 * rule is in styles.css). A preload has browsers fetch the stylesheet first, and draw the page sooner.
 */
export const tidy = (html: string): string =>
  html
    .replaceAll(/( data-v-[\da-f]{8})(?=[^<>]*\1\b)/gu, '')
    .replaceAll(/<style>astro-island[^<]*\{display:contents\}<\/style>/gu, '')
    .replaceAll(/(<[a-z][^<>]*) style=""/gu, '$1')
    .replaceAll(/(<(?:br|col|hr|img|input|link|meta|source|track|wbr)\b[^<>]*?)\s*\/>/gu, '$1>')
    .replaceAll(/(<link [^<>]*) crossorigin=""/gu, '$1 crossorigin')
    .replaceAll(/ (checked|disabled)="\1"(?=[^<>]*>)/gu, ' $1')
    .replaceAll(/<link rel="stylesheet" href="([^"]+)">/gu, '<link rel="preload" as="style" href="$1">$&')

/** Everything, once Astro has written the pages. */
export function finish(dist: string, pages: readonly Page[]): void {
  copyDocsPublic(dist)
  pruneStylesheets(dist)
  writeFileSync(join(dist, 'sitemap.xml'), sitemap(pages))
  writeMarkdown(dist, pages)
  for (const { path } of pages) {
    const file = join(dist, `${path}.html`)
    writeFileSync(file, tidy(readFileSync(file, 'utf8')))
  }
}
