// Loads every built page (VitePress pages and the HTML decks copied from public/) in headless Chromium
// and lists console errors, uncaught page errors and 4xx/5xx responses from this site.
// Requests to other hosts are aborted (they are not ours to test, and CI has no stable network to them),
// so console noise caused by those aborts is ignored; everything served from dist must load cleanly.
//   npm run build && npm run test:sweep
import { chromium } from 'playwright-core'
import { builtPages, launchOptions, serve, writeReport } from './lib.ts'

const pages = builtPages()
const { origin, server } = await serve()
const browser = await chromium.launch(launchOptions())
const context = await browser.newContext({ viewport: { width: 1280, height: 860 }, deviceScaleFactor: 1 })
const external = new Set<string>()
await context.route(
  (u) => u.origin !== origin && !u.protocol.startsWith('data'),
  (r) => {
    external.add(new URL(r.request().url()).host)
    return r.abort('blockedbyclient')
  },
)
const bad: Record<string, string[]> = {}
const queue = [...pages]
async function worker() {
  for (let p = queue.shift(); p; p = queue.shift()) {
    const page = await context.newPage()
    const errs: string[] = []
    page.on('console', (m) => {
      if (m.type() !== 'error') return
      const text = m.text()
      // Aborted third-party requests (embeds, analytics) log ERR_BLOCKED_BY_CLIENT; not a site error.
      if (/ERR_BLOCKED_BY_CLIENT|net::ERR_FAILED/.test(text) && !m.location().url.startsWith(origin)) return
      if (/ERR_BLOCKED_BY_CLIENT/.test(text)) return
      errs.push(text.slice(0, 200))
    })
    page.on('pageerror', (e) => errs.push('PAGEERROR ' + e.message.slice(0, 200)))
    page.on('response', (r) => {
      if (r.status() >= 400 && r.url().startsWith(origin)) errs.push(`${r.status()} ${r.url().slice(origin.length)}`)
    })
    const res = await page.goto(origin + p, { waitUntil: 'load', timeout: 30000 }).catch((e: Error) => {
      errs.push('NAV ' + e.message.slice(0, 120))
      return null
    })
    if (res && !res.ok()) errs.push(`${res.status()} ${p}`)
    await page.waitForTimeout(250)
    if (errs.length) bad[p] = [...new Set(errs)]
    await page.close()
  }
}
await Promise.all(Array.from({ length: 4 }, worker))
await browser.close()
server.close()
const file = writeReport('sweep.json', {
  pages: pages.length,
  failing: Object.keys(bad).length,
  externalHostsBlocked: [...external].toSorted(),
  errors: bad,
})
console.log(`sweep: ${pages.length} pages, ${Object.keys(bad).length} with errors. Report: ${file}`)
for (const [p, e] of Object.entries(bad)) console.log(p + '\n   ' + e.join('\n   '))
process.exit(Object.keys(bad).length ? 1 : 0)
