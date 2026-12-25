// What the whole site shares: where it is served, and which file of the repository is which page.
import { existsSync } from 'node:fs'
import { join, matchesGlob, posix } from 'node:path'
import process from 'node:process'

export const GITHUB = 'https://github.com/ClawBio/ClawBio'
export const SITE = 'https://clawbio.ai'
/** The folder that the site is served from: / on clawbio.ai, /<repository>/ on a preview (`SITE_BASE`). */
export const BASE = (process.env['SITE_BASE'] ?? '/').replace(/\/?$/u, '/')

/** The docs/ folder, where every command runs (the build bundles this file elsewhere), and the repository. */
export const DOCS = process.cwd()
export const REPO = join(DOCS, '..')

/** The site's pages, as globs in docs/: every Markdown file there, but notes that are not for readers. */
export const PAGES = [
  '**/*.{md,mdx}',
  '!{README,SITE-RULES,genomebook,skill-highlights,atlas-benchmark-preflight}.md',
  '!{archive,checks,node_modules,public,redirects-dist,src,talks,test-results}/**',
]

/** The path of a page's address from its file: home/ is the site's root, and the rest is under docs/. */
export const pathOf = (file: string): string =>
  (file.startsWith('home/') ? file.slice('home/'.length) : `docs/${file.toLowerCase()}`).replace(/\.mdx?$/u, '')

/** The address of a path: a folder's own page is the folder. */
export const addressOf = (path: string): string => `/${path.replace(/(?:^|(?<=\/))index$/u, '')}`

/** The files outside docs/ that a page shows whole. */
const SHOWN: Record<string, string> = {
  'README.md': '/docs/',
  skills: '/docs/skills/',
  'CONTRIBUTING.md': '/docs/contributing/',
  'SECURITY.md': '/docs/reference/security',
  'GOVERNANCE.md': '/docs/community/governance',
  'MAINTAINERS.md': '/docs/community/maintainers',
}

const isPage = (file: string): boolean =>
  existsSync(join(DOCS, file)) && PAGES.slice(1).every((glob) => !matchesGlob(file, glob.slice(1)))

/** The address of the page for a file or folder of the repository, if it has one. */
export function pageOf(path: string): string | undefined {
  const skill = /^skills\/([^/]+)(?:\/SKILL\.md)?$/u.exec(path)?.[1]
  if (skill !== undefined) {
    return existsSync(join(REPO, 'skills', skill, 'SKILL.md')) ? `/docs/skills/${skill}` : undefined
  }
  const file = /^docs(?:\/(.*))?$/u.exec(path)?.[1] ?? ''
  const name = file.replace(/\.md$/u, '')
  const found = [file, `${name}.md`, `${name}.mdx`, posix.join(name, 'index.md'), posix.join(name, 'index.mdx')].find(
    (f) => /\.mdx?$/u.test(f) && isPage(f),
  )
  return path.startsWith('docs') && found !== undefined ? addressOf(pathOf(found)) : SHOWN[path]
}
