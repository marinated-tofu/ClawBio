// Automated accessibility check of the built site with axe-core + Playwright.
// Serves .vitepress/dist with `vitepress preview`, audits a sample of pages in light
// and dark mode against WCAG 2.2 A/AA, and fails on any violation.
//
//   npm run build && npm run test:a11y
//   SCREENSHOTS=dir npm run test:a11y   # also saves desktop screenshots (2x)
//   CHROMIUM_PATH=/path/to/chrome       # use a preinstalled Chromium
import { spawn } from 'node:child_process'
import { mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { AxeBuilder } from '@axe-core/playwright'
import { chromium } from 'playwright-core'

const PORT = 4173
const ORIGIN = `http://localhost:${PORT}`
const PAGES = [
  '/',
  '/guide/',
  '/guide/concepts/data-handling',
  '/skills/',
  '/skills/pharmgx-reporter',
  '/benchmarks/',
  '/community/',
  '/community/contributing',
]
const SHOTS = { home: '/', 'skills-catalog': '/skills/', 'skill-page': '/skills/pharmgx-reporter' }
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']

async function waitForServer(url, tries = 60) {
  for (let i = 0; i < tries; i++) {
    try {
      if ((await fetch(url)).ok) return
    } catch {
      // not up yet
    }
    await new Promise((r) => setTimeout(r, 500))
  }
  throw new Error(`preview server did not start at ${url}`)
}

const server = spawn('npx', ['vitepress', 'preview', '--port', String(PORT)], { stdio: 'ignore', detached: true })
let failed = 0
const report = []
let browser
try {
  await waitForServer(ORIGIN)
  browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined })
  for (const scheme of ['light', 'dark']) {
    const context = await browser.newContext({ colorScheme: scheme, viewport: { width: 1280, height: 900 } })
    const page = await context.newPage()
    for (const path of PAGES) {
      await page.goto(ORIGIN + path, { waitUntil: 'networkidle' })
      const { violations } = await new AxeBuilder({ page }).withTags(TAGS).analyze()
      report.push({ path, scheme, violations })
      const nodes = violations.reduce((n, v) => n + v.nodes.length, 0)
      console.log(
        `${violations.length ? '✗' : '✓'} ${scheme.padEnd(5)} ${path}  ${violations.length} violation(s), ${nodes} node(s)`,
      )
      for (const v of violations) {
        failed++
        console.log(`    [${v.impact}] ${v.id}: ${v.help}`)
        for (const n of v.nodes.slice(0, 3))
          console.log(`      ${n.target.join(' ')}  ${n.failureSummary?.split('\n')[1]?.trim() ?? ''}`)
      }
    }
    await context.close()
  }
  if (process.env.SCREENSHOTS) {
    const dir = process.env.SCREENSHOTS
    mkdirSync(dir, { recursive: true })
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 })
    const page = await context.newPage()
    for (const [name, path] of Object.entries(SHOTS)) {
      await page.goto(ORIGIN + path, { waitUntil: 'networkidle' })
      await page.screenshot({ path: join(dir, `${name}.png`) })
      console.log(`screenshot ${join(dir, `${name}.png`)}`)
    }
    await context.close()
  }
} finally {
  await browser?.close()
  process.kill(-server.pid)
}
writeFileSync('a11y-report.json', JSON.stringify(report, null, 2))
console.log(
  failed
    ? `\n${failed} accessibility violation(s) found`
    : `\nNo WCAG 2.2 A/AA violations on ${PAGES.length} pages x 2 colour schemes`,
)
process.exit(failed ? 1 : 0)
