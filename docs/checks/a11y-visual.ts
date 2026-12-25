// A second rule engine and a visual report. IBM Equal Access (accessibility-checker-engine: its
// "IBM_Accessibility" and "IBM_Accessibility_next" rule sets and WCAG 2.2) runs on every page of the
// site, skill pages included, at a desktop's and a phone's width, in light and dark. Every finding is
// outlined on a full-page screenshot, numbered, and listed in an HTML report:
//   .cache/test-results/a11y-visual/index.html  (+ one PNG per page and view with findings)
// Showcase pages also get a tab-order screenshot (each tab stop numbered, in order) and a
// landmarks-and-headings screenshot, the overlays tools such as Accessibility Insights draw.
//
// Gate: every result that is not a pass fails the run, IBM's recommendations included, and there is no
// list of exceptions. What IBM asks a person to check ("potential", "manual") is checked here, by a
// test of that very element (a11y-verify.ts); it fails when the test does, or when there is none.
//   npm run build && npm run test:a11y-visual          (A11Y_ONLY and A11Y_SHARD: see a11y-pages.ts)
/* oxlint-disable unicorn/consistent-function-scoping -- page.evaluate ships only the source of the function it is given, so its helpers stay inside */
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import type { Page } from 'playwright-core'
import { VIEWS, everyPage, scanPages } from './a11y-pages.ts'
import type { View } from './a11y-pages.ts'
import { forcedColours, installAnswers, installSearchAnswer, revealAll, zoomedText } from './a11y-verify.ts'
import { installColourAnswer } from './a11y-colour.ts'
import { contrastWords, textContrast } from './contrast.ts'
import { BASE, writeReport } from './lib.ts'

const SITE = join(import.meta.dirname, '..')
const OUT = join(SITE, '.cache/test-results/a11y-visual')
const ACE = join(SITE, 'node_modules/accessibility-checker-engine/ace.js')
/** Pages that also get tab-order and landmark screenshots. */
const SHOWCASE = new Set([BASE, `${BASE}docs/`, `${BASE}docs/skills/`, `${BASE}docs/tutorials/setup`])
/** Full-page screenshots are cut at this height (px): a few long pages run to 30,000 px. */
const MAX_SHOT = 12_000

type Level = 'violation' | 'review' | 'recommendation'
interface Box {
  x: number
  y: number
  w: number
  h: number
}
interface Finding {
  level: Level
  rule: string
  message: string
  snippet: string
  box: Box | null
  /** For a question: what the test of the element found wrong. */
  answer?: string
}
interface PageResult {
  page: string
  view: string
  findings: Finding[]
  shot?: string
  extra: string[]
  error?: string
}

/** Questions about colour: answered by measuring every text on the screen (contrast.ts). */
const CONTRAST = 'text_contrast_sufficient'
/** Questions about the whole page, each with its test. */
const PAGE_TESTS: Record<string, (page: Page, view: View) => Promise<string>> = {
  style_viewport_resizable: zoomedText,
  style_highcontrast_visible: async (page, view) => {
    const lost = await forcedColours(page, view.scheme)
    return lost
  },
}

/** IBM Equal Access on the loaded page: every result that is not a pass and that the page's own tests do not settle. */
async function ibm(page: Page): Promise<Finding[]> {
  await page.addScriptTag({ path: ACE })
  await installAnswers(page)
  await installSearchAnswer(page)
  await installColourAnswer(page)
  return page.evaluate(async () => {
    interface Issue {
      ruleId: string
      value: [string, string]
      message: string
      snippet: string
      node: Node
    }
    const { ace, a11yAnswers } = globalThis as unknown as {
      ace: { Checker: new () => { check: (d: Document, r: string[]) => Promise<{ results: Issue[] }> } }
      a11yAnswers: Record<string, (el: Element) => string | Promise<string>>
    }
    const report = await new ace.Checker().check(document, ['IBM_Accessibility', 'IBM_Accessibility_next', 'WCAG_2_2'])
    const elementOf = (node: Node): Element =>
      node instanceof Element ? node : (node.parentElement ?? document.documentElement)
    const boxOf = (el: Element): { x: number; y: number; w: number; h: number } | null => {
      const rect = el.getBoundingClientRect()
      const shown = rect.width + rect.height > 0
      return shown ? { x: rect.left + scrollX, y: rect.top + scrollY, w: rect.width, h: rect.height } : null
    }
    /** What the test of an element says to a question; nothing to add to a result that is not one. */
    const answerTo = async (r: Issue, el: Element): Promise<string | undefined> => {
      if (!['POTENTIAL', 'MANUAL'].includes(r.value[1])) {
        return undefined
      }
      const answer = await a11yAnswers[r.ruleId]?.(el)
      return answer ?? 'no test answers this'
    }
    const levelOf = ([policy, confidence]: [string, string]): Level => {
      if (policy === 'RECOMMENDATION') {
        return 'recommendation'
      }
      return confidence === 'FAIL' ? 'violation' : 'review'
    }
    const out = []
    // Choosing a tab replaces what is under it, so tab lists are tested last.
    const last = (r: Issue): number => Number(r.ruleId === 'aria_keyboard_handler_exists')
    const open = report.results
      .filter((x) => x.value[1] !== 'PASS' && x.value[0] !== 'INFORMATION')
      .toSorted((a, b) => last(a) - last(b))
    for (const r of open) {
      const el = elementOf(r.node)
      const answer = await answerTo(r, el)
      if (answer !== '') {
        out.push({
          level: levelOf(r.value),
          rule: r.ruleId,
          message: r.message,
          snippet: r.snippet.slice(0, 300),
          box: boxOf(el),
          ...(answer === undefined ? {} : { answer }),
        })
      }
    }
    scrollTo(0, 0)
    return out
  })
}

/** The questions that need the browser itself: the window's size, forced colours, a picture of the screen. */
async function settle(page: Page, view: View, findings: Finding[]): Promise<Finding[]> {
  const asked = findings.filter((f) => f.rule === CONTRAST && f.answer !== undefined)
  const low = asked.length > 0 ? await textContrast(page) : []
  const answers = new Map<string, string>()
  for (const [rule, ask] of Object.entries(PAGE_TESTS)) {
    if (findings.some((f) => f.rule === rule)) {
      answers.set(rule, await ask(page, view))
    }
  }
  const measured = low.map((f): Finding => ({
    level: 'review',
    rule: CONTRAST,
    message: 'Text below the contrast WCAG 2.2 asks for at level AAA',
    snippet: f.selector,
    box: null,
    answer: contrastWords(f),
  }))
  const left = findings.flatMap((f) => {
    const answer = asked.includes(f) ? '' : answers.get(f.rule)
    if (answer === undefined) {
      return [f]
    }
    return answer === '' ? [] : [{ ...f, answer }]
  })
  return [...left, ...measured]
}

const COLOURS: Record<Level, string> = { violation: '#d0021b', review: '#b45309', recommendation: '#1d4ed8' }

/** Draw a numbered outline around each finding's box. */
async function annotate(page: Page, findings: Finding[]): Promise<void> {
  const marks = findings.flatMap((f, i) => (f.box ? [{ ...f.box, n: i + 1, colour: COLOURS[f.level] }] : []))
  await page.evaluate((list) => {
    const layer = document.createElement('div')
    layer.dataset['a11yOverlay'] = ''
    layer.style.cssText =
      'position:absolute;inset:0 auto auto 0;width:0;height:0;z-index:2147483647;pointer-events:none'
    for (const m of list) {
      const box = document.createElement('div')
      box.style.cssText = `position:absolute;left:${m.x - 2}px;top:${m.y - 2}px;width:${m.w + 4}px;height:${m.h + 4}px;outline:3px solid ${m.colour};outline-offset:0`
      const tag = document.createElement('span')
      tag.textContent = String(m.n)
      tag.style.cssText = `position:absolute;left:-3px;top:-20px;background:${m.colour};color:#fff;font:700 12px/18px system-ui,sans-serif;padding:0 5px;border-radius:3px`
      box.append(tag)
      layer.append(box)
    }
    document.body.append(layer)
  }, marks)
}

async function removeOverlay(page: Page): Promise<void> {
  await page.evaluate(() => {
    for (const el of document.querySelectorAll('[data-a11y-overlay]')) {
      el.remove()
    }
  })
}

const fileName = (page: string, view: string, kind: string): string =>
  `${(page.replaceAll(/^\/+|\/+$/gu, '') || 'root').replaceAll(/[^a-z0-9]+/giu, '-')}--${view}--${kind}.png`

async function shoot(page: Page, name: string): Promise<string> {
  const height = await page.evaluate(() => document.documentElement.scrollHeight)
  const width = page.viewportSize()?.width ?? 1280
  await page.screenshot({
    path: join(OUT, name),
    fullPage: true,
    clip: { x: 0, y: 0, width, height: Math.min(height, MAX_SHOT) },
  })
  return name
}

/** Press Tab through the page and number each focused element, in order (at most 80 stops). */
async function tabOrder(page: Page): Promise<Box[]> {
  await page.evaluate(() => {
    ;(document.activeElement as HTMLElement | null)?.blur()
    window.scrollTo(0, 0)
  })
  const stops: Box[] = []
  for (let i = 0; i < 80; i += 1) {
    await page.keyboard.press('Tab')
    const box = await page.evaluate(() => {
      const el = document.activeElement
      if (!el || el === document.body) {
        return null
      }
      const r = el.getBoundingClientRect()
      return { x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height }
    })
    if (!box) {
      break
    }
    stops.push(box)
  }
  return stops
}

/** Outline landmarks (purple) and headings (green, with their level). */
async function landmarksAndHeadings(page: Page): Promise<void> {
  await page.evaluate(() => {
    const layer = document.createElement('div')
    layer.dataset['a11yOverlay'] = ''
    layer.style.cssText =
      'position:absolute;inset:0 auto auto 0;width:0;height:0;z-index:2147483647;pointer-events:none'
    const mark = (el: Element, label: string, colour: string): void => {
      const r = el.getBoundingClientRect()
      if (r.width + r.height === 0) {
        return
      }
      const box = document.createElement('div')
      box.style.cssText = `position:absolute;left:${r.left + scrollX}px;top:${r.top + scrollY}px;width:${r.width}px;height:${r.height}px;outline:2px solid ${colour}`
      const tag = document.createElement('span')
      tag.textContent = label
      tag.style.cssText = `position:absolute;left:0;top:0;background:${colour};color:#fff;font:700 11px/16px system-ui,sans-serif;padding:0 4px`
      box.append(tag)
      layer.append(box)
    }
    const landmarks =
      'header,nav,main,aside,footer,[role=banner],[role=navigation],[role=main],[role=complementary],[role=contentinfo],[role=search],[role=region],section[aria-label],form[aria-label]'
    for (const el of document.querySelectorAll(landmarks)) {
      const role = [el.getAttribute('role'), el.localName].find(Boolean)
      mark(el, [role, el.getAttribute('aria-label')].filter(Boolean).join(': '), '#7c3aed')
    }
    for (const el of document.querySelectorAll('h1,h2,h3,h4,h5,h6,[role=heading]')) {
      const level = el.getAttribute('aria-level')
      mark(el, level === null ? el.tagName.toLowerCase() : `h${level}`, '#047857')
    }
    document.body.append(layer)
  })
}

async function drawTabStops(page: Page, stops: Box[]): Promise<void> {
  await page.evaluate((list) => {
    const layer = document.createElement('div')
    layer.dataset['a11yOverlay'] = ''
    layer.style.cssText =
      'position:absolute;inset:0 auto auto 0;width:0;height:0;z-index:2147483647;pointer-events:none'
    for (const [i, s] of list.entries()) {
      const box = document.createElement('div')
      box.style.cssText = `position:absolute;left:${s.x - 2}px;top:${s.y - 2}px;width:${s.w + 4}px;height:${s.h + 4}px;outline:2px solid #0f766e`
      const tag = document.createElement('span')
      tag.textContent = String(i + 1)
      tag.style.cssText =
        'position:absolute;left:-10px;top:-10px;min-width:20px;height:20px;border-radius:10px;background:#0f766e;color:#fff;font:700 11px/20px system-ui,sans-serif;text-align:center'
      box.append(tag)
      layer.append(box)
    }
    document.body.append(layer)
  }, stops)
}

async function showcase(page: Page, r: PageResult): Promise<void> {
  await landmarksAndHeadings(page)
  r.extra.push(await shoot(page, fileName(r.page, r.view, 'landmarks')))
  await removeOverlay(page)
  await drawTabStops(page, await tabOrder(page))
  r.extra.push(await shoot(page, fileName(r.page, r.view, 'tab-order')))
  await removeOverlay(page)
}

const results: PageResult[] = []

/** Scan one page, then take the annotated and (for the showcase) overlay screenshots. */
async function scan(page: Page, path: string, view: View): Promise<void> {
  const r: PageResult = { page: path, view: view.name, findings: [], extra: [] }
  results.push(r)
  await revealAll(page)
  r.findings = await settle(page, view, await ibm(page))
  if (r.findings.length > 0) {
    await annotate(page, r.findings)
    r.shot = await shoot(page, fileName(r.page, r.view, 'findings'))
    await removeOverlay(page)
  }
  if (SHOWCASE.has(r.page)) {
    await showcase(page, r)
  }
}

const esc = (s: string): string =>
  s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;')

/** One section per page and view: the annotated screenshot and the numbered findings. */
function section(r: PageResult): string {
  const rows = r.findings
    .map(
      (f, i) =>
        `<tr class="${f.level}"><td>${i + 1}</td><td>${f.level}</td><td><code>${esc(f.rule)}</code></td><td>${esc(f.message)}${f.answer ? `<br>Tested: ${esc(f.answer)}` : ''}</td><td><code>${esc(f.snippet)}</code></td></tr>`,
    )
    .join('')
  const imgs = [r.shot, ...r.extra]
    .filter((x) => x !== undefined)
    .map(
      (x) =>
        `<a href="${esc(x)}"><img src="${esc(x)}" alt="${esc(`${r.page} ${r.view}: ${x.replace(/.*--/u, '').replace('.png', '')}`)}" loading="lazy"></a>`,
    )
    .join('')
  return `<section><h2>${esc(r.page)} <small>${r.view}</small></h2>${r.error ? `<p class="violation">Error: ${esc(r.error)}</p>` : ''}${imgs}${rows ? `<table><thead><tr><th>#</th><th>Level</th><th>Rule</th><th>Message</th><th>Element</th></tr></thead><tbody>${rows}</tbody></table>` : ''}</section>`
}

function html(summary: Record<string, number>): string {
  const shown = results.filter((r) => r.shot !== undefined || r.extra.length > 0 || r.error !== undefined)
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Accessibility visual report</title>
<style>body{font:15px/1.5 system-ui,sans-serif;margin:2rem;color:#111;background:#fff}img{max-width:48%;border:1px solid #ccc;margin:.25rem;vertical-align:top}
table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #ccc;padding:4px;text-align:left;vertical-align:top}code{word-break:break-all}
.violation td:nth-child(2){color:#d0021b;font-weight:700}.review td:nth-child(2){color:#b45309}section{border-top:2px solid #ddd;margin-top:2rem}
.legend span{display:inline-block;padding:0 6px;color:#fff;margin-right:6px;border-radius:3px}</style></head><body>
<h1>Accessibility visual report</h1>
<p>IBM Equal Access on ${summary['pages']} pages in ${VIEWS.length} views. Each finding is outlined and numbered on the page.</p>
<p class="legend"><span style="background:${COLOURS.violation}">violation</span><span style="background:${COLOURS.review}">needs review</span><span style="background:${COLOURS.recommendation}">recommendation</span><span style="background:#0f766e">tab stop</span><span style="background:#7c3aed">landmark</span><span style="background:#047857">heading</span></p>
<ul>${Object.entries(summary)
    .map(([k, v]) => `<li>${esc(k)}: ${v}</li>`)
    .join('')}</ul>
${shown.map((r) => section(r)).join('\n')}</body></html>`
}

rmSync(OUT, { recursive: true, force: true })
mkdirSync(OUT, { recursive: true })
const pages = everyPage()
await scanPages(pages, scan, (page, view, error) => {
  const r = results.find((x) => x.page === page && x.view === view.name)
  if (r) {
    r.error = error
  } else {
    results.push({ page, view: view.name, findings: [], extra: [], error })
  }
})
const all = results.flatMap((r) => r.findings.map((f) => ({ ...f, page: r.page, view: r.view })))
const errors = results.filter((r) => r.error !== undefined)
const count = (level: Level): number => all.filter((f) => f.level === level).length
const summary = {
  pages: pages.length,
  runs: results.length,
  violations: count('violation'),
  'questions whose test failed': count('review'),
  recommendations: count('recommendation'),
  'showcase screenshots': results.reduce((n, r) => n + r.extra.length, 0),
  errors: errors.length,
}
writeFileSync(join(OUT, 'index.html'), html(summary))
const file = writeReport('a11y-visual.json', { summary, findings: all, errors })
for (const [rule, list] of Map.groupBy(all, (f) => f.rule)) {
  console.log(`FAIL ${rule} (${String(list.length)})`)
  for (const f of list.slice(0, 8)) {
    console.log(`  ${f.page} ${f.view}: ${f.answer ?? f.message} ${f.snippet.slice(0, 120)}`)
  }
}
for (const r of errors) {
  console.log(`ERROR ${r.page} ${r.view}: ${r.error ?? ''}`)
}
console.log(
  `a11y-visual: ${JSON.stringify(summary)}\nReport: ${relative(process.cwd(), join(OUT, 'index.html'))}, ${file}`,
)
process.exit(all.length > 0 || errors.length > 0 ? 1 : 0)
