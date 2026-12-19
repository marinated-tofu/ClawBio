import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig, type DefaultTheme } from 'vitepress'
import { groupIconMdPlugin, groupIconVitePlugin } from 'vitepress-plugin-group-icons'
import llmstxt from 'vitepress-plugin-llms'

// Facts and skill index are produced by .vitepress/scripts/generate-skills.mjs (prebuild).
const read = (p: string) => JSON.parse(readFileSync(fileURLToPath(new URL(p, import.meta.url)), 'utf8'))
const facts = read('./generated/facts.json') as { skillCount: number; pythonVersion: string; repo: string }
const skills = read('./generated/skills.json') as Array<{ name: string; title: string; status: string }>

const base = process.env.DOCS_BASE ?? '/'

const guide: DefaultTheme.SidebarItem[] = [
  {
    text: 'Getting started',
    items: [
      { text: 'Introduction', link: '/guide/' },
      { text: 'Using ClawBio', link: '/guide/usage' },
      { text: 'Demo genome', link: '/guide/demo-genome' },
    ],
  },
  {
    text: 'Concepts',
    items: [
      { text: 'Architecture', link: '/guide/concepts/architecture' },
      { text: 'Skill lifecycle', link: '/guide/concepts/skill-lifecycle' },
      { text: 'Skill action contract', link: '/guide/concepts/skill-action-contract' },
      { text: 'Skill intent descriptors', link: '/guide/concepts/skill-intents' },
      { text: 'Data handling & privacy', link: '/guide/concepts/data-handling' },
      { text: 'Reproducibility', link: '/guide/concepts/reproducibility' },
      { text: 'Reference genome', link: '/guide/concepts/reference-genome' },
      { text: 'Genomebook', link: '/guide/concepts/genomebook' },
    ],
  },
  {
    text: 'Tutorials',
    items: [
      { text: 'Overview & notebooks', link: '/guide/tutorials/' },
      { text: 'Telegram adapter', link: '/guide/tutorials/telegram-adapter' },
    ],
  },
  {
    text: 'How-to guides',
    items: [
      { text: 'Conversational interfaces', link: '/guide/how-to/conversational-interfaces' },
      { text: 'Custom domain webchat', link: '/guide/how-to/custom-domain-webchat' },
      { text: 'Benchmarking', link: '/guide/how-to/benchmarking' },
      { text: 'Releasing', link: '/guide/how-to/releasing' },
    ],
  },
]

const byStatus = (status: string) =>
  skills.filter((s) => s.status === status).map((s) => ({ text: s.name, link: `/skills/${s.name}` }))

const skillSidebar: DefaultTheme.SidebarItem[] = [
  {
    text: 'Skills',
    items: [
      { text: `Catalog (${facts.skillCount})`, link: '/skills/' },
      { text: 'Highlights', link: '/skills/highlights' },
    ],
  },
  { text: 'MVP', collapsed: false, items: byStatus('mvp') },
  { text: 'Planned', collapsed: true, items: byStatus('planned') },
]

const community: DefaultTheme.SidebarItem[] = [
  {
    text: 'Community',
    items: [
      { text: 'Overview', link: '/community/' },
      { text: 'Contributing', link: '/community/contributing' },
      { text: 'Governance', link: '/community/governance' },
      { text: 'Maintainers', link: '/community/maintainers' },
      { text: 'Security policy', link: '/community/security' },
      { text: 'Changelog', link: '/community/changelog' },
      { text: 'Retired skills', link: '/community/retired' },
      { text: 'Project brief', link: '/community/brief' },
    ],
  },
]

export default defineConfig({
  title: 'ClawBio',
  description: 'A bioinformatics-native AI agent skill library. Local-first, privacy-focused, reproducible.',
  lang: 'en-GB',
  base,
  cleanUrls: true,
  lastUpdated: false,
  // Strict build: every internal link must resolve. Generated pages rewrite repo
  // links to GitHub URLs, so a dead link here is a real bug.
  ignoreDeadLinks: false,
  srcExclude: ['README.md'],
  head: [
    ['link', { rel: 'icon', href: `${base}favicon.ico` }],
    ['meta', { name: 'theme-color', content: '#1a7f37' }],
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:title', content: 'ClawBio docs' }],
  ],
  markdown: {
    config(md) {
      md.use(groupIconMdPlugin)
    },
  },
  vite: {
    plugins: [
      tailwindcss(),
      groupIconVitePlugin(),
      llmstxt({
        domain: 'https://clawbio.ai',
        title: 'ClawBio',
        description: `Bioinformatics-native AI agent skill library with ${facts.skillCount} skills.`,
      }),
    ],
  },
  themeConfig: {
    logo: { src: '/logo.png', alt: '' },
    nav: [
      { text: 'Guide', link: '/guide/', activeMatch: '^/guide/' },
      { text: 'Skills', link: '/skills/', activeMatch: '^/skills/' },
      { text: 'Benchmarks', link: '/benchmarks/', activeMatch: '^/benchmarks/' },
      { text: 'Community', link: '/community/', activeMatch: '^/community/' },
    ],
    sidebar: {
      '/guide/': guide,
      '/skills/': skillSidebar,
      '/benchmarks/': [
        {
          text: 'Benchmarks',
          items: [
            { text: 'Leaderboard', link: '/benchmarks/' },
            { text: 'Atlas preflight', link: '/benchmarks/atlas-preflight' },
            { text: 'How to benchmark a skill', link: '/guide/how-to/benchmarking' },
          ],
        },
      ],
      '/community/': community,
    },
    socialLinks: [{ icon: 'github', link: facts.repo }],
    search: { provider: 'local' },
    outline: { level: [2, 3] },
    editLink: {
      // This function is serialised into the client bundle, so it must be self-contained
      // (no references to config-scope variables).
      pattern: ({ frontmatter, filePath }) =>
        (frontmatter.editLink as string | undefined) ?? `https://github.com/ClawBio/ClawBio/edit/main/site/${filePath}`,
      text: 'Edit this page on GitHub',
    },
    footer: {
      message: 'Released under the MIT License.',
      copyright: `ClawBio contributors. Requires Python ${facts.pythonVersion}.`,
    },
  },
})
