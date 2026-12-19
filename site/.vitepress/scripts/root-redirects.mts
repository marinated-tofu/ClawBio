// Writes the root pages' redirects (data/root-urls.json entries whose source is "redirect", such as
// /join/slack/) into the root pages' build (home/.vitepress/dist), one index.html each.
//   node .vitepress/scripts/root-redirects.mts [outDir]
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import type { LegacyUrl } from '../types.ts'
import { fileFor, redirectPage } from './redirects.mts'

const SITE = resolve(import.meta.dirname, '../..')
/** Page titles of the redirects, as the hand-written pages had them. */
const TITLES: Record<string, string> = { '/join/slack/': 'Join the ClawBio Slack' }

/** The redirect entries of root-urls.json. */
export const rootRedirects = (urls: LegacyUrl[]): LegacyUrl[] => urls.filter((entry) => entry[2] === 'redirect')

function main(): void {
  const out = resolve(process.argv[2] ?? join(SITE, 'home/.vitepress/dist'))
  const urls = JSON.parse(readFileSync(join(SITE, '.vitepress/data/root-urls.json'), 'utf8')) as LegacyUrl[]
  for (const [from, to] of rootRedirects(urls)) {
    const file = join(out, fileFor(from))
    mkdirSync(dirname(file), { recursive: true })
    writeFileSync(file, redirectPage(to, 'Redirecting to', TITLES[from]))
  }
  console.log(`[root-redirects] ${String(rootRedirects(urls).length)} -> ${out}`)
}

if (process.argv[1] && import.meta.url === new URL(`file://${resolve(process.argv[1])}`).href) {
  main()
}
