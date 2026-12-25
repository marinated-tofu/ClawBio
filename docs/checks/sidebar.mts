// One navigation (site rule): every page of the site shows the sidebar, except the landing and
// Events pages (the top bar only) and the two workshop slide decks (full window, opened in a new tab). Reads the build.
//   npm run build && npm run test:sidebar
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import process from 'node:process'
import { DIST, builtPages } from './lib.ts'

/** The pages without a sidebar, each with its reason. */
const NO_SIDEBAR: Record<string, string> = {
  'index.html': 'the landing page: the top bar only',
  'events/index.html': 'the Events page: an event landing page, the top bar only',
  'benchmarks/index.html': 'the Benchmarks page: full-width bands, the top bar only',
  'workshop-slides/index.html': 'a slide deck: the full window, opened in a new tab',
  'workshop-gwas-slides/index.html': 'a slide deck: the full window, opened in a new tab',
  'docs/community/index.html': 'the community page: full-width bands, the top bar only',
}

const pages = builtPages()
const missing = pages.filter(
  (f) => !(f in NO_SIDEBAR) && !readFileSync(join(DIST, f), 'utf8').includes('id="section-pages"'),
)
const stale = Object.keys(NO_SIDEBAR).filter((f) => !pages.includes(f))

for (const f of missing) {
  console.error(`✗ ${f}: no sidebar (only ${Object.keys(NO_SIDEBAR).join(', ')} may have none)`)
}
for (const f of stale) {
  console.error(`✗ ${f}: listed as a page without a sidebar, but the build has no such page`)
}
if (missing.length + stale.length > 0) {
  process.exitCode = 1
} else {
  console.log(
    `sidebar: ${String(pages.length)} pages, all with the sidebar but the ${String(Object.keys(NO_SIDEBAR).length)} listed`,
  )
}
