// axe-core (WCAG 2.0/2.1/2.2 A and AA) on every hand-written VitePress page and an even sample of the generated
// skill pages, at 390 and 1440px wide in light and dark. Fails on any violation or sideways scroll.
//   npm run build && npm run test:a11y          (A11Y_SKILLS=n changes the sample size, default 12)
import { AxeBuilder } from '@axe-core/playwright'
import { chromium, type Page } from 'playwright-core'
import { BASE, launchOptions, localOnly, pageSets, sample, serve, writeReport } from './lib.ts'

// 'experimental' adds rules axe has not yet made default, such as label-content-name-mismatch (WCAG 2.5.3).
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'experimental']
const { handWritten, skills } = pageSets()
const NOT_FOUND = `${BASE}this-page-does-not-exist`
const skillSample = sample(skills, Number(process.env.A11Y_SKILLS ?? 12))
const pages = [...handWritten, ...skillSample, NOT_FOUND]
const { origin, server } = await serve()
const browser = await chromium.launch(launchOptions())

type Result = {
  page: string
  width: number
  scheme: string
  violations: { id: string; impact: string | null; targets: string[] }[]
  overflow: boolean
  error?: string
}
const results: Result[] = []
const failed = (r: Result) => Boolean(r.error ?? (r.overflow || r.violations.length > 0))
const describe = (r: Result) =>
  [r.error, r.overflow ? 'overflow' : '', ...r.violations.map((v) => `${v.id}(${v.targets.length}) ${v.targets[0]}`)]
    .filter(Boolean)
    .join('; ')

/** Load one page, run axe on it and check for sideways scroll; fills in r. */
async function scan(page: Page, r: Result): Promise<void> {
  const res = await page.goto(origin + r.page, { waitUntil: 'load' })
  const status = res?.status() ?? 0
  if (status !== (r.page === NOT_FOUND ? 404 : 200)) throw new Error(`HTTP ${status}`)
  // Render every section so axe can measure contrast below the fold (the theme defers them with
  // content-visibility: auto for speed; skipped content would only show up as 'incomplete').
  await page.addStyleTag({ content: '.vp-doc * { content-visibility: visible !important; }' })
  await page.evaluate(() => document.fonts.ready)
  const axe = await new AxeBuilder({ page }).withTags(TAGS).analyze()
  r.violations = axe.violations.map((v) => ({
    id: v.id,
    impact: v.impact ?? null,
    targets: v.nodes.slice(0, 5).map((n) => n.target.join(' ')),
  }))
  r.overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)
}
try {
  // The four width x scheme passes run side by side, one browser context each.
  const combos = [390, 1440].flatMap((width) => (['light', 'dark'] as const).map((scheme) => [width, scheme] as const))
  await Promise.all(
    combos.map(async ([width, scheme]) => {
      const context = await browser.newContext({
        viewport: { width, height: 900 },
        deviceScaleFactor: 1,
        reducedMotion: 'reduce',
        colorScheme: scheme,
      })
      // VitePress keeps the chosen scheme in localStorage; set it so the toggle state matches.
      await context.addInitScript((s) => localStorage.setItem('vitepress-theme-appearance', s), scheme)
      await localOnly(context, origin)
      const page = await context.newPage()
      for (const path of pages) {
        const r: Result = { page: path, width, scheme, violations: [], overflow: false }
        await scan(page, r).catch((e: Error) => (r.error = e.message))
        results.push(r)
        if (failed(r)) console.log(`FAIL ${path} ${width}px ${scheme}: ${describe(r)}`)
      }
      await context.close()
    }),
  )
} finally {
  await browser.close()
  server.close()
}
const failing = results.filter(failed)
const file = writeReport('a11y.json', {
  tags: TAGS,
  pages: pages.length,
  handWritten: handWritten.length,
  skillSample: skillSample.length,
  notFoundPage: 1,
  runs: results.length,
  failing: failing.length,
  results: failing,
})
console.log(
  `a11y: ${pages.length} pages (${handWritten.length} hand-written, ${skillSample.length} skills, 404) x 4 = ${results.length} scans, ${failing.length} failing. Report: ${file}`,
)
process.exit(failing.length ? 1 : 0)
