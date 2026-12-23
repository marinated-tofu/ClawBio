// html-validate on every built VitePress page: the docs (not the legacy decks copied as-is from
// public/) and the root pages of clawbio.ai. Every rule of html-validate's recommended, a11y (WCAG
// techniques H30, H32, H36, H37, H63, H67, H71) and document presets is on; the options and the
// rules switched off below each carry a reason. Findings in VitePress' and its plugins' own markup,
// which the site cannot change without forking the default theme, are waived one by one in
// html-validate-waivers.json (rule, selector or message pattern, and why); a waiver that matches
// nothing fails the run, so the list cannot go stale.
//   npm run build && npm run test:html
import { readFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { HtmlValidate } from 'html-validate'
import type { ConfigData, Message } from 'html-validate'
import { BASE, DIST, HOME_DIST, fromPublic, walk, walkRoot, writeReport } from './lib.ts'

const config: ConfigData = {
  root: true,
  extends: ['html-validate:recommended', 'html-validate:a11y', 'html-validate:document'],
  rules: {
    // HTML5 ids: VitePress derives heading ids from heading text ("_1-exome-summary", em dashes);
    // the HTML standard allows any id without spaces, so only the HTML4 form is relaxed.
    'valid-id': ['error', { relaxed: true }],
    // A bare "&" followed by a space is valid HTML5 text; ambiguous ampersands are still errors.
    'no-raw-characters': ['error', { relaxed: true }],
    // VitePress puts the sidebar's group headings (<h2>) before the page's <h1> in source order, so a
    // page may start at <h2>; skipped levels and a second <h1> are still errors. The page having
    // exactly one <h1> is axe's page-has-heading-one, which test:a11y runs.
    'heading-level': ['error', { minInitialRank: 'h2' }],
    // Off: subresource integrity is for third-party hosts; every script and stylesheet is same-origin.
    'require-sri': 'off',
    // Off: Vue and VitePress set CSS custom properties through style attributes at render; the
    // templates themselves are checked by vue/no-static-inline-styles.
    'no-inline-style': 'off',
    // Off: Vue's class merging (a component's root class plus the caller's) repeats class names in
    // the output; harmless, and not under the templates' control.
    'no-dup-class': 'off',
    // Off: whitespace in generated output (Prettier formats the sources).
    'no-trailing-whitespace': 'off',
    // Off: `disabled` and `disabled=""` are both valid; markdown-it task lists and Vue SSR pick the form.
    'attribute-boolean-style': 'off',
    'attribute-empty-style': 'off',
    // Off: titles are the page's H1 plus " | ClawBio"; Lighthouse SEO (100) checks them.
    'long-title': 'off',
  },
}

interface Waiver {
  rule: string
  /** Regular expression on the finding's CSS selector. */
  selector?: string
  /** Regular expression on the finding's message. */
  message?: string
  /** Regular expression on the page's file, relative to site/. */
  file?: string
  /** Regular expression on the element's start tag as written in the page. */
  element?: string
  reason: string
}
interface Finding {
  file: string
  line: number
  rule: string
  message: string
  selector: string
  element: string
}

const SITE = join(import.meta.dirname, '..')
const { waivers } = JSON.parse(readFileSync(join(import.meta.dirname, 'html-validate-waivers.json'), 'utf8')) as {
  waivers: Waiver[]
}

/** The built pages: docs pages that VitePress rendered, and the root pages (not redirect stubs). */
function pages(): string[] {
  const docs = walk(DIST)
    .filter((f) => f.endsWith('.html'))
    .filter((f) => !fromPublic(BASE + f.replace(/(^|\/)index\.html$/u, '$1')))
    .map((f) => join(DIST, f))
    .filter((f) => !readFileSync(f, 'utf8').includes('http-equiv="refresh"'))
  const home = walkRoot()
    .filter((f) => f.endsWith('.html'))
    .map((f) => join(HOME_DIST, f))
    .filter((f) => !readFileSync(f, 'utf8').includes('http-equiv="refresh"'))
  return [...docs, ...home]
}

const matches = (w: Waiver, f: Finding): boolean =>
  w.rule === f.rule &&
  (w.selector === undefined || new RegExp(w.selector, 'u').test(f.selector)) &&
  (w.message === undefined || new RegExp(w.message, 'u').test(f.message)) &&
  (w.file === undefined || new RegExp(w.file, 'u').test(f.file)) &&
  (w.element === undefined || new RegExp(w.element, 'u').test(f.element))

/**
 * The start tag of the element a finding is about. html-validate points inside the start tag (its
 * name or an attribute) or at the end tag; for an end tag, walk back to the start tag it closes.
 */
function startTag(html: string, offset: number): string {
  let start = html.lastIndexOf('<', offset)
  const close = /^<\/([a-z][a-z0-9-]*)/iu.exec(html.slice(start))
  if (close?.[1] !== undefined) {
    const tag = new RegExp(`<(/?)${close[1]}[\\s>]`, 'giu')
    const before = [...html.slice(0, start).matchAll(tag)].toReversed()
    let depth = 1
    for (const t of before) {
      depth += t[1] === '/' ? 1 : -1
      if (depth === 0) {
        start = t.index
        break
      }
    }
  }
  const text = html.slice(start)
  return text.slice(0, text.indexOf('>') + 1).slice(0, 300)
}

const toFinding = (file: string, html: string, m: Message): Finding => ({
  file: relative(SITE, file),
  line: m.line,
  rule: m.ruleId,
  message: m.message,
  selector: m.selector ?? '',
  element: startTag(html, m.offset),
})

const validator = new HtmlValidate(config)
const files = pages()
const findings: Finding[] = []
for (const file of files) {
  const report = await validator.validateFile(file)
  const html = readFileSync(file, 'utf8')
  findings.push(...report.results.flatMap((r) => r.messages.map((m) => toFinding(file, html, m))))
}
const used = new Map<Waiver, number>(waivers.map((w) => [w, 0]))
const failing = findings.filter((f) => {
  const w = waivers.find((x) => matches(x, f))
  if (w) {
    used.set(w, (used.get(w) ?? 0) + 1)
  }
  return !w
})
const stale = waivers.filter((w) => used.get(w) === 0)
for (const rule of new Set(failing.map((f) => f.rule))) {
  const list = failing.filter((f) => f.rule === rule)
  const lines = list.slice(0, 3).map((f) => `${f.file}:${f.line} ${f.message} [${f.selector}] ${f.element}`)
  console.log(`FAIL ${rule} (${list.length}): ${lines.join('\n    ')}`)
}
for (const w of stale) {
  console.log(`STALE waiver (matches nothing; remove it): ${JSON.stringify(w)}`)
}
const report = writeReport('html-validate.json', {
  presets: config.extends,
  pages: files.length,
  findings: findings.length,
  waived: findings.length - failing.length,
  waivers: waivers.map((w) => ({ ...w, matched: used.get(w) })),
  failing,
})
console.log(
  `html-validate: ${files.length} pages, ${findings.length} findings, ${findings.length - failing.length} waived (${waivers.length} waivers), ${failing.length} failing, ${stale.length} stale waivers. Report: ${report}`,
)
process.exit(failing.length > 0 || stale.length > 0 ? 1 : 0)
