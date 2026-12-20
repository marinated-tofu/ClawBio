// The root pages of clawbio.ai (landing, skills, benchmarks, marketplace, workshops, definitions,
// release notes): a second VitePress site next to the docs, built by the same `npm run build`
// (scripts/build.mts) into home/.vitepress/dist and staged at the root of .output/, with the docs
// at docs/. The pages are Vue components in .vitepress/theme/home/ that read the repository's data
// at build time (skills/catalog.json, skills/directory.json, bench_runs/leaderboard.json).
//
// Its base is the docs' base without docs/ (DOCS_BASE=/docs/ -> /, a fork preview's
// /<repo>/docs/ -> /<repo>/). URLs keep their .html names: /skills.html cannot become /skills,
// because GitHub Pages answers /skills with the repository's skills/ folder.
import { readFileSync } from 'node:fs'
import { defineConfig } from 'vitepress'
import type { HeadConfig } from 'vitepress'
import type { BenchData } from '../../.vitepress/data/leaderboard.ts'
import { pruneTokens } from '../../.vitepress/prune-tokens.ts'

const docsBase = (process.env['DOCS_BASE'] ?? '/docs/').replace(/\/?$/u, '/')
export const base = docsBase.replace(/docs\/$/u, '')

const leaderboard = new URL('../../../bench_runs/leaderboard.json', import.meta.url)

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

export default defineConfig({
  base,
  lang: 'en',
  title: 'ClawBio',
  // Each page's title is complete in its frontmatter (the original <title> of each page).
  titleTemplate: ':title',
  // The root pages are dark only, as clawbio.ai has always been: tokens.css' .dark roles.
  appearance: 'force-dark',
  cleanUrls: false,
  vite: {
    plugins: [pruneTokens()],
    // Font files stay files (the default inlines those under 4 KB into the one stylesheet that
    // every root page loads, as base64).
    build: { assetsInlineLimit: (file: string) => (/\.woff2?$/u.test(file) ? false : undefined) },
  },
  ignoreDeadLinks: false,
  sitemap: { hostname: `https://clawbio.ai${base}` },
  head: [
    // The narrow-screen menu folds behind a button only once JavaScript runs (theme/home/styles).
    ['script', {}, "document.documentElement.classList.add('js')"],
    ['meta', { name: 'theme-color', content: '#0d1117' }],
    ['link', { rel: 'icon', type: 'image/x-icon', href: `${base}img/favicon.ico` }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '16x16', href: `${base}img/favicon-16.png` }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '32x32', href: `${base}img/favicon-32.png` }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '96x96', href: `${base}img/favicon-96.png` }],
    ['link', { rel: 'apple-touch-icon', href: `${base}img/clawbio-logo.jpeg` }],
  ],
  transformHead({ assets, pageData }) {
    if (pageData.relativePath === 'marketplace.md') {
      return fontPreloads(assets, MARKETPLACE_FONTS)
    }
    if (pageData.relativePath !== 'benchmarks.md') {
      return []
    }
    return [benchmarksJsonLd(JSON.parse(readFileSync(leaderboard, 'utf8')) as BenchData)]
  },
})
