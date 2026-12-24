// The site's own settings, which every page's layout reads: its name, its <head> and what VitePress'
// theme components draw (the top bar, the sidebar, the outline and the footer).
import type { DefaultTheme, HeadConfig, SiteData } from 'vitepress'
import { NEW_TAB_WORDS } from './md-links.ts'
import { GITHUB, base, nav, sidebar, slackInvite } from './one-site.ts'

export const TITLE = 'ClawBio'

/**
 * Before the first paint: menus fold behind a button only with JavaScript, and the visitor's colours
 * (dark unless they chose light) and key names (Cmd on a Mac) are there from the start.
 */
const FIRST_SCRIPT = `{
const { classList } = document.documentElement
let chosen
try { chosen = localStorage.getItem('vitepress-theme-appearance') } catch {}
classList.add('js')
classList.toggle('dark', chosen === 'auto' ? matchMedia('(prefers-color-scheme: dark)').matches : chosen !== 'light')
classList.toggle('mac', /Mac|iPhone|iPod|iPad/iu.test(navigator.platform))
}`

/** Tags in every page's <head>. */
export const head: HeadConfig[] = [
  ['script', {}, FIRST_SCRIPT],
  ['link', { rel: 'icon', href: `${base}docs/assets/favicon.ico` }],
  ['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}brand/rex-head.svg` }],
  ['link', { rel: 'icon', type: 'image/png', sizes: '32x32', href: `${base}docs/assets/favicon-32.png` }],
  ['meta', { name: 'theme-color', content: '#0a0a0a' }],
  ['meta', { property: 'og:type', content: 'website' }],
  ['meta', { property: 'og:site_name', content: 'ClawBio' }],
  ['meta', { name: 'twitter:card', content: 'summary_large_image' }],
]

const themeConfig: DefaultTheme.Config = {
  // The 404 link's accessible name must contain its visible text (WCAG 2.5.3); the default label is 'go to home'.
  notFound: { linkLabel: 'Take me home' },
  siteTitle: 'ClawBio',
  logo: { light: '/brand/rex-ink.svg', dark: '/brand/rex-green.svg', alt: '', width: 36, height: 28 },
  // VitePress's arrow on links that open a new tab (other websites and the decks).
  externalLinkIcon: true,
  nav,
  sidebar,
  darkModeSwitchLabel: 'Dark mode',
  socialLinks: [{ icon: 'github', link: GITHUB, ariaLabel: 'GitHub (opens in a new tab)' }],
  // "Edit this page on GitHub", at the foot of a docs page: a page built from a repository file
  // (front matter `source`) opens that file, any other its own Markdown (scripts/site/pages.ts).
  editLink: {
    pattern: 'https://github.com/ClawBio/ClawBio/edit/main/:path',
    text: 'Edit this page on GitHub',
  },
  search: { provider: 'local' },
  outline: { level: [2, 3] },
  footer: {
    // Same links and credit line as the clawbio.ai footer, and the Benchmarks page, which the top bar leaves out.
    message: [
      [GITHUB, 'GitHub'],
      ['https://luma.com/clawbio', 'Events Calendar'],
      [slackInvite, 'Slack'],
      [`${base}docs/`, 'Docs'],
      [`${base}benchmarks/`, 'Benchmarks'],
      [`${base}docs/research/`, 'Research'],
      [`${base}docs/contributing/`, 'Contributing'],
      [`${GITHUB}/blob/main/LICENSE`, 'MIT License'],
      ['mailto:mc@manuelcorpas.com', 'Contact'],
    ]
      // Links to other websites open a new tab, as everywhere on the site.
      .map(([href = '', text = '']) =>
        /^https?:/u.test(href)
          ? `<a href="${href}" target="_blank" rel="noopener">${text}${NEW_TAB_WORDS}</a>`
          : `<a href="${href}">${text}</a>`,
      )
      .join(''),
    copyright: `ClawBio — MIT License · Built by <a href="https://www.linkedin.com/in/manuelcorpas" target="_blank" rel="noopener">Manuel Corpas${NEW_TAB_WORDS}</a> and the community. Research and educational tool. Not a medical device.`,
  },
}

/** The site as VitePress' theme components read it (they are drawn at build time, site/theme/frame.ts). */
export const siteData: SiteData<DefaultTheme.Config> = {
  base,
  title: TITLE,
  description:
    'Technical documentation, tutorials, and skill reference for ClawBio, the bioinformatics-native AI agent skill library.',
  lang: 'en-GB',
  dir: 'ltr',
  head: [],
  locales: {},
  appearance: true,
  themeConfig,
  cleanUrls: true,
  localeIndex: 'root',
  router: { prefetchLinks: false },
}
