// Repository-link check (`npm run test:repo-links`). The site renders the repository's content
// (Markdown files, skills, the licence) as its own pages, so no page may send a reader to GitHub
// to read it, and the site is clawbio.ai, so no link names clawbio.ai or docs.clawbio.ai absolutely. Fails on any href in the built site (.vitepress/dist, root pages and docs) to
// github.com/ClawBio/ClawBio/(blob|tree|edit|raw)/..., unless checks/repo-links-allow.json lists it
// with a reason. The repository itself, its issues, discussions, pull requests, releases and
// commits stay links to GitHub. Reports every remaining github.com link by kind.
// Uses node: builtins only.
//   npm run test:repo-links          (after `npm run build`)
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import process from 'node:process'
import { HOME_DIST, walk, writeReport } from './lib.ts'

interface Allow {
  readonly href: string
  readonly reason: string
}
const allow = (
  JSON.parse(readFileSync(join(import.meta.dirname, 'repo-links-allow.json'), 'utf8')) as { allow: Allow[] }
).allow.map((a) => ({ href: a.href, reason: a.reason, re: new RegExp(a.href, 'u'), used: false }))

const CONTENT =
  /^https:\/\/(?:github\.com\/ClawBio\/ClawBio\/(?:blob|tree|edit|raw)\/|(?:www\.|docs\.)?clawbio\.ai(?:[/?#]|$))/u
const HREF = /<a\b[^>]*?\shref="(https:\/\/(?:github\.com|(?:www\.|docs\.)?clawbio\.ai)[^"]*)"/gu

/** The kind of a github.com link, for the report. */
function kind(url: string): string {
  const m = /^https:\/\/github\.com\/ClawBio\/ClawBio\/?([^/?#]*)/u.exec(url)
  if (m === null) {
    return 'other repositories and profiles'
  }
  return m[1] === '' ? 'the repository' : `ClawBio/ClawBio/${m[1]}`
}

const failures: { page: string; href: string }[] = []
const kinds = new Map<string, number>()
// The presentation decks served as static HTML from public/ stay as they are (the owner's call).
const isStaticDeck = (page: string): boolean =>
  page.startsWith('docs/') && existsSync(join(import.meta.dirname, '../public', page.slice('docs/'.length)))
for (const page of walk(HOME_DIST).filter((f) => f.endsWith('.html') && !isStaticDeck(f))) {
  const html = readFileSync(join(HOME_DIST, page), 'utf8')
  for (const [, href = ''] of html.matchAll(HREF)) {
    const url = href.replaceAll('&amp;', '&')
    kinds.set(kind(url), (kinds.get(kind(url)) ?? 0) + 1)
    if (!CONTENT.test(url)) {
      continue
    }
    const waiver = allow.find((a) => a.re.test(url))
    if (waiver === undefined) {
      failures.push({ page, href: url })
    } else {
      waiver.used = true
    }
  }
}

const stale = allow.filter((a) => !a.used)
for (const f of failures.slice(0, 40)) {
  console.error(`FAIL ${f.page}: links to the repository's content on GitHub: ${f.href}`)
}
for (const a of stale) {
  console.error(`STALE allowance (matches nothing; remove it): ${a.href}`)
}
const counts = Object.fromEntries([...kinds].toSorted(([, a], [, b]) => b - a))
const report = writeReport('repo-links.json', { failures, counts })
console.log(
  `repo-links: ${failures.length} links to repository content, ${stale.length} stale allowances. ` +
    `github.com links by kind: ${JSON.stringify(counts)}. Report: ${report}`,
)
process.exit(failures.length > 0 || stale.length > 0 ? 1 : 0)
