// Every gate of the site, in parallel (`npm run check:all`; `npm run verify` is the static half).
//
//   1. generate      once: the generated pages, sidebars and facts the static gates read.
//   2. static gates  in parallel: formatting, oxlint, ESLint, Stylelint, markdownlint, front matter,
//                    cspell, the design lint, the token check, vue-tsc and the unit tests.
//   3. build         (check:all only) the whole site, as pages.yml builds it.
//   4. output gates  (check:all only) in parallel: the browser and output checks on the build.
//                    DevTools (Lighthouse) runs alone after them, as performance scores measured
//                    on a busy CPU would be wrong.
//
// Each line of output is prefixed with its check's name. A failing check does not stop the others;
// the summary table lists them all and the exit code is 1 when any failed.
//   node scripts/check-all.mts [--static]     CHECK_JOBS=<n> sets how many run at once.
import { spawn } from 'node:child_process'
import os from 'node:os'
import path from 'node:path'
import process from 'node:process'

const SITE = path.join(import.meta.dirname, '..')

/** The checks, by their npm script names (package.json). */
const STATIC = [
  'format:check',
  'lint:oxlint',
  'lint:eslint',
  'lint:style',
  'lint:md',
  'lint:frontmatter',
  'lint:spell',
  'lint:design',
  'check:tokens',
  'typecheck',
  'test',
]
const OUTPUT = [
  'test:a11y',
  'test:a11y-visual',
  'test:html',
  'test:links',
  'test:files',
  'test:sweep',
  'test:visual',
  'test:e2e',
  'test:size',
  'test:http',
  'guard',
  'test:cvd',
  'test:repo-links',
]
/** Run alone, after the output gates (it measures performance). */
const SERIAL = ['test:devtools']

interface Result {
  readonly name: string
  readonly code: number
  readonly seconds: number
}

const cpus = os.availableParallelism()
const staticJobs = Number(process.env['CHECK_JOBS'] ?? Math.max(2, cpus))
// Each browser gate starts its own Chromium: half the CPUs keeps them from starving each other.
const browserJobs = Number(process.env['CHECK_JOBS'] ?? Math.max(2, Math.floor(cpus / 2)))
const width = Math.max(...[...STATIC, ...OUTPUT, ...SERIAL, 'generate', 'build'].map((n) => n.length))

/** Writes `chunk` line by line, each line prefixed with the check's name. */
function prefixer(name: string, out: NodeJS.WriteStream): (chunk: Buffer) => void {
  let rest = ''
  const label = `${name.padEnd(width)} | `
  return (chunk) => {
    const lines = (rest + chunk.toString()).split('\n')
    rest = lines.pop() ?? ''
    for (const line of lines) {
      out.write(`${label}${line}\n`)
    }
  }
}

/** Runs one npm script; resolves with its exit code (never rejects). */
async function run(name: string): Promise<Result> {
  const start = performance.now()
  // PORT is the servers' port: each gate picks its own (0, a free one, or its default).
  const { PORT: _port, ...env } = process.env
  const child = spawn('npm', ['run', '--silent', name], { cwd: SITE, env: { ...env, FORCE_COLOR: '0' } })
  child.stdout.on('data', prefixer(name, process.stdout))
  child.stderr.on('data', prefixer(name, process.stderr))
  const code = await new Promise<number>((resolve) => {
    child.on('error', () => {
      resolve(1)
    })
    child.on('close', (exit) => {
      resolve(exit ?? 1)
    })
  })
  return { name, code, seconds: (performance.now() - start) / 1000 }
}

/** Runs `names` with at most `jobs` at a time, in order of start. */
async function pool(names: readonly string[], jobs: number): Promise<Result[]> {
  const queue = [...names]
  const results: Result[] = []
  // Each worker takes the next check when its last one ends.
  const worker = async (): Promise<void> => {
    const name = queue.shift()
    if (name !== undefined) {
      results.push(await run(name))
      await worker()
    }
  }
  await Promise.all(Array.from({ length: Math.min(jobs, names.length) }, worker))
  return names.map((n) => results.find((r) => r.name === n)).filter((r) => r !== undefined)
}

const onlyStatic = process.argv.includes('--static')
const results: Result[] = []
const generate = await run('generate')
results.push(generate)
if (generate.code === 0) {
  results.push(...(await pool(STATIC, staticJobs)))
}
if (!onlyStatic) {
  const build = await run('build')
  results.push(build)
  if (build.code === 0) {
    results.push(...(await pool(OUTPUT, browserJobs)), ...(await pool(SERIAL, 1)))
  }
}

const failed = results.filter((r) => r.code !== 0)
const ran = new Set(results.map((r) => r.name))
const skipped = [...STATIC, ...(onlyStatic ? [] : ['build', ...OUTPUT, ...SERIAL])].filter((n) => !ran.has(n))
process.stdout.write(`\n${'check'.padEnd(width)}  result   time\n${'-'.repeat(width + 16)}\n`)
for (const r of results) {
  process.stdout.write(
    `${r.name.padEnd(width)}  ${(r.code === 0 ? 'pass' : 'FAIL').padEnd(7)}  ${r.seconds.toFixed(1)}s\n`,
  )
}
for (const name of skipped) {
  process.stdout.write(`${name.padEnd(width)}  skipped (an earlier step failed)\n`)
}
process.stdout.write(
  `\n${results.length - failed.length} passed, ${failed.length} failed${skipped.length > 0 ? `, ${skipped.length} skipped` : ''}\n`,
)
process.exitCode = failed.length > 0 || skipped.length > 0 ? 1 : 0
