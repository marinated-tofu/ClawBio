// Every rule axe-core has (WCAG 2.2 A, AA and AAA, best practice and experimental; only the ones axe
// has retired are left out) on every page of the site, skill pages included, at a phone's and a
// desktop's width in light and dark. Fails on any violation, on sideways scroll, and on anything axe
// says to check yourself that is not checked here:
//   - text whose colours axe cannot work out (over a picture or a gradient) is measured on the screen;
//   - what is hidden in one view has to be shown, and so scanned, in another.
//   npm run build && npm run test:a11y          (A11Y_ONLY and A11Y_SHARD: see a11y-pages.ts)
/* oxlint-disable unicorn/consistent-function-scoping -- page.evaluate ships only the source of the function it is given, so its helpers stay inside */
import { AxeBuilder } from '@axe-core/playwright'
import axe from 'axe-core'
import type { Page } from 'playwright-core'
import { VIEWS, everyPage, scanPages } from './a11y-pages.ts'
import type { View } from './a11y-pages.ts'
import { revealAll } from './a11y-verify.ts'
import { contrastWords, textContrast } from './contrast.ts'
import { writeReport } from './lib.ts'

const RULES = axe
  .getRules()
  .filter((r) => !r.tags.includes('deprecated'))
  .map((r) => r.ruleId)
const CONTRAST = new Set(['color-contrast', 'color-contrast-enhanced'])
const HIDDEN = 'hidden-content'

interface Finding {
  page: string
  view: string
  rule: string
  message: string
  target: string
}
const findings: Finding[] = []
type AxeNode = Awaited<ReturnType<AxeBuilder['analyze']>>['violations'][number]['nodes'][number]
const targetOf = (n: AxeNode): string => n.target.join(' ')
const why = (n: AxeNode): string => n.failureSummary?.split('\n').slice(1, 3).join(' ').trim() ?? ''

interface Part {
  key: string
  page: string
  target: string
}
const hidden = new Map<string, Part>()
const shown = new Set<string>()

/** Which of the page's elements are shown, and which are not, by a name that is the same in every view. */
async function parts(page: Page, path: string, targets: string[]): Promise<void> {
  const found = await page.evaluate((selectors) => {
    const beside = (e: Element): Element[] => [...(e.parentElement?.children ?? [])]
    const nameOf = (el: Element): string => {
      const names: string[] = []
      for (let e: Element | null = el; e && e !== document.body; e = e.parentElement) {
        const same = beside(e).filter((x) => x.localName === e.localName)
        names.unshift(`${e.localName}:${String(same.indexOf(e))}`)
      }
      return names.join('>')
    }
    const frames = ['header.top', '#menu', '.page-bar', '.sidebar', '#sections', '#search', 'footer[aria-label="Site"]']
    const frame = (el: Element): string => frames.find((selector) => el.closest(selector)) ?? ''
    // Nothing in it is read out or reached: there is nothing for a rule to look at.
    const silent = (el: Element): boolean =>
      (el.closest('[aria-hidden="true"]') !== null &&
        el.querySelector(':is(a, button, input):not([tabindex="-1"]), [tabindex="0"]') === null) ||
      (el.textContent.trim() === '' && el.querySelector('img, svg, video, a, button, input') === null)
    const name = (el: Element): string =>
      frame(el) ? `${frame(el)} ${el.localName}.${el.classList[0] ?? ''}` : nameOf(el)
    return {
      shown: [...document.querySelectorAll('body *')]
        .filter((el) => el.checkVisibility())
        .map((el) => [frame(el), name(el)]),
      hidden: selectors.flatMap((s) => {
        const el = document.querySelector(s)
        return el && !silent(el) ? [[frame(el), name(el), s]] : []
      }),
    }
  }, targets)
  const key = ([frame = '', name = '']: string[]): string =>
    frame === '' ? `${path.replace(/\?.*$/u, '')} ${name}` : name
  for (const el of found.shown) {
    shown.add(key(el))
  }
  for (const el of found.hidden) {
    hidden.set(key(el), { key: key(el), page: path, target: el[2] ?? '' })
  }
}

async function scan(page: Page, path: string, view: View): Promise<void> {
  await revealAll(page)
  const report = await new AxeBuilder({ page }).options({ runOnly: { type: 'rule', values: RULES } }).analyze()
  const add = (rule: string, target: string, message: string): void => {
    findings.push({ page: path, view: view.name, rule, target, message })
  }
  const addAll = (rules: typeof report.violations, say: (n: AxeNode) => string): void => {
    for (const { id, node } of rules.flatMap((v) => v.nodes.map((n) => ({ id: v.id, node: n })))) {
      add(id, targetOf(node), say(node))
    }
  }
  const contrastAsked = report.incomplete.some((v) => CONTRAST.has(v.id))
  const unseen = report.incomplete.filter((v) => v.id === HIDDEN)
  addAll(report.violations, why)
  addAll(
    report.incomplete.filter((v) => !CONTRAST.has(v.id) && v.id !== HIDDEN),
    (n) => `not checked: ${why(n)}`,
  )
  await parts(
    page,
    path,
    unseen.flatMap((v) => v.nodes.map((n) => targetOf(n))),
  )
  for (const f of contrastAsked ? await textContrast(page) : []) {
    add('contrast on screen', f.selector, contrastWords(f))
  }
  if (await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)) {
    add('sideways scroll', 'html', 'the page is wider than the window')
  }
}

const pages = everyPage()
await scanPages(pages, scan, (page, view, message) => {
  findings.push({ page, view: view.name, rule: 'error', target: '', message })
})
for (const part of [...hidden.values()].filter((p) => !shown.has(p.key))) {
  findings.push({
    page: part.page,
    view: 'every view',
    rule: HIDDEN,
    target: part.target,
    message: 'never shown, so never scanned: show it in revealAll (a11y-verify.ts)',
  })
}
const file = writeReport('a11y.json', { rules: RULES, pages: pages.length, views: VIEWS.length, findings })
const byRule = Map.groupBy(findings, (f) => f.rule)
for (const [rule, list] of byRule) {
  console.log(`FAIL ${rule} (${String(list.length)})`)
  for (const f of list.slice(0, 10)) {
    console.log(`  ${f.page} ${f.view} ${f.target}: ${f.message}`)
  }
}
console.log(
  `a11y: ${String(RULES.length)} axe rules on ${String(pages.length)} pages x ${String(VIEWS.length)} views, ${String(findings.length)} findings. Report: ${file}`,
)
process.exit(findings.length > 0 ? 1 : 0)
