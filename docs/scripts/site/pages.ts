// Every Markdown page of the site as data: its address, its front matter, its <head> and its body as
// HTML. The integration (integration.ts) turns each into an Astro page.
import { existsSync, globSync, readFileSync } from 'node:fs'
import { join, matchesGlob, posix } from 'node:path'
import type { HeadConfig, MarkdownEnv, MarkdownRenderer } from 'vitepress'
import { UNBUILT, base, firstParagraph, isDocsPage, rewrite, rootPageHead } from '../../.vitepress/one-site.ts'
import { TITLE, head } from '../../.vitepress/site-data.ts'

/** The docs/ folder: the Markdown's root. */
export const ROOT = join(import.meta.dirname, '../..')

/** A page as the layout reads it (Page.astro): plain data, so that it can be written to a file. */
export interface PageData {
  /** The address without the base and .html: `docs/usage`, `benchmarks/index`. */
  path: string
  /** The file it is built from, in docs/, and the repository file its "Edit this page" link opens. */
  file: string
  source: string
  title: string
  /** The text of <title>. */
  heading: string
  description: string
  lang: string
  frontmatter: Record<string, unknown>
  /** Whether the search finds it. */
  searched: boolean
  /** Its first screen sets italic text, whose font then loads early. */
  italic: boolean
  /** The address of its Markdown copy (finish.ts). */
  markdown: string | undefined
}

export interface Page extends PageData {
  /** Its tags for the <head>, besides those of every page (Page.astro). */
  head: HeadConfig[]
  /** The body, as VitePress' Markdown renders it: HTML with Vue's components and {{ }} in it. */
  html: string
  /** The body of its <script setup>, if it has one. */
  script: string
}

/** The pages' Markdown files, relative to docs/. */
export const pageFiles = (): string[] =>
  globSync('**/*.md', {
    cwd: ROOT,
    exclude: (name) => ['node_modules', '.vitepress', '.output', 'public', 'site', 'test-results'].includes(name),
  })
    .map((file) => file.replaceAll('\\', '/'))
    .filter((file) => !UNBUILT.some((pattern) => matchesGlob(file, pattern)))
    .toSorted()

/** The root pages (home/*.md) are docs pages with their section's sidebar; two kinds have none (front matter). */
function rootFrontmatter(own: Record<string, unknown>): Record<string, unknown> {
  // The landing page and the Events page are laid out in full-width bands (md-sections.ts).
  const bands = own['sections'] === true
  const layout = own['layout'] ?? 'doc'
  const classes = ['cb-root-page', own['pageClass'], bands ? 'cb-home' : '']
  return {
    ...own,
    layout,
    pageClass: classes.filter((name) => typeof name === 'string' && name !== '').join(' '),
    editLink: false,
    ...(layout !== 'doc' || bands ? { sidebar: false, aside: false, outline: false } : {}),
  }
}

/** A text setting of the front matter. */
const textOf = (value: unknown): string | undefined => (typeof value === 'string' ? value : undefined)

/** What makes two tags the same one: a page's own <meta name="x"> replaces the site's. */
function tagKey([tag, attrs]: HeadConfig): string | undefined {
  const name = tag === 'meta' ? (attrs['name'] ?? attrs['property']) : undefined
  return name === undefined ? undefined : `${tag} ${name}`
}

/** The site's tags, then the page's own; of two with one name, the page's. */
function mergeHead(site: readonly HeadConfig[], page: readonly HeadConfig[]): HeadConfig[] {
  const own = new Set(page.map((tag) => tagKey(tag)).filter((key) => key !== undefined))
  return [...site.filter((tag) => !own.has(tagKey(tag) ?? '')), ...page]
}

/** Links to pages that do not exist, as `file: link`. */
function deadLinks(file: string, path: string, links: readonly string[], known: ReadonlySet<string>): string[] {
  return links
    .filter((link) => {
      const url = decodeURI(link.replace(/[?#].*$/u, '').replace(/\.(?:html|md)$/u, ''))
      const to = url.startsWith('/') ? url.slice(1) : posix.join(posix.dirname(path), url)
      const page = to === '' || to.endsWith('/') ? `${to}index` : to
      const inPublic = existsSync(join(ROOT, 'home/public', to)) || existsSync(join(ROOT, 'public', to.slice(5)))
      return !known.has(page) && !known.has(`${page}/index`) && !inPublic
    })
    .map((link) => `${file}: ${link}`)
}

/** Pages whose first screen sets italic text (a release's title, the definition's citation). */
const ITALIC_FIRST = new Set(['definitions/index', 'releases/v0.7.0/index'])

/** What a host shows for an address without a page. */
const NOT_FOUND: Page = {
  path: '404',
  file: '',
  source: '',
  title: '404',
  heading: `404 | ${TITLE}`,
  description: 'Not Found',
  lang: 'en-GB',
  frontmatter: {},
  searched: false,
  head,
  italic: false,
  markdown: undefined,
  html: '',
  script: '',
}

const pathOf = (file: string): string => rewrite(file).replace(/\.md$/u, '')

/** Root-relative pictures and clips, under the folder the site is served from (its links already are). */
const withBase = (html: string): string =>
  html.replaceAll(/(?<=<(?:img|video|source|track)\b[^>]*?\s(?:src|poster)=")\/(?!\/)/gu, base)

/** Each code group's choices as one named group of radio buttons. */
const nameCodeGroups = (html: string): string =>
  html.replaceAll(
    '<div class="vp-code-group"><div class="tabs">',
    '<div class="vp-code-group"><div class="tabs" role="radiogroup" aria-label="Versions of this code">',
  )

/** Renders one page. */
export async function renderPage(md: MarkdownRenderer, file: string, known: ReadonlySet<string>): Promise<Page> {
  const realPath = join(ROOT, file)
  const path = pathOf(file)
  const env: MarkdownEnv = { path: realPath, realPath, relativePath: `${path}.md`, cleanUrls: true }
  const html = nameCodeGroups(withBase(await md.renderAsync(readFileSync(realPath, 'utf8'), env)))
  const dead = deadLinks(file, path, env.links ?? [], known)
  if (dead.length > 0) {
    throw new Error(`Dead links:\n  ${dead.join('\n  ')}`)
  }
  const docs = isDocsPage(env)
  const own = env.frontmatter ?? {}
  const frontmatter = docs ? own : rootFrontmatter(own)
  const title = textOf(own['title']) ?? env.title ?? ''
  const tags = mergeHead(head, [...((own['head'] as HeadConfig[] | undefined) ?? []), ...rootPageHead(`${path}.md`)])
  return {
    path,
    file,
    source: textOf(own['source']) ?? `docs/${file}`,
    title,
    heading: docs && title !== TITLE ? `${title} | ${TITLE}` : title,
    description: textOf(own['description']) ?? (docs ? firstParagraph(realPath) : ''),
    lang: textOf(own['lang']) ?? 'en-GB',
    frontmatter,
    searched: !tags.some(([, attrs]) => attrs['content'] === 'noindex'),
    head: tags,
    italic: ITALIC_FIRST.has(path),
    markdown: path === 'index' ? undefined : `${path.replace(/\/index$/u, '')}.md`,
    html,
    script: env.sfcBlocks?.scriptSetup?.contentStripped.trim() ?? '',
  }
}

/** Renders every page, and the one for a missing address. */
export async function renderPages(md: MarkdownRenderer): Promise<Page[]> {
  const files = pageFiles()
  const known = new Set(files.map((file) => pathOf(file)))
  const pages = await Promise.all(files.map((file) => renderPage(md, file, known)))
  return [...pages, NOT_FOUND]
}
