import { existsSync } from 'node:fs'
import { join, matchesGlob, posix } from 'node:path'
import process from 'node:process'

export const GITHUB = 'https://github.com/ClawBio/ClawBio'
export const SITE = 'https://clawbio.ai'
export const BASE = (process.env['SITE_BASE'] ?? '/').replace(/\/?$/u, '/')

/** The docs/ folder, where every command runs (the build bundles this file elsewhere), and the repository. */
export const DOCS = process.cwd()
export const REPO = join(DOCS, '..')

export const PAGES = [
  '**/*.{md,mdx}',
  '!{README,SITE-RULES,genomebook,skill-highlights,atlas-benchmark-preflight}.md',
  '!{archive,checks,node_modules,public,redirects-dist,src,talks,test-results}/**',
]

export const pathOf = (file: string): string =>
  (file.startsWith('home/') ? file.slice('home/'.length) : `docs/${file.toLowerCase()}`).replace(/\.mdx?$/u, '')

export const addressOf = (path: string): string => `/${path.replace(/(?:^|(?<=\/))index$/u, '')}`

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
