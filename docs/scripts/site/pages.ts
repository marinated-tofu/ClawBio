// Every Markdown page of the site as data; compile.ts turns each into an Astro page.
import { globSync, readFileSync } from 'node:fs'
import { join, matchesGlob } from 'node:path'
import type { HeadConfig, MarkdownEnv, MarkdownRenderer } from 'vitepress'
import { UNBUILT, base, firstParagraph, isDocsPage, rewrite, rootPageHead } from '../../.vitepress/one-site.ts'
import { TITLE, head } from '../../.vitepress/site-data.ts'

/** The docs/ folder: the Markdown's root. */
export const ROOT = join(import.meta.dirname, '../..')

/** What the build reads of a page's front matter (checks/front-matter.schema.json has all of it). */
type Text = 'description' | 'lang' | 'layout' | 'pageClass' | 'source' | 'title'
type FrontMatter = Partial<Record<Text, string>> & Record<string, unknown> & { readonly head?: HeadConfig[] }

/** What the layout reads of a page (Page.astro): plain data, so that it can be written to a file. */
export interface PageData extends Record<'title' | 'description' | 'lang', string> {
  /** The path of its HTML file, without .html (`docs/usage`), and its address under the base (`docs/skills/`). */
  readonly path: string
  readonly address: string
  /** The repository file that its "Edit this page" link opens, and the address of its Markdown copy (finish.ts). */
  readonly source: string
  readonly markdown?: string
  /** The text of <title>. */
  readonly heading: string
  readonly frontmatter: FrontMatter
  readonly headers: NonNullable<MarkdownEnv['headers']>
  /** Whether the search finds it. */
  readonly searched: boolean
}
/** With its file, its tags for the <head>, its body (HTML with Vue's components and {{ }} in it) and its <script setup>. */
export interface Page extends PageData, Record<'file' | 'html' | 'script', string> {
  readonly head: HeadConfig[]
}

const OUTSIDE = new Set(['node_modules', '.vitepress', '.output', 'public', 'site', 'test-results'])

/** The pages' Markdown files, relative to docs/. */
export const pageFiles = (): string[] =>
  globSync('**/*.md', { cwd: ROOT, exclude: (name) => OUTSIDE.has(name) })
    .filter((file) => !UNBUILT.some((pattern) => matchesGlob(file, pattern)))
    .toSorted()

/** The root pages (home/*.md) are docs pages with their section's sidebar; those in bands or with a layout of their own have none. */
function rootFrontmatter(own: FrontMatter): FrontMatter {
  const { layout = 'doc', sections } = own
  const pageClass = ['cb-root-page', own.pageClass ?? [], sections === true ? 'cb-home' : []].flat().join(' ')
  const bare = sections === true || layout !== 'doc' ? { sidebar: false, aside: false, outline: false } : {}
  return { ...own, layout, pageClass, editLink: false, ...bare }
}

/** The site's tags, then the page's own; a page's own <meta name="x"> replaces the site's. */
function mergeHead(tags: readonly HeadConfig[]): HeadConfig[] {
  const named = tags.map((tag, i) => [(tag[0] === 'meta' && (tag[1]['name'] ?? tag[1]['property'])) || i, tag] as const)
  return [...new Map(named).values()]
}

/** What Markdown leaves open: no space between paragraphs on a line, the base of pictures and the name of a code group. */
const complete = (html: string): string =>
  html
    .replaceAll('</p>\n', '</p>')
    .replaceAll(/(?<=<(?:img|video|source|track)\b[^>]*?\s(?:src|poster)=")(?:\/(?!\/)|(?:\.\.\/)+(?=img\/))/gu, base)
    .replaceAll(
      '<div class="vp-code-group"><div class="tabs">',
      '<div class="vp-code-group"><div class="tabs" role="radiogroup" aria-label="Versions of this code">',
    )

export async function renderPage(md: MarkdownRenderer, file: string): Promise<Page> {
  const realPath = join(ROOT, file)
  const path = rewrite(file).replace(/\.md$/u, '')
  const env: MarkdownEnv = { path: realPath, realPath, relativePath: `${path}.md`, cleanUrls: true }
  const html = complete(await md.renderAsync(readFileSync(realPath, 'utf8'), env))
  const isDocs = isDocsPage(env)
  const own: FrontMatter = env.frontmatter ?? {}
  const title = own.title ?? env.title ?? ''
  const tags = mergeHead([...head, ...(own.head ?? []), ...rootPageHead(`${path}.md`)])
  return {
    path,
    address: path.replace(/(?:^|(?<=\/))index$/u, ''),
    file,
    source: own.source ?? `docs/${file}`,
    title,
    heading: isDocs && title !== TITLE ? `${title} | ${TITLE}` : title,
    description: own.description ?? (isDocs ? firstParagraph(realPath) : ''),
    lang: own.lang ?? 'en-GB',
    frontmatter: isDocs ? own : rootFrontmatter(own),
    headers: env.headers ?? [],
    head: tags,
    searched: !tags.some(([, attrs]) => attrs['content'] === 'noindex'),
    ...(path === 'index' || path === '404' ? {} : { markdown: `${path.replace(/\/index$/u, '')}.md` }),
    html,
    script: env.sfcBlocks?.scriptSetup?.contentStripped.trim() ?? '',
  }
}
