import type { DefaultTheme, SiteData } from 'vitepress'
import { NEW_TAB, isNewTab, linkTo } from '../components/links.ts'
import { pageAt } from '../data/pages.ts'
import { skills } from '../data/skills.ts'
import { sections } from '../nav.ts'
import type { Section } from '../nav.ts'
import { moved } from '../redirects.ts'
import { BASE, GITHUB } from '../site.ts'

const link = (href: string, text: string): string => {
  const said = isNewTab(href) ? `<span class="visually-hidden">${NEW_TAB}</span>` : ''
  const attributes = Object.entries(linkTo(href)).map(([name, value]) => ` ${name}="${value}"`)
  return `<a${attributes.join('')}>${text}${said}</a>`
}

const FOOTER = {
  GitHub: GITHUB,
  'Events Calendar': 'https://luma.com/clawbio',
  Slack: moved['/join/slack/'] ?? '',
  Docs: '/docs/',
  Benchmarks: '/benchmarks/',
  Research: '/docs/research/',
  Contributing: '/docs/contributing/',
  'MIT License': `${GITHUB}/blob/main/LICENSE`,
  Contact: 'mailto:mc@manuelcorpas.com',
}

const label = (page: string): string =>
  page === '/docs/skills/'
    ? `${pageAt(page).title} (${String(skills.length)})`
    : pageAt(page).title.replace(/(?<!\.)\.$/u, '')

/** A section's pages, for the sidebar. A group of one page by its own name is that page's link. */
const sidebar = ({ text, groups }: Section): DefaultTheme.SidebarItem[] => [
  {
    text,
    items: groups.map(({ text: name, closed = false, pages }) =>
      pages.length === 1 && pageAt(pages[0] ?? '').title === name
        ? { text: name, link: pages[0] ?? '' }
        : { text: name, collapsed: closed, items: pages.map((page) => ({ text: label(page), link: page })) },
    ),
  },
]

const theme = {
  notFound: { linkLabel: 'Take me home' },
  siteTitle: 'ClawBio',
  logo: { light: '/brand/rex-ink.svg', dark: '/brand/rex-green.svg', alt: '', width: 36, height: 28 },
  externalLinkIcon: true,
  darkModeSwitchLabel: 'Dark mode',
  socialLinks: [{ icon: 'github', link: GITHUB, ariaLabel: `GitHub${NEW_TAB}` }],
  editLink: { pattern: `${GITHUB}/edit/main/:path`, text: 'Edit this page on GitHub' },
  search: { provider: 'local' },
  footer: {
    message: Object.entries(FOOTER)
      .map(([text, href]) => link(href, text))
      .join(''),
    copyright: `ClawBio — MIT License · Built by ${link('https://www.linkedin.com/in/manuelcorpas', 'Manuel Corpas')} and the community. Research and educational tool. Not a medical device.`,
  },
} satisfies DefaultTheme.Config

/** The settings that VitePress' theme reads, for a page in a section. */
export const themeFor = (section?: Section): DefaultTheme.Config => ({
  ...theme,
  // The pattern for the page's own section fits every address, and the others fit none.
  nav: sections.map((other) => ({
    text: other.text,
    link: other.link,
    activeMatch: other === section ? '^' : '(?!)',
  })),
  sidebar: section ? sidebar(section) : [],
})

export const siteData: SiteData<DefaultTheme.Config> = {
  base: BASE,
  title: 'ClawBio',
  description: '',
  lang: 'en-GB',
  dir: 'ltr',
  head: [],
  locales: {},
  appearance: true,
  themeConfig: theme,
  cleanUrls: true,
  localeIndex: 'root',
  router: { prefetchLinks: false },
}
