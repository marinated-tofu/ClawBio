// One site, as vite.dev is one: the clawbio.ai root pages (home/*.md) at the site's root and the
// docs (every other page) under docs/, from one srcDir, one config (config.ts) and one
// `vitepress build`. This module holds what that needs: the generated data the config reads, the
// URL rewrite, the docs' links moved under docs/, the docs' public/ folder served at docs/, and the
// root pages' extra head tags.
import { cpSync, existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Plugin } from 'vite'
import type { DefaultTheme, HeadConfig } from 'vitepress'
import type { BenchData } from './data/leaderboard.ts'
import type { Facts } from './types.ts'

// Facts, skill index and folder sidebars come from .vitepress/scripts/generate.mjs (prebuild).
const read = (p: string): unknown => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'))
export const facts = read('./generated/facts.json') as Facts
export const skills = read('./generated/skills.json') as { name: string; title: string; status: string }[]
export const folders = read('./generated/sidebar.json') as Record<string, DefaultTheme.SidebarItem[]>

// DOCS_BASE names where the docs are served (/docs/ on clawbio.ai, /<repo>/docs/ on a fork's
// preview); the site's base is that without docs/.
const docsBase = (process.env['DOCS_BASE'] ?? '/docs/').replace(/\/?$/u, '/')
export const base = docsBase.replace(/docs\/$/u, '')
/** The docs' public/ folder, served at docs/ (home/public/ is the site's public folder, at the root). */
export const PUBLIC = join(import.meta.dirname, '../public')

/** Source page -> URL path: home/<page>.md keeps its root URL, every other page moves under docs/. */
export const rewrite = (page: string): string =>
  page.startsWith('home/') ? page.slice('home/'.length) : `docs/${page}`

/** True for a page that renders under docs/ (markdown-it's env.relativePath is the rewritten path). */
export const isDocsPage = (env: unknown): boolean => {
  const rel = (env as { relativePath?: string }).relativePath ?? ''
  return rel.startsWith('docs/')
}

/** A root page of clawbio.ai (/benchmarks.html, /workshop-slides.html): a .html file at the root. */
const isRootPage = (url: string): boolean => /^\/[^/]+\.html(?:[?#].*)?$/u.test(url)

/** A docs page's root-relative link or file, moved under docs/ (`/guide/` -> `/docs/guide/`). */
export const intoDocs = (url: string): string =>
  url.startsWith('/') && !url.startsWith('//') && !url.startsWith('/docs/') && !isRootPage(url) ? `/docs${url}` : url

/** Sidebar links (written as docs-relative paths) moved under docs/. */
export const sidebarIntoDocs = (items: DefaultTheme.SidebarItem[]): DefaultTheme.SidebarItem[] =>
  items.map((item) => ({
    ...item,
    ...(item.link === undefined ? {} : { link: intoDocs(item.link) }),
    ...(item.items === undefined ? {} : { items: sidebarIntoDocs(item.items) }),
  }))

const leaderboard = new URL('../../bench_runs/leaderboard.json', import.meta.url)

/** The benchmarks page's schema.org Dataset, dated by the run it shows. */
export function benchmarksJsonLd(bench: Pick<BenchData, 'date'>): HeadConfig {
  const dataset = {
    '@context': 'https://schema.org',
    '@type': 'Dataset',
    name: 'ClawBio Benchmark Leaderboard',
    description:
      'Public scientific-correctness leaderboard for ClawBio bioinformatics skills, audited by an independent third-party benchmark suite.',
    url: 'https://clawbio.ai/benchmarks.html',
    creator: { '@type': 'Organization', name: 'ClawBio', url: 'https://clawbio.ai' },
    license: 'https://opensource.org/licenses/MIT',
    isAccessibleForFree: true,
    dateModified: bench.date,
    keywords:
      'bioinformatics, benchmark, scientific-correctness, AI-agents, genomics, equity-scorer, fine-mapping, pharmgx, nutrigx, clawbio_bench',
  }
  return ['script', { type: 'application/ld+json' }, JSON.stringify(dataset, null, 2)]
}

// The marketplace's first-paint faces: the heading's serif and the body's light and regular
// weights. Only the Latin subset is preloaded; the others load if a page's text needs them.
const MARKETPLACE_FONTS = ['instrument-serif-latin-400-normal', 'outfit-latin-300-normal', 'outfit-latin-400-normal']

/** Preload links for the built woff2 files whose names start with the given Fontsource faces. */
export function fontPreloads(assets: readonly string[], faces: readonly string[]): HeadConfig[] {
  return assets
    .filter((url) => faces.some((face) => url.includes(`/${face}.`)) && url.endsWith('.woff2'))
    .map((href) => ['link', { rel: 'preload', href, as: 'font', type: 'font/woff2', crossorigin: '' }])
}

/** The root pages' own head tags: the marketplace's font preloads, the benchmarks' Dataset. */
export function rootPageHead(assets: readonly string[], relativePath: string): HeadConfig[] {
  if (relativePath === 'marketplace.md') {
    return fontPreloads(assets, MARKETPLACE_FONTS)
  }
  if (relativePath !== 'benchmarks.md') {
    return []
  }
  return [benchmarksJsonLd(JSON.parse(readFileSync(leaderboard, 'utf8')) as BenchData)]
}

/** Copies the docs' public/ folder to docs/ in the build (home/public/ is already at the root). */
export function copyDocsPublic(outDir: string): void {
  cpSync(PUBLIC, join(outDir, 'docs'), { recursive: true })
}

/**
 * The docs' public/ folder at docs/: served there by the dev server, and the images that docs pages
 * name by their /docs/... URL resolved to that URL under the base.
 */
export function docsPublic(): Plugin {
  return {
    name: 'clawbio:docs-public',
    // `import img from '/docs/assets/x.png'` (Vue's compiled <img src>) is the file's URL as it is,
    // not a bundled copy: the docs' public files keep their URLs.
    resolveId(id) {
      const file = id.startsWith('/docs/')
        ? join(PUBLIC, decodeURI(id.slice('/docs'.length).replace(/[?#].*$/u, '')))
        : ''
      return file !== '' && existsSync(file) ? `\0docs-public:${id}` : null
    },
    load(id) {
      return id.startsWith('\0docs-public:')
        ? `export default ${JSON.stringify(base + id.slice('\0docs-public:/'.length))}`
        : null
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const prefix = `${base}docs/`
        const path = decodeURIComponent((req.url ?? '').replace(/[?#].*$/u, ''))
        const file = path.startsWith(prefix) ? join(PUBLIC, path.slice(prefix.length)) : ''
        if (file !== '' && file.startsWith(PUBLIC) && existsSync(file) && !file.endsWith('/')) {
          res.end(readFileSync(file))
          return
        }
        next()
      })
    },
  }
}
