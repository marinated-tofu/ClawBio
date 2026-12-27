import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import process from 'node:process'
import bench from '../../bench_runs/leaderboard.json' with { type: 'json' }
import { DIST } from './lib.ts'
import { key, markdownText, sentences, verbatim, visibleText } from './old-text.ts'

interface Page {
  readonly old: string
  readonly built: string
  readonly dropped?: Readonly<Record<string, string>>
  readonly run?: { readonly commit: string; readonly sentences: readonly string[] }
}
interface Source {
  readonly repo: string
  readonly commit: string
  readonly pages: readonly Page[]
}
interface Config extends Source {
  readonly docs: Source
}
interface Exception {
  readonly page: string
  readonly sentence: string
  readonly now: string
  readonly reason: string
}

const config = JSON.parse(readFileSync(join(import.meta.dirname, 'parity.json'), 'utf8')) as Config
const { exceptions } = JSON.parse(readFileSync(join(import.meta.dirname, 'parity-exceptions.json'), 'utf8')) as {
  exceptions: Exception[]
}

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
  for (const page of pages.filter((p) => !existsSync(join(DIST, p.built)))) {
    console.error(`✗ ${page.old}: ${page.built} is not built (run npm run build)`)
    failed = true
  }
  for (const page of pages.filter((p) => existsSync(join(DIST, p.built)))) {
    const builtText = visibleText(readFileSync(join(DIST, page.built), 'utf8'))
    const built = key(builtText)
    const builtExact = verbatim(builtText)
    const dropped = page.dropped ?? {}
    const past = page.run === undefined || page.run.commit === bench.commit ? [] : page.run.sentences
    for (const e of exceptions.filter((x) => x.page === page.old && past.includes(x.sentence))) {
      usedExceptions.add(e)
    }
    const old = await fetchOld(source, page.old)
    const all = sentences(page.old.endsWith('.md') ? markdownText(old) : visibleText(old))
    const counted = all.filter((s) => !(s in dropped) && !past.includes(s))
    const missing: string[] = []
    let excepted = 0
    for (const s of counted.filter((sentence) => !builtExact.includes(verbatim(sentence)))) {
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
