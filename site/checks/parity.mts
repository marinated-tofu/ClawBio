// Owner rule 6: the pages ported from the old clawbio.ai and the old docs.clawbio.ai keep their
// words, word for word. For each old page this reads the upstream HTML (ClawBio/ClawBio) or the old
// MkDocs Markdown (ClawBio/docs) at the pinned commit (parity.json), splits its visible text into
// sentences and fails unless every one of them appears in the built page as written: case,
// spelling, punctuation, dates and numbers count; only spacing and Markdown/HTML formatting are
// ignored. The only other ways a sentence may be missing:
//   - parity.json "dropped": left out on purpose (a removed duplicate, a dead repository), with the
//     reason; it must stay missing.
//   - parity-exceptions.json: an approved change of wording (a live count, the Python version read
//     from pyproject.toml...), with the text the site shows instead and the reason.
//   node checks/parity.mts          (after `npm run build`; reads ClawBio/docs from GitHub)
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import process from 'node:process'
import { HOME_DIST } from './lib.ts'

interface Page {
  /** The old page, a path in the upstream repository. */
  readonly old: string
  /** The built page, a path under .vitepress/dist. */
  readonly built: string
  /** Sentences of the old page that were left out on purpose, with the reason. */
  readonly dropped?: Readonly<Record<string, string>>
}
interface Source {
  readonly repo: string
  readonly commit: string
  readonly pages: readonly Page[]
}
interface Config extends Source {
  /** The old docs.clawbio.ai (MkDocs): each page's Markdown at its pinned commit. */
  readonly docs: Source
}
interface Exception {
  /** The old page, as in parity.json. */
  readonly page: string
  /** The old sentence, as this check prints it. */
  readonly sentence: string
  /** What the site shows instead; `#` stands for any number (a count read at build time). */
  readonly now: string
  readonly reason: string
}

const config = JSON.parse(readFileSync(join(import.meta.dirname, 'parity.json'), 'utf8')) as Config
/** The approved exceptions: old sentences the site may show in other words, each with its reason. */
const { exceptions } = JSON.parse(readFileSync(join(import.meta.dirname, 'parity-exceptions.json'), 'utf8')) as {
  exceptions: Exception[]
}

/** The named entities the old pages use, as characters. */
const ENTITIES: Readonly<Record<string, string>> = {
  amp: '&',
  lt: '<',
  gt: '>',
  quot: '"',
  apos: "'",
  nbsp: ' ',
  ldquo: '\u201C',
  rdquo: '\u201D',
  lsquo: '\u2018',
  rsquo: '\u2019',
  mdash: '\u2014',
  ndash: '\u2013',
  middot: '\u00B7',
  rarr: '\u2192',
  larr: '\u2190',
  times: '\u00D7',
  hellip: '\u2026',
  copy: '\u00A9',
  sum: '\u2211',
  Sigma: '\u03A3',
  le: '\u2264',
  ge: '\u2265',
  asymp: '\u2248',
  bull: '\u2022',
  check: '\u2713',
  darr: '\u2193',
  uarr: '\u2191',
  plusmn: '\u00B1',
  deg: '\u00B0',
  micro: '\u00B5',
}

/** Every tag but the inline text ones ends a block: a sentence never spans a badge, cell or chip. */
const BLOCK = /<\/?(?!(?:a|strong|em|b|i|code|sup|sub|abbr|small|mark|kbd|q|cite|dfn|var|s|u)\b)[a-z][^>]*>/giu

/** The visible text of an HTML document, one block per line. */
export function visibleText(html: string): string {
  return (
    html
      .replaceAll(/<(script|style|svg|noscript|template|head)\b[\s\S]*?<\/\1>/giu, ' ')
      .replaceAll(/<!--[\s\S]*?-->/gu, ' ')
      .replaceAll(BLOCK, '\n')
      .replaceAll(/<[^>]+>/gu, '')
      .replaceAll(/&#x([\da-f]+);/giu, (_, hex: string) => String.fromCodePoint(Number.parseInt(hex, 16)))
      .replaceAll(/&#(\d+);/gu, (_, dec: string) => String.fromCodePoint(Number(dec)))
      // Named entities are written out (&ldquo; -> “); one this table does not know becomes a space.
      .replaceAll(/&([a-z]+);/giu, (_, name: string) => ENTITIES[name] ?? ' ')
  )
}

/** The fewest words (with a letter) a text needs to count as a sentence. */
const MIN_WORDS = 4

/** Sentences of at least MIN_WORDS words, from text with one block per line. */
export function sentences(text: string): string[] {
  const out = new Set<string>()
  for (const line of text.split('\n')) {
    for (const part of line
      .replaceAll(/\s+/gu, ' ')
      .trim()
      .split(/(?<=[.!?])\s+(?=[A-Z0-9"'(])/u)) {
      if (part.split(' ').filter((w) => /[a-z]/iu.test(w)).length >= MIN_WORDS) {
        out.add(part)
      }
    }
  }
  return [...out]
}

/**
 * Letters only, lower case, each number as `0`: what a sentence is compared by. Numbers are left
 * out because the new pages read counts (skills, stars, tests, benchmark scores) live at build time,
 * so they differ from the old page's copy by design; the words around them must not. A month is
 * compared by its first three letters, and a whole date ("26 Jul 2026", 2026-07-26) as a number,
 * as the site writes every date "26 Jul 2026".
 */
export function key(text: string): string {
  return text
    .normalize('NFKD')
    .toLowerCase()
    .replaceAll(
      /\b(jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)(?:uary|ruary|ch|il|e|y|ust|tember|ober|ember)\b/gu,
      '$1',
    )
    .replaceAll(/\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2} (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec) \d{4}\b/gu, '0')
    .replaceAll(/[\d][\d,.]*/gu, '0')
    .replaceAll(/[^a-z0]/gu, '')
}

/** A sentence as written: whitespace collapsed, nothing else changed (case, punctuation, numbers and dates count). */
export function verbatim(text: string): string {
  return text
    .normalize('NFKC')
    .replaceAll(/[\u00AD\u200B-\u200D\uFEFF]/gu, '')
    .replaceAll(/\s+/gu, ' ')
    .replaceAll(/ (?=[,.;:!?)\]])|(?<=[([]) /gu, '')
    .trim()
}

/** Keyboard keys as MkDocs (pymdownx.keys) and the site write them: ++ctrl+alt+t++ is "Ctrl+Alt+T". */
function keys(spec: string): string {
  return spec
    .split('+')
    .map((k) => (k.length <= 1 ? k.toUpperCase() : k.charAt(0).toUpperCase() + k.slice(1)))
    .join('+')
}

/** A Markdown block's text: a link as its text, no images, icons, attribute lists or emphasis marks. */
function inline(block: string): string {
  return block
    .replaceAll(/!\[[^\]]*\]\([^)]*\)/gu, ' ')
    .replaceAll(/\[([^\]]*)\]\([^)]*\)|\[([^\]]*)\]\[[^\]]*\]/gu, (_, a?: string, b?: string) => a ?? b ?? '')
    .replaceAll(/\{[:#.][^}]*\}|\{\s*\.[^}]*\}|\{\s*(?:width|height|target|title)=[^}]*\}/gu, '')
    .replaceAll(/:(?:material|fontawesome|octicons|simple)-[\w-]+:/gu, '')
    .replaceAll(/\+\+([\w+-]+)\+\+/gu, (_, k: string) => keys(k))
    .replaceAll(/\[\^[^\]]*\]/gu, '')
    .replaceAll(/`([^`]*)`/gu, (_, code: string) =>
      code.replaceAll('<', '&lt;').replaceAll('*', '&#42;').replaceAll('_', '&#95;'),
    )
    .replaceAll(
      /\*\*(?=\S)([\s\S]*?\S)\*\*|(?<!\w)__(?=\S)([\s\S]*?\S)__(?!\w)/gu,
      (_, a?: string, b?: string) => a ?? b ?? '',
    )
    .replaceAll(
      /(?<![\w*])\*(?=\S)([^*]*?\S)\*(?![\w*])|(?<![\w_])_(?=\S)([^_]*?\S)_(?![\w_])/gu,
      (_, a?: string, b?: string) => a ?? b ?? '',
    )
    .replaceAll(/<(?![a-z/!])/giu, '&lt;')
    .replace(/\s+\{#[\w-]+\}$/u, '')
    .trim()
}

/**
 * The visible text of an old MkDocs page, one block per line: front matter, code, icons, attribute
 * lists and Markdown syntax removed, a link as its text, an admonition or tab as its title, the
 * lines of a paragraph joined.
 */
export function markdownText(md: string): string {
  const blocks: string[] = []
  let current: string[] = []
  const flush = (): void => {
    if (current.length > 0) {
      blocks.push(current.join(' '))
      current = []
    }
  }
  const body = md
    .replace(/^---\n[\s\S]*?\n---\n/u, '')
    .replaceAll(/<!--[\s\S]*?-->/gu, ' ')
    .replaceAll(/^\s*(`{3,}|~{3,})[^\n]*\n[\s\S]*?^\s*\1\s*$/gmu, '\n')
  for (const raw of body.split('\n')) {
    let line = raw.trim()
    if (line === '' || /^(?:\*\[[^\]]*\]:|\[\^?[^\]]*\]:\s|-{3,}$|\|?\s*:?-{3,})/u.test(line)) {
      flush()
      continue
    }
    const admonition = /^(?:!!!|\?\?\?\+?)\s*[\w-]+(?:\s+[\w-]+)*(?:\s+"([^"]*)")?\s*$/u.exec(line)
    const tab = /^===\+?\s+"([^"]*)"\s*$/u.exec(line)
    if (admonition !== null || tab !== null) {
      flush()
      blocks.push((admonition?.[1] ?? tab?.[1] ?? '').trim())
      continue
    }
    const startsBlock = /^(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|>|\|)/u.test(line)
    if (startsBlock) {
      flush()
    }
    line = line
      .replace(/^#{1,6}\s+/u, '')
      .replace(/^(?:>\s*)+/u, '')
      .replace(/^(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?/u, '')
    if (line.startsWith('|')) {
      blocks.push(...line.split('|'))
      continue
    }
    current.push(line)
    if (/ {2}$/u.test(raw) || /<br\s*\/?>$/u.test(raw)) {
      flush()
    }
  }
  flush()
  return visibleText(blocks.map((b) => inline(b)).join('\n'))
}

/**
 * The text of a built page's JavaScript chunk: the panels of a tab group other than the first are
 * rendered in the browser, so their text is only there.
 */
function chunkText(built: string): string {
  const name = `${built.replace(/\.html$/u, '').replaceAll('/', '_')}.md.`
  const assets = join(HOME_DIST, 'assets')
  const chunk = readdirSync(assets).find((f) => f.startsWith(name) && f.endsWith('.js') && !f.endsWith('.lean.js'))
  if (chunk === undefined) {
    return ''
  }
  // The text is in the string literals, in order: a paragraph's text nodes and its inline <code>
  // are separate literals, so they are joined with nothing between them.
  // Element names (o(`code`, ...)), attribute names and values ({class:`line`}) are literals too:
  // a literal is text unless it is a call's first argument followed by more, or a property.
  const source = readFileSync(join(assets, chunk), 'utf8')
  const literals: string[] = []
  for (const m of source.matchAll(/"(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`/gu)) {
    const before = source.slice(Math.max(0, m.index - 40), m.index)
    const after = source.slice(m.index + m[0].length, m.index + m[0].length + 1)
    if (after === ':' || /:\s*$/u.test(before) || (/[\w$]\(\s*$/u.test(before) && after === ',')) {
      continue
    }
    literals.push(m[0])
  }
  const js = literals
    .map((l) => l.slice(1, -1))
    .join('')
    .replaceAll(/\\u([\da-f]{4})/giu, (_, hex: string) => String.fromCodePoint(Number.parseInt(hex, 16)))
    .replaceAll(/\\([nt])/gu, ' ')
    .replaceAll(/\\(.)/gu, '$1')
  return visibleText(js)
}

/** Whether the page shows an exception's text; `#` in it stands for any number (a live count). */
function shows(builtExact: string, now: string): boolean {
  const pattern = verbatim(now)
    .split('#')
    .map((part) => part.replaceAll(/[.*+?^${}()|[\]\\]/gu, String.raw`\$&`))
    .join(String.raw`[\d,.]+`)
  return new RegExp(pattern, 'u').test(builtExact)
}

function gitShow(commit: string, file: string): string {
  try {
    return execFileSync('git', ['show', `${commit}:${file}`], {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    })
  } catch {
    return ''
  }
}

async function fetchOld(source: Source, file: string): Promise<string> {
  const local = source === config ? gitShow(source.commit, file) : ''
  if (local) {
    return local
  }
  const response = await fetch(`https://raw.githubusercontent.com/${source.repo}/${source.commit}/${file}`)
  if (!response.ok) {
    throw new Error(`${file}: HTTP ${String(response.status)}`)
  }
  return response.text()
}

let failed = false
const usedExceptions = new Set<Exception>()
for (const [source, pages] of [
  [config, config.pages],
  [config.docs, config.docs.pages],
] as const) {
  for (const page of pages) {
    const builtPath = join(HOME_DIST, page.built)
    if (!existsSync(builtPath)) {
      console.error(`✗ ${page.old}: ${page.built} is not built (run npm run build)`)
      failed = true
      continue
    }
    const builtText = `${visibleText(readFileSync(builtPath, 'utf8'))}\n${chunkText(page.built)}`
    const built = key(builtText)
    const builtExact = verbatim(builtText)
    const dropped = page.dropped ?? {}
    const old = await fetchOld(source, page.old)
    const all = sentences(page.old.endsWith('.md') ? markdownText(old) : visibleText(old))
    const counted = all.filter((s) => !(s in dropped))
    const missing: string[] = []
    let excepted = 0
    for (const s of counted) {
      if (builtExact.includes(verbatim(s))) {
        continue
      }
      const exception = exceptions.find((e) => e.page === page.old && e.sentence === s)
      if (exception !== undefined && shows(builtExact, exception.now)) {
        usedExceptions.add(exception)
        excepted += 1
      } else {
        missing.push(s)
      }
    }
    const kept = counted.length - missing.length
    const stale = Object.keys(dropped).filter((s) => built.includes(key(s)) || !all.includes(s))
    const ok = missing.length === 0 && stale.length === 0
    failed ||= !ok
    console.log(
      `${ok ? '✓' : '✗'} ${page.old} → ${page.built}: ${kept}/${counted.length} sentences word for word${excepted > 0 ? ` (${String(excepted)} approved exceptions)` : ''}, ${Object.keys(dropped).length} dropped on purpose`,
    )
    for (const s of missing) {
      console.log(`    missing: ${s}`)
    }
    for (const s of stale) {
      const where = all.includes(s) ? 'on the page' : 'not on the old page'
      console.log(`    parity.json lists as dropped, but it is ${where}: ${s}`)
    }
  }
}
for (const e of exceptions.filter((x) => !usedExceptions.has(x))) {
  failed = true
  console.log(
    `✗ parity-exceptions.json: stale (the sentence is on the page, or the exception's text is not): ${e.page}: ${e.sentence}`,
  )
}
process.exitCode = failed ? 1 : 0
