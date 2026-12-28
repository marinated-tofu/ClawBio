import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import process from 'node:process'

const REPO = join(import.meta.dirname, '../..')
const KEPT = [/^(?:docs\/public\/docs\/presentations|slides)\//u, /^skills\/[^/]+\/(?:examples|tests|demo|web)\//u]
const html = execFileSync('git', ['ls-files', '-z', '*.html'], { cwd: REPO, encoding: 'utf8' })
  .split('\0')
  .filter((f) => f !== '')
const bad = html.filter((f) => !KEPT.some((re) => re.test(f)))
for (const f of bad) {
  console.error(`FAIL ${f}: hand-written HTML; write the page in Markdown`)
}
console.log(`no-html: ${html.length} tracked .html files, ${bad.length} outside the kept decks and skill examples.`)
process.exit(bad.length > 0 ? 1 : 0)
