// Owner rule 6: the pages ported from the old clawbio.ai keep their words. For each old page this
// reads the upstream HTML at the pinned commit (parity.json), splits its visible text into
// sentences and fails unless at least 98% of them appear in the built page. Formatting, case,
// punctuation, spacing and number values are ignored; a sentence counts as present when its
// letters appear in that order in the built page's text. Sentences dropped on purpose (a removed
// duplicate, a dead repository) are listed in parity.json with the reason, and must stay missing.
//   node checks/parity.mts          (after `npm run build`)
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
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
interface Config {
  readonly repo: string
  readonly commit: string
  readonly threshold: number
  readonly pages: readonly Page[]
}

const config = JSON.parse(readFileSync(join(import.meta.dirname, 'parity.json'), 'utf8')) as Config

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
      // Named entities are punctuation (&rarr;, &middot;, &amp;...), which the comparison ignores.
      .replaceAll(/&[a-z]+;/giu, ' ')
  )
}

/** Sentences of at least four words, from text with one block per line. */
export function sentences(text: string): string[] {
  const out = new Set<string>()
  for (const line of text.split('\n')) {
    for (const part of line
      .replaceAll(/\s+/gu, ' ')
      .trim()
      .split(/(?<=[.!?])\s+(?=[A-Z0-9"'(])/u)) {
      if (part.split(' ').filter((w) => /[a-z]/iu.test(w)).length >= 4) {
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

function upstream(file: string): string {
  try {
    return execFileSync('git', ['show', `${config.commit}:${file}`], {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    })
  } catch {
    return ''
  }
}

async function fetchOld(file: string): Promise<string> {
  const local = upstream(file)
  if (local) {
    return local
  }
  const response = await fetch(`https://raw.githubusercontent.com/${config.repo}/${config.commit}/${file}`)
  if (!response.ok) {
    throw new Error(`${file}: HTTP ${String(response.status)}`)
  }
  return response.text()
}

let failed = false
for (const page of config.pages) {
  const builtPath = join(HOME_DIST, page.built)
  if (!existsSync(builtPath)) {
    console.error(`✗ ${page.old}: ${page.built} is not built (run npm run build)`)
    failed = true
    continue
  }
  const built = key(visibleText(readFileSync(builtPath, 'utf8')))
  const dropped = page.dropped ?? {}
  const all = sentences(visibleText(await fetchOld(page.old)))
  const counted = all.filter((s) => !(s in dropped))
  const missing = counted.filter((s) => !built.includes(key(s)))
  const kept = counted.length - missing.length
  const share = counted.length > 0 ? kept / counted.length : 1
  const stale = Object.keys(dropped).filter((s) => built.includes(key(s)) || !all.includes(s))
  const ok = share >= config.threshold && stale.length === 0
  failed ||= !ok
  console.log(
    `${ok ? '✓' : '✗'} ${page.old} → ${page.built}: ${kept}/${counted.length} sentences (${(share * 100).toFixed(1)}%), ${Object.keys(dropped).length} dropped on purpose`,
  )
  if (!ok || process.argv.includes('--verbose')) {
    for (const s of missing) {
      console.log(`    missing: ${s}`)
    }
  }
  for (const s of stale) {
    const where = all.includes(s) ? 'on the page' : 'not on the old page'
    console.log(`    parity.json lists as dropped, but it is ${where}: ${s}`)
  }
}
process.exitCode = failed ? 1 : 0
