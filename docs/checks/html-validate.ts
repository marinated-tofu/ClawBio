// Runs html-validate on every built VitePress page: the docs (not the legacy decks copied as-is from
// public/) and the root pages of clawbio.ai. Every rule of html-validate's recommended, a11y (WCAG
// techniques H30, H32, H36, H37, H63, H67, H71) and document presets is on; the options and the
// rules switched off below each carry a reason. No finding is waived: VitePress' and its plugins'
// own markup is corrected as it is built (.vitepress/a11y-theme.ts).
//   npm run build && npm run test:html
import { readFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { HtmlValidate } from 'html-validate'
import type { ConfigData, Message } from 'html-validate'
import { startTag } from './html-findings.ts'
import type { Finding } from './html-findings.ts'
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
    // Subresource integrity is for other hosts' files: the site has none, and one may not come in without it.
    'require-sri': ['error', { target: 'crossorigin' }],
    // Titles are the page's H1 plus " | ClawBio". The longest ones are the Benchmarks page's headline and
    // a skill's full name; search engines cut a title at about 60 to 70 characters.
    'long-title': ['error', { maxlength: 73 }],
    // Custom properties, and the properties the build writes itself: a Markdown table column's alignment
    // and VitePress' own page element. The templates may not have any (vue/no-static-inline-styles).
    'no-inline-style': ['error', { allowedProperties: ['display', 'position', 'text-align'] }],
    // On, though the presets leave formatting to Prettier.
    'no-dup-class': 'error',
    'no-trailing-whitespace': 'error',
    'attribute-empty-style': 'error',
    'attribute-boolean-style': 'error',
  },
}

const SITE = join(import.meta.dirname, '..')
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
for (const rule of new Set(findings.map((f) => f.rule))) {
  const list = findings.filter((f) => f.rule === rule)
  const lines = list.slice(0, 3).map((f) => `${f.file}:${f.line} ${f.message} [${f.selector}] ${f.element}`)
  console.log(`FAIL ${rule} (${list.length}): ${lines.join('\n    ')}`)
}
const report = writeReport('html-validate.json', { presets: config.extends, pages: files.length, findings })
console.log(`html-validate: ${files.length} pages, ${findings.length} findings. Report: ${report}`)
process.exit(findings.length > 0 ? 1 : 0)
