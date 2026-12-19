// Chrome DevTools audit of the built site, after roboticscool-website's scripts/devtools-audit.mjs:
// for each audited page, Chrome DevTools for agents (chrome-devtools-mcp's CLI) checks 375, 768 and
// 1440px for sideways scrolling, lists console errors, and runs its Lighthouse audit (Accessibility,
// Best Practices, SEO); the Lighthouse CLI then measures Performance on a throttled phone (median of 3).
// Gates: Accessibility 100, Best Practices 100, Performance >= 90 (phone), LCP < 2.5 s, CLS < 0.1,
// TBT < 200 ms, no sideways scroll, no console errors. SEO is reported only. Waivers, each with a
// reason, live in checks/devtools-waivers.json (accessibility findings cannot be waived).
//   npm run build && npm run test:devtools        (DEVTOOLS_PAGES=all audits every sitemap URL;
//   DEVTOOLS_PAGES=skills/,guide/ audits those paths under the base)
// CHROME_DEVTOOLS / LIGHTHOUSE override the commands; CHROME_PATH points both at a Chrome binary.
import { execFile } from 'node:child_process'
import fs from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { promisify } from 'node:util'
import { BASE, chromePath, serve, writeReport } from './lib.ts'

const run = promisify(execFile)
const [cmd, ...pre] = (process.env.CHROME_DEVTOOLS ?? 'npx --yes -p chrome-devtools-mcp@1.13.0 chrome-devtools').split(
  ' ',
)
const [lhCmd, ...lhPre] = (process.env.LIGHTHOUSE ?? 'npx --yes lighthouse@13.9.1').split(' ')
const chrome = chromePath()
const LIMITS = { performance: 90, lcp: 2500, cls: 0.1, tbt: 200 }
const DEFAULT_PAGES = [
  '',
  'guide/',
  'guide/concepts/data-handling',
  'tutorials/',
  'tutorials/setup',
  'skills/',
  'skills/pharmgx-reporter',
  'skills/struct-predictor',
  'reference/skillmd-spec',
  'reference/mcp',
  'benchmarks/',
  'hackathon/berlin/',
  'community/',
  'contributing/',
]
type Waiver = { page: string; check: string; reason: string }
const waivers = (
  JSON.parse(await fs.readFile(new URL('./devtools-waivers.json', import.meta.url), 'utf8')) as { waivers: Waiver[] }
).waivers
if (waivers.some((w) => w.check.startsWith('accessibility'))) throw new Error('Accessibility findings cannot be waived')

const { origin, server } = await serve(Number(process.env.PORT ?? 4175))
const only = process.env.DEVTOOLS_PAGES?.split(',').filter((p) => p !== 'all')
let paths = (only?.length ? only : DEFAULT_PAGES).map((p) => BASE + p)
if (process.env.DEVTOOLS_PAGES === 'all') {
  const sitemap = await (await fetch(`${origin}${BASE}sitemap.xml`)).text()
  paths = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => new URL(m[1]!).pathname)
}

async function cli(...args: string[]): Promise<Record<string, unknown>> {
  const { stdout } = await run(cmd!, [...pre, ...args, '--output-format', 'json'], { maxBuffer: 32 * 1024 * 1024 })
  return stdout.trim() ? (JSON.parse(stdout) as Record<string, unknown>) : {}
}
/** evaluate_script wraps the value in a markdown message. */
const scriptValue = (reply: Record<string, unknown>) => {
  const match = /```json\n([\s\S]*?)\n```/.exec(typeof reply.message === 'string' ? reply.message : '')
  return match ? (JSON.parse(match[1]!) as { vw: number; scrollWidth: number; wide: string[] }) : null
}
const probe = `() => {
  const vw = document.documentElement.clientWidth
  const wide = [...document.querySelectorAll('body *')]
    .filter((el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.right > vw + 1 && getComputedStyle(el).position !== 'fixed' && !el.closest('[aria-hidden="true"]') && !(el.parentElement && el.parentElement.getBoundingClientRect().right > vw + 1) })
    .slice(0, 5).map((el) => el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.split(' ')[0] : ''))
  return { vw, scrollWidth: document.documentElement.scrollWidth, wide }
}`
/** Weighted audits of a Lighthouse category that did not pass. */
function failingAudits(
  report: {
    categories: Record<string, { auditRefs?: { id: string; weight: number }[] }>
    audits: Record<string, { score: number | null; details?: { items?: { node?: { selector?: string } }[] } }>
  },
  category: string,
): string[] {
  const below = (id: string) => {
    const score = report.audits[id]?.score
    return typeof score === 'number' && score < 1
  }
  const where = (id: string) => {
    const node = report.audits[id]?.details?.items?.[0]?.node
    return node?.selector ? `${id} at ${node.selector}` : id
  }
  return (report.categories[category]?.auditRefs ?? [])
    .filter((a) => a.weight > 0 && below(a.id))
    .map((a) => where(a.id))
}

const waived = (page: string, check: string) =>
  waivers.find((w) => (w.page === page || w.page === '*') && w.check === check)

const tmp = await fs.mkdtemp(path.join(os.tmpdir(), 'devtools-audit-'))
const probeFile = path.join(tmp, 'probe.js')
await fs.writeFile(probeFile, probe)
const pages = []
await cli('stop').catch(() => {})
await run(cmd!, [
  ...pre,
  'start',
  '--isolated',
  '--headless',
  '--no-usage-statistics',
  ...(chrome ? ['--executablePath', chrome] : []),
])
try {
  await cli('new_page', 'about:blank')
  for (const p of paths) {
    const url = origin + p
    const problems: string[] = []
    const waivedProblems: string[] = []
    const flag = (check: string, text: string) => (waived(p, check) ? waivedProblems.push(text) : problems.push(text))
    await cli('navigate_page', '2', '--type', 'url', '--url', url)
    const widths: Record<string, unknown> = {}
    for (const viewport of ['375x812x2,mobile,touch', '768x1024x2,mobile,touch', '1440x900x1']) {
      await cli('emulate', '2', '--viewport', viewport)
      await new Promise((r) => setTimeout(r, 800))
      const shape = scriptValue(
        await cli('evaluate_script', '--pageId', '2', '--waitForStableDom', 'false', '--sourcePath', probeFile),
      )
      const width = viewport.split('x')[0]!
      widths[width] = shape
      if (shape && shape.scrollWidth > shape.vw)
        flag(`overflow-${width}`, `scrolls sideways at ${width}px (${shape.scrollWidth}px: ${shape.wide.join(', ')})`)
    }
    await cli('emulate', '2')
    const consoleReply = await cli('list_console_messages', '2', '--types', 'error')
    const errors = (Object.values(consoleReply).find(Array.isArray) as unknown[] | undefined) ?? []
    if (errors.length) flag('console', `${errors.length} console error(s): ${JSON.stringify(errors).slice(0, 200)}`)

    // Lighthouse via DevTools for agents: accessibility, best practices, SEO (phone).
    const dir = path.join(tmp, String(pages.length))
    type Report = {
      categories: Record<string, { score: number | null; auditRefs?: { id: string; weight: number }[] }>
      audits: Record<
        string,
        { score: number | null; numericValue?: number; details?: { items?: { node?: { selector?: string } }[] } }
      >
    }
    let lhr: Report | undefined
    for (let attempt = 0; attempt < 2; attempt++) {
      await cli('lighthouse_audit', '2', '--device', 'mobile', '--outputDirPath', dir)
      const report = JSON.parse(await fs.readFile(path.join(dir, 'report.json'), 'utf8')) as Report
      lhr = report
      if (Object.values(report.categories).some((c) => c.score !== null)) break
    }
    const scores: Record<string, number | null> = {}
    for (const [id, c] of Object.entries(lhr!.categories))
      scores[id] = c.score === null ? null : Math.round(c.score * 100)
    for (const id of ['accessibility', 'best-practices']) {
      if ((scores[id] ?? 0) < 100) {
        const failed = failingAudits(lhr!, id)
        flag(id, `${id} ${scores[id]} (${failed.join(', ')})`)
      }
    }

    pages.push({
      path: p,
      scores,
      metrics: {} as Record<string, number>,
      widths,
      consoleErrors: errors,
      problems,
      waived: waivedProblems,
    })
  }
} finally {
  await cli('stop').catch(() => {})
}

// Performance via the Lighthouse CLI, after the DevTools browser has closed so the two never share the CPU:
// default mobile emulation (simulated slow 4G, 4x CPU slowdown), the median of DEVTOOLS_RUNS runs (default 3).
const RUNS = Number(process.env.DEVTOOLS_RUNS ?? 3)
try {
  for (const [i, page] of pages.entries()) {
    const url = origin + page.path
    const runs = []
    for (let r = 0; r < RUNS; r++) {
      const perfFile = path.join(tmp, `perf-${i}-${r}.json`)
      await run(
        lhCmd!,
        [
          ...lhPre,
          url,
          '--only-categories=performance',
          '--output=json',
          `--output-path=${perfFile}`,
          '--quiet',
          '--chrome-flags=--headless=new --no-sandbox',
        ],
        {
          env: { ...process.env, ...(chrome ? { CHROME_PATH: chrome } : {}) },
          maxBuffer: 64 * 1024 * 1024,
        },
      )
      const perf = JSON.parse(await fs.readFile(perfFile, 'utf8')) as {
        categories: Record<string, { score: number | null }>
        audits: Record<string, { numericValue?: number }>
      }
      runs.push({
        performance: Math.round((perf.categories.performance?.score ?? 0) * 100),
        lcp: Math.round(perf.audits['largest-contentful-paint']?.numericValue ?? NaN),
        cls: Number((perf.audits['cumulative-layout-shift']?.numericValue ?? NaN).toFixed(3)),
        tbt: Math.round(perf.audits['total-blocking-time']?.numericValue ?? NaN),
        fcp: Math.round(perf.audits['first-contentful-paint']?.numericValue ?? NaN),
      })
    }
    runs.sort((a, b) => a.performance - b.performance)
    const metrics = runs[Math.floor(runs.length / 2)]!
    page.metrics = metrics
    page.scores.performance = metrics.performance
    const flag = (check: string, text: string) =>
      waived(page.path, check) ? page.waived.push(text) : page.problems.push(text)
    if (!(metrics.performance >= LIMITS.performance))
      flag('performance', `performance ${metrics.performance} < ${LIMITS.performance}`)
    if (!(metrics.lcp < LIMITS.lcp)) flag('lcp', `LCP ${metrics.lcp} ms >= ${LIMITS.lcp}`)
    if (!(metrics.cls < LIMITS.cls)) flag('cls', `CLS ${metrics.cls} >= ${LIMITS.cls}`)
    if (!(metrics.tbt < LIMITS.tbt)) flag('tbt', `TBT ${metrics.tbt} ms >= ${LIMITS.tbt}`)
    console.log(
      `${page.problems.length ? 'FAIL' : 'ok  '} ${page.path}  ${Object.entries(page.scores)
        .map(([k, v]) => `${k} ${v ?? 'n/a'}`)
        .join(', ')}  LCP ${metrics.lcp}ms CLS ${metrics.cls} TBT ${metrics.tbt}ms` +
        (page.problems.length ? `\n       ${page.problems.join('\n       ')}` : ''),
    )
  }
} finally {
  await fs.rm(tmp, { recursive: true, force: true })
  server.close()
}
const failing = pages.filter((p) => p.problems.length)
const file = writeReport('devtools-audit.json', {
  site: origin + BASE,
  limits: LIMITS,
  lighthouseRuns: RUNS,
  waivers,
  pages,
})
console.log(`\ndevtools: ${pages.length} pages, ${failing.length} with problems. Report: ${file}`)
process.exit(failing.length ? 1 : 0)
