// What the build adds to the finished pages: the search index, the sitemap, and the site as Markdown
// for language models (llms.txt, llms-full.txt and a .md file beside each page).
import { globSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import type { DefaultTheme } from 'vitepress'
import { close, createIndex } from 'pagefind'
import { base, facts, sidebar } from '../../.vitepress/one-site.ts'
import { prune } from '../../.vitepress/prune-tokens.ts'
import type { PageData } from './pages.ts'

const ORIGIN = 'https://clawbio.ai'

/** A page's address under the base: `docs/usage`, `docs/skills/`. */
const addressOf = (path: string): string => path.replace(/(?:^|(?<=\/))index$/u, '')

/** The pages that search engines may list. */
export function sitemap(pages: readonly PageData[]): string {
  const urls = pages
    .filter((page) => page.path !== '404' && page.searched)
    .map(({ path }) => `<url><loc>${ORIGIN}${base}${addressOf(path)}</loc></url>`)
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls.join('\n')}
</urlset>
`
}

function withoutComponents(text: string): string {
  return text
    .replaceAll(/<(script|style)\b[\s\S]*?<\/\1>/gu, '')
    .replaceAll(/<\/?(?:[A-Z]\w*|template)\b(?:"[^"]*"|'[^']*'|[^>"'])*>/gu, '')
    .replaceAll(/[ \t]*\{(?:[.#][\w-]+|\w+="[^"]*")(?:\s+(?:[.#][\w-]+|\w+="[^"]*"))*\}/gu, '')
}

/**
 * A page's Markdown for a reader without the site: without its front matter, its imports, its components'
 * tags and the classes on its headings and links. Code blocks stay as they are.
 */
export function plainMarkdown(source: string): string {
  const body = source.replace(/^---\n[\s\S]*?\n---\n/u, '')
  const parts = body.split(/^(?=(?:```|~~~))|(?<=^(?:```|~~~)\n)/gmu)
  let inCode = false
  return parts
    .map((part) => {
      const isFence = /^(?:```|~~~)/u.test(part)
      const text = inCode || isFence ? part : withoutComponents(part)
      if (isFence) {
        inCode = !/\n(?:```|~~~)\n?$/u.test(part) && !inCode
      }
      return text
    })
    .join('')
    .replaceAll(/\n{3,}/gu, '\n\n')
    .trim()
}

const urlOf = (page: PageData): string => `${ORIGIN}${base}${page.markdown ?? ''}`

function copyOf(page: PageData, source: string): string {
  const about = page.description === '' ? '' : `description: ${JSON.stringify(page.description)}\n`
  return `---\nurl: ${urlOf(page)}\n${about}---\n${plainMarkdown(source)}\n`
}

/** One line of the table of contents. */
const line = (page: PageData): string =>
  `- [${page.title}](${urlOf(page)})${page.description === '' ? '' : `: ${page.description.replaceAll(/\s+/gu, ' ')}`}`

/** The table of contents: the pages under the sidebar's headings, each once, then the others. */
export function contents(bar: DefaultTheme.SidebarMulti, pages: readonly PageData[]): string {
  const left = new Map(pages.map((page) => [`/${addressOf(page.path)}`, page]))
  const list = (items: readonly DefaultTheme.SidebarItem[], depth: number): string[] =>
    items.flatMap((item) => {
      if (item.items) {
        const lines = list(item.items, depth + 1)
        return lines.length > 0 ? ['', `${'#'.repeat(depth)} ${item.text ?? ''}`, '', ...lines] : []
      }
      const page = left.get(item.link ?? '')
      left.delete(item.link ?? '')
      return page ? [line(page)] : []
    })
  const sections = Object.values(bar).flatMap((part) => list(Array.isArray(part) ? part : part.items, 3))
  return [...sections, '', '### Other', '', ...[...left.values()].map((page) => line(page))]
    .join('\n')
    .replaceAll(/\n{3,}/gu, '\n\n')
    .trim()
}

/** Writes the site as Markdown. `read` gives a page's source. */
export function writeLlms(dist: string, pages: readonly PageData[], read: (page: PageData) => string): void {
  const listed = pages.filter((page) => page.markdown !== undefined)
  const copies = listed.map((page) => copyOf(page, read(page)))
  for (const [i, page] of listed.entries()) {
    const file = join(dist, page.markdown ?? '')
    mkdirSync(dirname(file), { recursive: true })
    writeFileSync(file, copies[i] ?? '')
  }
  const about = `Bioinformatics-native AI agent skill library with ${String(facts.skillCount)} skills.`
  writeFileSync(
    join(dist, 'llms.txt'),
    `# ClawBio\n\n> ${about}\n\n## Table of Contents\n\n${contents(sidebar, listed)}\n`,
  )
  writeFileSync(join(dist, 'llms-full.txt'), copies.join('\n'))
}

/** Writes Pagefind's index of the text of every page (the part that the layout marks for it). */
export async function writeSearchIndex(dist: string): Promise<number> {
  const { index, errors } = await createIndex()
  if (!index) {
    throw new Error(`Pagefind: ${errors.join(', ')}`)
  }
  const added = await index.addDirectory({ path: dist })
  const written = await index.writeFiles({ outputPath: join(dist, 'pagefind') })
  await close()
  const failures = [...added.errors, ...written.errors]
  if (failures.length > 0) {
    throw new Error(`Pagefind: ${failures.join(', ')}`)
  }
  return added.page_count
}

/** Drops the design tokens that no built file reads. */
export function pruneStylesheets(dist: string): void {
  const read = (file: string): string => readFileSync(join(dist, file), 'utf8')
  const sheets = globSync('assets/**/*.css', { cwd: dist })
  const rest = globSync(['assets/**/*.js', '**/*.html'], { cwd: dist, exclude: ['docs/presentations/**'] })
  const pruned = prune(
    sheets.map((file) => read(file)),
    rest.map((file) => read(file)),
  )
  for (const [i, file] of sheets.entries()) {
    writeFileSync(join(dist, file), pruned[i] ?? '')
  }
}

/**
 * Valid HTML: Vue notes the scope of a component that holds itself (the outline) twice and leaves empty
 * styles, markdown-it has a long form of a ticked box, and Astro puts a <style> in the text of a page
 * with live parts (its one rule is in styles.css). The stylesheet is preloaded: browsers then fetch it
 * before the fonts and the script, and draw the page sooner.
 */
export const tidy = (html: string): string =>
  html
    .replaceAll(/( data-v-[\da-f]{8})(?=[^<>]*\1\b)/gu, '')
    .replaceAll(/<style>astro-island[^<]*\{display:contents\}<\/style>/gu, '')
    .replaceAll(/(<[a-z][^<>]*) style=""/gu, '$1')
    .replaceAll(/(<link [^<>]*) crossorigin=""/gu, '$1 crossorigin')
    .replaceAll(/ (checked|disabled)="\1"(?=[^<>]*>)/gu, ' $1')
    .replaceAll(/<link rel="stylesheet" href="([^"]+)">/gu, '<link rel="preload" as="style" href="$1">$&')

/** Everything, once Astro has written the pages. */
export async function finish(dist: string, root: string, pages: readonly PageData[]): Promise<number> {
  const real = pages.filter((page) => page.file !== '')
  writeFileSync(join(dist, 'sitemap.xml'), sitemap(real))
  writeLlms(dist, real, ({ file }) => readFileSync(join(root, file), 'utf8'))
  for (const { path } of pages) {
    const file = join(dist, `${path}.html`)
    writeFileSync(file, tidy(readFileSync(file, 'utf8')))
  }
  const count = await writeSearchIndex(dist)
  return count
}
