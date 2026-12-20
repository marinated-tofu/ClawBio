// The one navigation (.vitepress/nav.ts): every page of the site is in exactly one section, and the
// top bar, its dropdown and the sidebar name the same sections and groups.
import { globSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import type { DefaultTheme } from 'vitepress'
import { navTree, normal, sectionOf, sideBar, topBar } from '../../.vitepress/nav.ts'
import type { NavSection } from '../../.vitepress/nav.ts'
import { rewrite } from '../../.vitepress/one-site.ts'

const SITE = join(import.meta.dirname, '../..')
const read = (p: string): unknown => JSON.parse(readFileSync(join(SITE, '.vitepress/generated', p), 'utf8'))
const skills = read('skills.json') as { name: string; status: string }[]
const tree = navTree({
  skills,
  skillCount: skills.length,
  folders: read('sidebar.json') as Record<string, DefaultTheme.SidebarItem[]>,
  site: SITE,
})
const bar = topBar(tree)
const side = sideBar(tree)

/**
 * Every page VitePress builds (srcDir site/, srcExclude README.md and OWNER-RULES.md), as its URL path: the Markdown
 * files on disk and the generated ones (their manifest, as generate.test.ts rewrites them meanwhile).
 */
const pages = [
  ...new Set([
    ...globSync('**/*.md', {
      cwd: SITE,
      exclude: (f) => /^(?:node_modules|\.vitepress|\.cache|\.output|test-results|checks|tests)$/u.test(f),
    }),
    ...(read('manifest.json') as string[]),
  ]),
]
  .filter((f) => f !== 'README.md' && f !== 'OWNER-RULES.md')
  .map((f) => `/${rewrite(f.split('\\').join('/'))}`.replace(/\.md$/u, ''))

const titleOf = (items: unknown): string => String((items as DefaultTheme.SidebarItem[])[0]?.text)
const labels = bar.map((i) => String(i.text))
const byName = (a: string, b: string): number => a.localeCompare(b)
const hasDocs = (s: NavSection): boolean =>
  s.folders.length > 0 || s.groups.some((g) => g.items.some((i) => i.link.startsWith('/docs/')))
const dropdowns = tree
  .filter((s) => s.dropdown === true)
  .map((s) => ({
    groups: s.groups.map((g) => g.text),
    items: (bar.find((i) => i.text === s.text) as DefaultTheme.NavItemWithChildren).items.map(
      (i) => (i as DefaultTheme.NavItemWithLink).text,
    ),
  }))
/** The sidebar VitePress picks for a page (default-theme support/sidebar.ts: most path segments first). */
const sidebarKeys = Object.keys(side).toSorted((a, b) => b.split('/').length - a.split('/').length)
const sidebarOf = (path: string): string => titleOf(side[sidebarKeys.find((k) => path.startsWith(k)) ?? ''])
const built = new Set(pages.map((p) => normal(p)))
/** The top-bar entries whose activeMatch a page lights. */
const lit = (p: string): string[] =>
  bar.filter((i) => new RegExp(String(i.activeMatch), 'u').test(normal(p))).map((i) => String(i.text))
const sectionText = (p: string): string => sectionOf(tree, p)?.text ?? ''
/** Every page the tree lists, less the decks still served as static HTML (target _self). */
const listed = tree
  .flatMap((s) => s.groups.flatMap((g) => g.items))
  .filter((i) => i.target === undefined)
  .map((i) => i.link)
const docsPages = pages.filter((p) => p.startsWith('/docs/'))

describe('one navigation', () => {
  it('has the five top-bar sections, in order', () => {
    expect(labels).toStrictEqual(['Docs', 'Skills', 'Benchmarks', 'Events', 'Community'])
  })

  it('names each sidebar after its top-bar section (every section with docs pages has one)', () => {
    const titles = [...new Set(Object.values(side).map((items) => titleOf(items)))]

    expect(titles.toSorted(byName)).toStrictEqual(
      tree
        .filter((s) => hasDocs(s))
        .map((s) => s.text)
        .toSorted(byName),
    )
    expect(labels).toStrictEqual(expect.arrayContaining(titles))
  })

  it('lists the groups of a dropdown section, by the same names, in its dropdown', () => {
    expect(dropdowns.length).toBeGreaterThan(0)
    expect(dropdowns.map((d) => d.items)).toStrictEqual(dropdowns.map((d) => d.groups))
  })

  it('lists each page once', () => {
    const links = tree.flatMap((s) => s.groups.flatMap((g) => g.items.map((i) => normal(i.link))))

    expect(links.filter((l, i) => links.indexOf(l) !== i)).toStrictEqual([])
  })

  it('puts every page of the site in a section', () => {
    expect(pages.length).toBeGreaterThan(400)
    // The landing page is the logo's, in no section, as vite.dev's home is.
    expect(pages.filter((p) => sectionOf(tree, p) === undefined)).toStrictEqual(['/index'])
  })

  it('lists only pages the build has (static decks aside)', () => {
    expect(listed.filter((link) => !built.has(normal(link)))).toStrictEqual([])
  })

  it("lights only a page's own section in the top bar (the landing page lights none)", () => {
    const wrong = pages.filter((p) => lit(p).join(',') !== sectionText(p))

    expect(wrong.map((p) => `${p}: ${lit(p).join(',')}`)).toStrictEqual([])
  })

  it("shows a page's own section in its sidebar", () => {
    expect(docsPages.filter((p) => sidebarOf(`${p}.md`) !== sectionOf(tree, p)?.text)).toStrictEqual([])
  })
})
