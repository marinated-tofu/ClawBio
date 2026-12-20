import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { defineConfig } from 'vitepress'
import type { DefaultTheme } from 'vitepress'
import { groupIconMdPlugin, groupIconVitePlugin } from 'vitepress-plugin-group-icons'
import llmstxt from 'vitepress-plugin-llms'
import { tabsMarkdownPlugin } from 'vitepress-plugin-tabs'
import { sitePlugins } from './markdown.ts'
import { prerenderDiagrams } from './mermaid.ts'
import { docsPlugins } from './vite-plugins.ts'
import type { Facts } from './types.ts'

// Facts, skill index and folder sidebars come from .vitepress/scripts/generate.mjs (prebuild).
const read = (p: string): unknown => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'))
const facts = read('./generated/facts.json') as Facts
const skills = read('./generated/skills.json') as { name: string; title: string; status: string }[]
const folders = read('./generated/sidebar.json') as Record<string, DefaultTheme.SidebarItem[]>

// Served at clawbio.ai/docs/ next to the landing pages; DOCS_BASE=/ for a root deploy.
const base = process.env['DOCS_BASE'] ?? '/docs/'
const PUBLIC = join(import.meta.dirname, '../public')

// ```mermaid fences become committed, pre-rendered SVGs (.vitepress/mermaid.ts); new ones render here.
await prerenderDiagrams(join(import.meta.dirname, '..'))

/** Replaces `{{ facts.<key> }}` with the generated value; an unknown key fails the build. */
const fillFacts = (text: string): string =>
  text.replaceAll(/\{\{\s*facts\.(\w+)\s*\}\}/gu, (_, key: string) => {
    if (!(key in facts)) {
      throw new Error(`Unknown fact "${key}" (see .vitepress/generated/facts.json)`)
    }
    return String(facts[key as keyof Facts])
  })

/** True when a root-relative URL names a file or folder in public/ (decks, slides, data), not a page. */
const isPublic = (url: string): boolean => {
  const path = url.replace(/[?#].*$/u, '')
  return path.startsWith('/') && !path.startsWith('//') && existsSync(join(PUBLIC, decodeURI(path)))
}

/** Raw HTML links get the base prefixed (VitePress only rebases Markdown links). */
const rebase = (html: string): string =>
  html.replaceAll(/<a\b([^>]*?)\bhref="(\/(?!\/)[^"]*)"/gu, (_, pre: string, url: string) => {
    const target = isPublic(url) && !/\btarget=/u.test(pre) ? ' target="_self"' : ''
    return `<a${pre}href="${base}${url.slice(1)}"${target}`
  })

const group = (text: string, items: [string, string][], collapsed = false): DefaultTheme.SidebarItem => ({
  text,
  collapsed,
  items: items.map(([t, link]) => ({ text: t, link })),
})

const guide: DefaultTheme.SidebarItem[] = [
  group('Getting started', [
    ['Start here', '/'],
    ['Introduction', '/guide/'],
    ['README', '/guide/readme'],
    ['Using ClawBio', '/guide/usage'],
    ['Demo genome', '/guide/demo-genome'],
  ]),
  group('Concepts', [
    ['Architecture', '/guide/concepts/architecture'],
    ['Skill lifecycle', '/guide/concepts/skill-lifecycle'],
    ['Skill action contract', '/guide/concepts/skill-action-contract'],
    ['Skill intent descriptors', '/guide/concepts/skill-intents'],
    ['Data handling & privacy', '/guide/concepts/data-handling'],
    ['Reproducibility', '/guide/concepts/reproducibility'],
    ['Reference genome', '/guide/concepts/reference-genome'],
    ['Genomebook', '/guide/concepts/genomebook'],
  ]),
  group('How-to guides', [
    ['Conversational interfaces', '/guide/how-to/conversational-interfaces'],
    ['Custom domain webchat', '/guide/how-to/custom-domain-webchat'],
    ['Benchmarking', '/guide/how-to/benchmarking'],
    ['Releasing', '/guide/how-to/releasing'],
    ['Telegram adapter', '/guide/tutorials/telegram-adapter'],
    ['Notebooks', '/guide/tutorials/'],
  ]),
  group('Deployment', [
    ['Overview', '/deployment/'],
    ['Docker', '/deployment/docker'],
    ['Railway', '/deployment/railway'],
    ['Private cloud', '/deployment/private-cloud'],
  ]),
  ...(folders['/guide/'] ?? []),
]

const tutorials: DefaultTheme.SidebarItem[] = [
  group('Tutorials', [
    ['Overview', '/tutorials/'],
    ['Try Conversational Genome', '/tutorials/conversational-genome'],
    ['Ask ClawBio in your browser', '/tutorials/ask-clawbio'],
  ]),
  group('Basics', [
    ['Setup', '/tutorials/setup'],
    ['Penguins analysis', '/tutorials/penguins-analysis'],
    ['Journal club slides', '/tutorials/journal-club-slides'],
    ['Single Cell Portal', '/tutorials/single-cell-portal'],
    ['Context management', '/tutorials/context-management'],
    ['APM', '/tutorials/apm'],
  ]),
  group('Extras', [
    ['Rules and memory', '/tutorials/rules'],
    ['GitHub Education', '/tutorials/github-education'],
    ['Building custom agents', '/tutorials/making-agents'],
    ['Agents: local to production', '/tutorials/agents-local-to-production'],
    ['tmux sessions', '/tutorials/tmux-sessions'],
    ['Telegram bot', '/tutorials/telegram-bot'],
  ]),
  group('ClawBio workshops', [
    ['RNA-seq skill workshop', '/tutorials/rnaseq-de-workshop'],
    ['1. Run your first skill', '/tutorials/run-your-first-skill'],
    ['2. Build a skill', '/tutorials/build-a-skill'],
    ['3. Variant interpretation', '/tutorials/variant-interpretation-workshop'],
    ['3. Interpretación de variantes', '/tutorials/variant-interpretation-workshop-es'],
    ['4. GWAS workshop', '/tutorials/gwas-workshop'],
    ['5. 30x WGS workshop', '/tutorials/30x-wgs-workshop'],
  ]),
]

const byStatus = (status: string): DefaultTheme.SidebarItem[] =>
  skills.filter((s) => s.status === status).map((s) => ({ text: s.name, link: `/skills/${s.name}` }))

const skillSidebar: DefaultTheme.SidebarItem[] = [
  group('Skills', [
    [`Catalog (${facts.skillCount})`, '/skills/'],
    ['Highlights', '/skills/highlights'],
  ]),
  { text: 'MVP', collapsed: false, items: byStatus('mvp') },
  { text: 'Planned', collapsed: true, items: byStatus('planned') },
]

const reference: DefaultTheme.SidebarItem[] = [
  group('Reference', [
    ['SKILL.md spec', '/reference/skillmd-spec'],
    ['CLI', '/reference/cli'],
    ['MCP server (deprecated)', '/reference/mcp'],
    ['Security', '/reference/security'],
  ]),
  ...(folders['/reference/'] ?? []),
]

// One brief per file in hackathon/projects/, listed from disk.
const projectBriefs = readdirSync(new URL('../hackathon/projects', import.meta.url))
  .filter((f) => f.endsWith('.md'))
  .toSorted()
  .map((f): [string, string] => [f.slice(0, -3), `/hackathon/projects/${f.slice(0, -3)}`])

const events: DefaultTheme.SidebarItem[] = [
  group('Berlin 2026', [
    ['The event', '/hackathon/berlin/'],
    ['Setup', '/hackathon/berlin/setup'],
    ['Nebius quickstart', '/hackathon/berlin/nebius-quickstart'],
    ['Challenges', '/hackathon/berlin/tracks'],
    ['Challenge data', '/hackathon/berlin/data/'],
  ]),
  group('Hackathon guide', [
    ['Guide', '/hackathon/'],
    ['Setup', '/hackathon/setup'],
    ['Build a skill', '/hackathon/first-skill'],
    ['Add Python', '/hackathon/add-python'],
    ['Submit', '/hackathon/submit'],
    ['Agentic tools', '/hackathon/agentic-tools'],
  ]),
  group('Project briefs', projectBriefs, true),
  group('Presentations', [
    ['All presentations', '/presentations/'],
    ['Crick: science after pipelines', '/presentations/crick-science-after-pipelines-2026/'],
    ['LatAm: genómica agéntica', '/presentations/latam-genomica-agentica-2026/'],
    ['Salerno: agentic genomics', '/presentations/salerno-agentic-genomics-2026/'],
    ['WCPG: compounding neglect', '/presentations/wcpg-compounding-neglect-2026/'],
    ['UCL UK DRI downloads', '/presentations/ucl-uk-dri-hackathon-2026/downloads'],
    ['Madrid hackathon script', '/presentations/hackathon-madrid-mayo-2026/SCRIPT'],
    ['KCL figures', '/presentations/kcl-hackathon-agentic-genomics-2026/figures/README'],
    ['London Bioinformatics meetup', '/presentations/london-bioinformatics-meetup-2026'],
  ]),
]

const community: DefaultTheme.SidebarItem[] = [
  group('Community', [
    ['Overview', '/community/'],
    ['Contributing', '/community/contributing'],
    ['Governance', '/community/governance'],
    ['Maintainers', '/community/maintainers'],
    ['Contributors', '/community/contributors'],
    ['Security policy', '/community/security'],
    ['Changelog', '/community/changelog'],
    ['Retired skills', '/community/retired'],
    ['Project brief', '/community/brief'],
    ['Agent instructions (AGENTS.md)', '/community/agents'],
    ['Security audit', '/community/security-audit'],
    ['Remediation plan', '/community/remediation-plan'],
    ['About this docs site', '/community/docs-site'],
  ]),
  group('Contributor guide', [
    ['Contributing a skill', '/contributing/'],
    ['Author journey', '/contributing/author-journey'],
    ['Framework integration', '/contributing/framework-integration'],
    ['Design guidelines', '/contributing/design-guidelines'],
  ]),
  group('Research', [
    ['Overview', '/research/'],
    ['Agentic PGx benchmark', '/research/agentic-pgx-benchmark'],
    ['Genomebook', '/research/genomebook'],
  ]),
  ...(folders['/community/'] ?? []),
]

export default defineConfig({
  title: 'ClawBio',
  description:
    'Technical documentation, tutorials, and skill reference for ClawBio, the bioinformatics-native AI agent skill library.',
  lang: 'en-GB',
  base,
  cleanUrls: true,
  // The docs follow clawbio.ai: dark by default, with the light scheme from docs.clawbio.ai on the
  // toggle. The switch's instant colour change is in theme/appearance.ts.
  appearance: { initialValue: 'dark', disableTransition: false },
  lastUpdated: false,
  // Strict build: every internal page link must resolve (links into public/ are checked by the sweep).
  ignoreDeadLinks: false,
  // home/ is the root pages' own VitePress site (home/.vitepress/config.ts).
  srcExclude: ['README.md', 'home/**'],
  // sitemap.xml for crawlers; robots.txt and the agent-skills index are written by scripts/agent-files.mts.
  sitemap: { hostname: `https://clawbio.ai${base}` },
  head: [
    ['link', { rel: 'icon', href: `${base}assets/favicon.ico` }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '32x32', href: `${base}assets/favicon-32.png` }],
    ['meta', { name: 'theme-color', content: '#0d1117' }],
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:site_name', content: 'ClawBio Documentation' }],
    ['meta', { name: 'twitter:card', content: 'summary_large_image' }],
  ],
  markdown: {
    config(md) {
      md.use(groupIconMdPlugin)
      md.use(tabsMarkdownPlugin)
      sitePlugins(md)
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
      const linkOpen =
        md.renderer.rules['link_open'] ?? ((tokens, idx, opts, _env, self) => self.renderToken(tokens, idx, opts))
      md.renderer.rules['link_open'] = (tokens, idx, opts, env, self) => {
        const token = tokens[idx]
        const href = token?.attrGet('href')?.toString()
        if (token && href !== undefined && isPublic(href) && token.attrGet('target') === null) {
          token.attrSet('target', '_self')
        }
        return linkOpen(tokens, idx, opts, env, self)
      }
      for (const rule of ['html_block', 'html_inline'] as const) {
        const orig = md.renderer.rules[rule]
        if (orig) {
          md.renderer.rules[rule] = (tokens, idx, opts, env, self) => rebase(orig(tokens, idx, opts, env, self))
        }
      }
    },
  },
  vite: {
    // vitepress-plugin-tabs builds element ids from tab labels, so "Claude Code" yields
    // aria-controls="panel-Claude Code-…", which ARIA reads as two ids (axe aria-valid-attr-value).
    ssr: { noExternal: ['vitepress-plugin-tabs'] },
    plugins: [
      {
        name: 'clawbio:tab-ids',
        enforce: 'pre',
        transform(code, id) {
          if (!id.includes('vitepress-plugin-tabs/dist/client')) {
            return null
          }
          // oxlint-disable-next-line no-template-curly-in-string -- the replacement is JavaScript template-literal source
          return code.replaceAll(/`(tab|panel)-\$\{(tabLabel|__props\.label)\}-/gu, "`$1-${$2.replace(/\\s+/g, '-')}-")
        },
      },
      groupIconVitePlugin(),
      ...docsPlugins(),
      llmstxt({
        domain: 'https://clawbio.ai',
        title: 'ClawBio',
        description: `Bioinformatics-native AI agent skill library with ${facts.skillCount} skills.`,
      }),
    ],
  },
  themeConfig: {
    // a11y: the 404 link's accessible name must contain its visible text (WCAG 2.5.3); the default label is 'go to home'.
    notFound: { linkLabel: 'Take me home' },
    siteTitle: '🦖 ClawBio',
    nav: [
      { text: 'Guide', link: '/guide/', activeMatch: '^/(guide|deployment)/' },
      { text: 'Tutorials', link: '/tutorials/', activeMatch: '^/tutorials/' },
      { text: 'Skills', link: '/skills/', activeMatch: '^/skills/' },
      { text: 'Reference', link: '/reference/skillmd-spec', activeMatch: '^/reference/' },
      { text: 'Benchmarks', link: '/benchmarks/', activeMatch: '^/benchmarks/' },
      { text: 'Events', link: '/hackathon/berlin/', activeMatch: '^/(hackathon|presentations)/' },
      { text: 'Community', link: '/community/', activeMatch: '^/(community|contributing|research)/' },
      { text: 'clawbio.ai', link: 'https://clawbio.ai' },
    ],
    sidebar: {
      '/guide/': guide,
      '/deployment/': guide,
      '/tutorials/': tutorials,
      '/skills/': skillSidebar,
      '/reference/': reference,
      '/benchmarks/': [
        group('Benchmarks', [
          ['Leaderboard', '/benchmarks/'],
          ['Atlas preflight', '/benchmarks/atlas-preflight'],
          ['How to benchmark a skill', '/guide/how-to/benchmarking'],
        ]),
      ],
      '/hackathon/': events,
      '/presentations/': events,
      '/community/': community,
      '/contributing/': community,
      '/research/': community,
    },
    socialLinks: [{ icon: 'github', link: facts.repo }],
    search: { provider: 'local' },
    outline: { level: [2, 3] },
    editLink: {
      // Serialised into the client bundle, so it must be self-contained.
      pattern: ({ frontmatter, filePath }) =>
        (frontmatter['editLink'] as string | undefined) ??
        `https://github.com/ClawBio/ClawBio/edit/main/site/${filePath}`,
      text: 'Edit this page on GitHub',
    },
    footer: {
      // Same links and credit line as the clawbio.ai footer.
      message: [
        ['https://github.com/ClawBio/ClawBio', 'GitHub'],
        ['https://luma.com/clawbio', '📅 Events Calendar'],
        ['https://clawbio.ai/join/slack/', 'Slack'],
        ['https://clawbio.ai', 'clawbio.ai'],
        ['https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md', 'Contributing'],
        ['https://github.com/ClawBio/ClawBio/blob/main/LICENSE', 'MIT License'],
      ]
        .map(([href, text]) => `<a href="${href}">${text}</a>`)
        .join(''),
      copyright:
        '🦖 ClawBio — MIT License · Built by <a href="https://www.linkedin.com/in/manuelcorpas">Manuel Corpas</a> and the community. Research and educational tool. Not a medical device.',
    },
  },
})
