import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import process from 'node:process'
import { pageOf } from '../src/site.ts'
import { DIST, builtPages, writeReport } from './lib.ts'

const REPO_FILE = /^https:\/\/github\.com\/ClawBio\/ClawBio\/(?:blob|tree|raw)\/[^/]+\/([^?#]*)/u
const OWN_SITE = /^https:\/\/(?:www\.|docs\.)?clawbio\.ai(?:[/?#]|$)/u
const hasPage = (url: string): boolean => {
  const file = REPO_FILE.exec(url)?.[1]?.replace(/\/$/u, '')
  return OWN_SITE.test(url) || (file !== undefined && pageOf(decodeURI(file)) !== undefined)
}
const HREF = /<a\b[^>]*?\shref="(https:\/\/(?:github\.com|(?:www\.|docs\.)?clawbio\.ai)[^"]*)"/gu

function kind(url: string): string {
  const m = /^https:\/\/github\.com\/ClawBio\/ClawBio\/?([^/?#]*)/u.exec(url)
  if (m === null) {
    return 'other repositories and profiles'
  }
  return m[1] === '' ? 'the repository' : `ClawBio/ClawBio/${m[1]}`
}

const failures: { page: string; href: string }[] = []
const kinds = new Map<string, number>()
for (const page of builtPages()) {
  const html = readFileSync(join(DIST, page), 'utf8')
  for (const [, href = ''] of html.matchAll(HREF)) {
    const url = href.replaceAll('&amp;', '&')
    kinds.set(kind(url), (kinds.get(kind(url)) ?? 0) + 1)
    if (hasPage(url)) {
      failures.push({ page, href: url })
    }
  }
}

for (const f of failures.slice(0, 40)) {
  console.error(`FAIL ${f.page}: links to GitHub for something the site has a page for: ${f.href}`)
}
const counts = Object.fromEntries([...kinds].toSorted(([, a], [, b]) => b - a))
const report = writeReport('repo-links.json', { failures, counts })
console.log(
  `repo-links: ${failures.length} links to files that have a page here. ` +
    `github.com links by kind: ${JSON.stringify(counts)}. Report: ${report}`,
)
process.exit(failures.length > 0 ? 1 : 0)
