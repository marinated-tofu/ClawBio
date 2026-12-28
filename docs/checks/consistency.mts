import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import process from 'node:process'
import { Window } from 'happy-dom'
import { skills } from '../src/data/skills.ts'
import { REPO } from '../src/site.ts'
import { DIST, builtPages, writeReport } from './lib.ts'
import { BRITISH, americanWords, capitalWords } from './prose.ts'

const [, PYTHON = ''] = /requires-python = ">=([\d.]+)/u.exec(readFileSync(join(REPO, 'pyproject.toml'), 'utf8')) ?? []

interface Finding {
  readonly rule: string
  readonly page: string
  readonly detail: string
}
interface Waiver {
  readonly rule: string
  readonly page: string
  readonly detail?: string
  readonly owner: string
  readonly reason: string
}

const waivers = (
  JSON.parse(readFileSync(join(import.meta.dirname, 'consistency-waivers.json'), 'utf8')) as { waivers: Waiver[] }
).waivers.map((w) =>
  Object.assign(w, {
    ruleRe: new RegExp(`^(?:${w.rule})$`, 'u'),
    pageRe: new RegExp(w.page, 'u'),
    detailRe: w.detail === undefined ? null : new RegExp(w.detail, 'u'),
    used: 0,
  }),
)

const NAMES: readonly [RegExp, string][] = [
  [/\b(?:CLAWBIO|Clawbio|clawBio|ClawBIO)\b(?![-_])/gu, 'ClawBio'],
  [/\b(?:OPENCLAW|Openclaw|openClaw)\b/gu, 'OpenClaw'],
  [/\b(?:Github|GITHUB)\b/gu, 'GitHub'],
]

const MONTHS =
  'January|February|March|April|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec'
const OTHER_DATES: readonly RegExp[] = [
  /\b\d{1,2}(?:st|nd|rd|th)? (?:January|February|March|April|June|July|August|September|October|November|December) \d{4}\b/gu,
  new RegExp(String.raw`\b(?:${MONTHS})\.? \d{1,2}(?:st|nd|rd|th)?,? \d{4}\b`, 'gu'),
  /(?<![\w/.-])20\d\d-[01]\d-[0-3]\d(?![\w/.-])/gu,
  /\b\d{1,2}(?:st|nd|rd|th) (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}\b/gu,
]

const EMOJI = /(?!🦖)\p{Extended_Pictographic}/gu

const PROPER = new Set(
  `ClawBio OpenClaw GitHub Claude Code Codex Cursor Gemini OpenAI Anthropic Python R Docker
  Google Colab Slack Discord Telegram WhatsApp Linux Windows Mac Ubuntu Conda Bioconda Jupyter
  Nextflow Snakemake Galaxy PubMed ClinVar Ensembl gnomAD PharmGKB CPIC Biobank UK London Berlin Madrid
  Doha Glasgow Salerno Shanghai Imperial King's College University Crick Sidra Nebius Westminster
  English Spanish British European African Asian Latin American Mendelian Bayesian Markdown
  ChatGPT Copilot Mermaid Zenodo ORCID Monday Tuesday Wednesday Thursday Friday Saturday Sunday
  January February March April May June July August September October November December
  Jan Feb Mar Apr Jun Jul Aug Sep Oct Nov Dec I Corpas Manuel Fatumo Segun Guio Heidi Iacoangeli
  Genomebook Hackathon Qatar Spain Europe Africa Nigeria Brazil Mexico Chile Argentina Peru Colombia
  Medicine Institute Foundation Centre Center Trust Wellcome Genomics England Our Future Health
  All of Us Apple Microsoft Amazon AWS Azure Hugging Face Kaggle Zoom YouTube LinkedIn Twitter Luma
  Q&A TuringDB Nebius Modal Ollama Mistral Llama DeepSeek Qwen Kimi Grok Perplexity Notion Obsidian
  Homebrew PyPI Ruff Pytest pytest MkDocs Material Pages Actions Copilot SKILL.md Leiden Corpasome Pro BioNeMo Apache Cloudflare Sonnet Opus Haiku
  Haiju Yingcai Londonomics Ideathon Away Day SCGG SGDP DRI QMUL PHURI QBB WCPG IDEA INFLAMomx`.split(/\s+/u),
)

const PHRASES: readonly string[] = [
  ...skills.map((s) => s.title).filter((t) => t.includes(' ')),
  'Agent Package Manager',
  'BioNeMo Research Agent',
  'Agent Skills',
  'Factor V Leiden',
  'Genomic Intelligence',
  'Cell Genomics',
  'Our Future Health',
  'All of Us',
  'Hugging Face',
  'Google Colab',
  'Single Cell Portal',
  'Code Reviewer',
  'Precision Health',
  'Genomics England',
  'Global Talents',
  'World Congress',
  'Training School',
  'Webinar Latinoamericano',
  'London Bioinformatics Meetup',
  'Compute Engine',
  'Virtual Machines',
  'Code of Conduct',
  'Genome Compare',
  'GWAS Lookup',
  'UKB Navigator',
  'NutriGx Advisor',
  'Bio Orchestrator',
  'scRNA Orchestrator',
]

// A fresh window every few pages keeps memory flat (a window holds on to the documents it parsed):
// at 25 pages a window the check came within a few MB of its 1 GB heap.
const PAGES_PER_WINDOW = 10
let window = new Window()
let parser = new window.DOMParser()
let parsed = 0
async function parse(html: string): Promise<Doc> {
  parsed += 1
  if (parsed % PAGES_PER_WINDOW === 0) {
    await window.happyDOM.close()
    window = new Window()
    parser = new window.DOMParser()
  }
  return parser.parseFromString(html, 'text/html')
}
type Doc = ReturnType<typeof parser.parseFromString>
type El = NonNullable<ReturnType<Doc['querySelector']>>

const norm = (s: string): string =>
  s
    .replaceAll(/[\u00AD\u200B\u2060]/gu, '')
    .replaceAll(/\s+/gu, ' ')
    .trim()
function isTitleCase(heading: string): boolean {
  let plain = heading.replaceAll(EMOJI, '')
  for (const phrase of [...PHRASES].toSorted((a, b) => b.length - a.length)) {
    plain = plain.replaceAll(phrase, 'X')
  }
  return capitalWords(plain, PROPER).length >= 2
}

function headingText(h: El): string {
  const c = h.cloneNode(true)
  for (const a of c.querySelectorAll('.header-anchor, .VPBadge, .big, .visually-hidden')) {
    a.remove()
  }
  return norm(c.textContent)
}
function prose(root: El): string {
  const c = root.cloneNode(true)
  for (const x of c.querySelectorAll('code, kbd, script, style, svg, .header-anchor, div[class*="language-"]')) {
    x.remove()
  }
  const parts: string[] = []
  const textOf = (n: Node): void => {
    if (n.nodeType === 3) {
      parts.push(n.textContent ?? '')
    }
    for (const k of n.childNodes) {
      textOf(k)
    }
  }
  textOf(c as unknown as Node)
  return norm(parts.join(' ').replaceAll(/\S+\.(?:json|md|py|yaml|yml|ts|mts|csv|tsv|html)\b/gu, ' '))
}

const pages = builtPages().map((page) => ({ page, html: readFileSync(join(DIST, page), 'utf8') }))

const findings: Finding[] = []
const chromeSeen = new Set<string>()
const add = (rule: string, page: string, detail: string): void => {
  findings.push({ rule, page, detail })
}
const CHROME = '.VPNav, .VPSidebar, .VPLocalNav, .VPFooter, .VPDocFooter .pager'
const addChrome = (rule: string, detail: string): void => {
  if (!chromeSeen.has(rule + detail)) {
    chromeSeen.add(rule + detail)
    add(rule, '(shared top bar, sidebar or footer)', detail)
  }
}
const DECK = /^\/(?:workshop-(?:gwas-)?slides|docs\/presentations)\//u
const SLACK = 'https://join.slack.com/t/clawbioworkspace/shared_invite/'
const descriptions = new Map<string, string[]>()
const h1ByUrl = new Map<string, string>()
const sidebarLinks = new Map<string, { page: string; text: string; url: string }>()

const urlOf = (page: string): string =>
  `/${page.replace(/(?:^|\/)index\.html$/u, (m) => (m.startsWith('/') ? '/' : '')).replace(/\.html$/u, '')}`

for (const { page, html } of pages) {
  const doc = await parse(html)
  const isDocs = page.startsWith('docs/')
  const content = doc.querySelector('main')
  const isSkillPage = page.startsWith('docs/skills/') && page !== 'docs/skills/index.html'

  const links = [...doc.querySelectorAll('a[href]')]
  for (const a of links.filter((l) => !/^(?:mailto|tel|javascript):|^#/u.test(l.getAttribute('href') ?? ''))) {
    const href = a.getAttribute('href') ?? ''
    const target = a.getAttribute('target')
    const rel = a.getAttribute('rel') ?? ''
    const external = /^(?:https?:)?\/\//u.test(href) && !/^https?:\/\/(?:www\.)?clawbio\.ai(?:\/|$)/u.test(href)
    const path = href.replace(/[?#].*$/u, '')
    const label = `${norm(a.textContent).slice(0, 40)} -> ${href}`
    const report =
      a.closest(CHROME) === null
        ? (rule: string, d: string): void => {
            add(rule, page, d)
          }
        : addChrome
    if (/discord\.(?:gg|com\/invite)/u.test(href)) {
      report('chat', `Discord invite: ${label}`)
    }
    if (/slack\.com/u.test(href) && !href.startsWith(SLACK)) {
      report('chat', `Slack link other than the invite: ${label}`)
    }
    if (external) {
      if (target !== '_blank' || !/\bno(?:opener|referrer)\b/u.test(rel)) {
        report('links', `external link not in a new tab: ${label}`)
      }
    } else if (DECK.test(path)) {
      if (target !== '_blank') {
        report('links', `deck link not in a new tab: ${label}`)
      }
    } else if (target === '_blank' && !/\.(?:pdf|pptx|csv|tsv|json|zip|ipynb|txt)$/u.test(path)) {
      report('links', `internal link in a new tab: ${label}`)
    }
  }
  for (const a of doc.querySelectorAll('.VPSidebar a[href]')) {
    const text = norm(a.textContent)
    const url = (a.getAttribute('href') ?? '').replace(/#.*$/u, '')
    const key = `${text}\u0000${url}`
    if (!sidebarLinks.has(key)) {
      sidebarLinks.set(key, { page, text, url })
    }
  }

  const h1s = [...doc.querySelectorAll('h1')]
  const title = norm(doc.querySelector('title')?.textContent ?? '')
  if (h1s.length !== 1) {
    add('headings', page, `${String(h1s.length)} H1s`)
  }
  const h1 = h1s[0] === undefined ? '' : headingText(h1s[0])
  h1ByUrl.set(urlOf(page), h1)
  if (page !== 'index.html' && title !== `${h1} | ClawBio`) {
    add('headings', page, `<title> "${title}" is not "<H1> | ClawBio" (H1 "${h1}")`)
  }
  if (content !== null) {
    for (const h of content.querySelectorAll('h1, h2, h3, h4, h5, h6')) {
      const text = headingText(h)
      const emoji = text.match(EMOJI)
      if (emoji !== null) {
        add('headings', page, `emoji in heading: "${text}"`)
      }
      if (!isSkillPage && isTitleCase(text)) {
        add('headings', page, `title case: "${text}"`)
      }
    }
  }
  for (const el of doc.querySelectorAll(CHROME)) {
    const emoji = el.textContent.match(EMOJI)
    if (emoji !== null) {
      addChrome('emoji', `${emoji.join('')} in "${norm(el.textContent).slice(0, 60)}"`)
    }
  }
  for (const el of content?.querySelectorAll('.VPButton') ?? []) {
    const emoji = el.textContent.match(EMOJI)
    if (emoji !== null) {
      add('emoji', page, `${emoji.join('')} in the button "${norm(el.textContent).slice(0, 60)}"`)
    }
  }

  if (content !== null) {
    const text = prose(content)
    const historical = /^docs\/(?:presentations|reports|community\/changelog|releases)|^releases\//u.test(page)
    for (const re of isSkillPage ? [] : OTHER_DATES) {
      for (const m of text.matchAll(re)) {
        add('dates', page, m[0])
      }
    }
    if (!isSkillPage) {
      for (const [w, before] of americanWords(text)) {
        add('spelling', page, `${w} -> ${BRITISH[w.toLowerCase()] ?? ''} ("${before} ${w}")`)
      }
    }
    for (const [re, name] of NAMES) {
      for (const m of text.matchAll(re)) {
        add('names', page, `${m[0]} -> ${name}`)
      }
    }
    for (const m of historical
      ? []
      : text.matchAll(/(?<![\d,])(\d{2,3})\+?\s+(?:ClawBio\s+|bioinformatics\s+|AI\s+)?skills\b/gu)) {
      const n = Number(m[1])
      if (n >= 100 && n !== skills.length) {
        add('counts', page, `"${m[0]}" (the catalogue has ${String(skills.length)})`)
      }
    }
    for (const m of text.matchAll(
      /Python\s*(?:>=|≥)?\s*3\.(\d+)\s*(?:\+|or (?:newer|later|higher|above)|and (?:above|newer|later))/gu,
    )) {
      if (`3.${m[1] ?? ''}` !== PYTHON) {
        add('python', page, `"${m[0]}" (pyproject.toml requires ${PYTHON}+)`)
      }
    }
    const lower = ` ${text.toLowerCase()} `
    const count = (ws: string[]): number => ws.reduce((n, w) => n + lower.split(` ${w} `).length - 1, 0)
    const es = count(['el', 'los', 'las', 'del', 'que', 'para', 'una', 'con', 'por'])
    const en = count(['the', 'and', 'of', 'to', 'with', 'for', 'is', 'that'])
    const lang = doc.documentElement.getAttribute('lang') ?? ''
    if (es > 40 && es > en * 2 && !lang.startsWith('es')) {
      add('lang', page, `Spanish prose but lang="${lang}"`)
    }

    for (const img of content.querySelectorAll('img')) {
      const src = img.getAttribute('src') ?? ''
      if (!img.hasAttribute('alt')) {
        add('images', page, `no alt: ${src}`)
      }
      if (!img.hasAttribute('width') || !img.hasAttribute('height')) {
        add('images', page, `no width/height: ${src}`)
      }
    }
    if (!isDocs && content.querySelector('footer') !== null) {
      add('chrome', page, 'the page has its own footer (use the shared one)')
    }
  }
  if (
    !/^(?:index|(?:benchmarks|events|docs\/community)\/index|workshop-(?:gwas-)?slides\/index)\.html$/u.test(page) &&
    doc.querySelector('.VPSidebar') === null
  ) {
    add('chrome', page, 'no sidebar')
  }
  const description = doc.querySelector('meta[name="description"]')?.getAttribute('content') ?? ''
  descriptions.set(description, [...(descriptions.get(description) ?? []), page])
}

for (const [description, list] of descriptions) {
  if (list.length > 1) {
    for (const page of list) {
      add('descriptions', page, `shared by ${String(list.length)} pages: "${description.slice(0, 60)}"`)
    }
  }
}
for (const { page, text, url } of sidebarLinks.values()) {
  const h1 = h1ByUrl.get(url.replace(/\.html$/u, '')) ?? h1ByUrl.get(`${url.replace(/\/$/u, '')}/`)
  if (
    h1 !== undefined &&
    !/^https?:/u.test(url) &&
    // A title that is a sentence keeps its full stop on the page, and has none in the menu.
    text.replace(/\s+\(\d+\)$/u, '').toLowerCase() !== h1.replace(/\.$/u, '').toLowerCase()
  ) {
    add('nav-labels', page, `"${text}" opens "${h1}" (${url})`)
  }
}

const open: Finding[] = []
for (const f of findings) {
  const w = waivers.find((x) => x.ruleRe.test(f.rule) && x.pageRe.test(f.page) && (x.detailRe?.test(f.detail) ?? true))
  if (w === undefined) {
    open.push(f)
  } else {
    w.used += 1
  }
}
const byRule = new Map<string, { total: number; open: number }>()
for (const f of findings) {
  const r = byRule.get(f.rule) ?? { total: 0, open: 0 }
  r.total += 1
  byRule.set(f.rule, r)
}
for (const f of open) {
  const r = byRule.get(f.rule)
  if (r !== undefined) {
    r.open += 1
  }
}
const stale = waivers.filter((w) => w.used === 0)
const report = writeReport('consistency.json', {
  pages: pages.length,
  rules: Object.fromEntries(byRule),
  open,
  findings,
  waived: waivers.map(({ rule, page, detail, owner, reason, used }) => ({ rule, page, detail, owner, reason, used })),
})
console.log(`consistency: ${String(pages.length)} pages`)
for (const [rule, r] of [...byRule].toSorted(([a], [b]) => a.localeCompare(b))) {
  console.log(`  ${rule.padEnd(13)} ${String(r.total).padStart(5)} found, ${String(r.open).padStart(5)} not waived`)
}
for (const f of open.slice(0, Number(process.env['SHOW'] ?? 40))) {
  console.error(`  FAIL ${f.rule}: ${f.page}: ${f.detail}`)
}
for (const w of stale) {
  console.error(`  STALE waiver ${w.rule} ${w.page} ${w.detail ?? ''}`)
}
console.log(`report: ${report}`)
process.exitCode = open.length > 0 || stale.length > 0 ? 1 : 0
