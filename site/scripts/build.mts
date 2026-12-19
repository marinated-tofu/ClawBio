// The one build of the whole deployable site (`npm run build` in site/, `make site` at the root).
// Writes site/.output/: the root pages of clawbio.ai plus the docs at docs/, exactly what
// pages.yml uploads to GitHub Pages and preview.yml pushes to a fork's gh-pages.
//
//   1. generate      .vitepress/scripts/generate.mts: checks skills/catalog.json against the skill
//                    folders, reads the leaderboard from benchmarks.html, writes every docs page,
//                    the skill index, facts and sidebars (fails on any coverage or URL problem).
//   2. vitepress     VitePress build at DOCS_BASE (default /docs/) to .vitepress/dist.
//   3. agent files   robots.txt and the agent-skills index in dist.
//   4. redirects     the docs.clawbio.ai -> clawbio.ai/docs/ bundle in redirects-dist/.
//   5. stage         the repository root (minus .git, .github, docs/, site/ and other sources the
//                    docs replace) plus dist at docs/, into .output/.
//   6. live numbers  scripts/build_site.py fills the staged index.html's data-stat spans (stars,
//                    forks, contributors, skill and test counts). It stays Python because it shares
//                    build_catalog() with scripts/generate_catalog.py and the pytest suite; when no
//                    Python with PyYAML is found the committed numbers are kept, with a warning.
//
// Environment: DOCS_BASE (docs base path), SITE_PREVIEW=1 (no CNAME, adds .nojekyll: a fork's
// gh-pages preview must not claim clawbio.ai), SITE_LIVE_NUMBERS=0 (skip step 6).
// `--only <step>[,<step>]` runs just those steps (the ClawBio/docs cutover workflow runs
// `--only redirects`, which needs nothing else).
import { execFileSync } from 'node:child_process'
import { cpSync, existsSync, mkdirSync, rmSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import process from 'node:process'

const SITE = path.join(import.meta.dirname, '..')
const REPO = path.join(SITE, '..')
const OUT = path.join(SITE, '.output')
/** Repository paths that are sources, not pages: the docs site renders or replaces them. */
const NOT_SERVED = new Set(['.github', 'docs', 'site'])

function step(name: string, command: string, args: string[], cwd = SITE): void {
  process.stdout.write(`\n[build] ${name}\n`)
  execFileSync(command, args, { cwd, stdio: 'inherit', env: process.env })
}

/** A Python that can import yaml (needed by scripts/generate_catalog.py), or null. */
function findPython(): [string, string[]] | null {
  const candidates: [string, string[]][] = [
    ['uv', ['run', '--no-project', '--python', '3.12', '--with', 'pyyaml', 'python']],
    ['python3', []],
  ]
  for (const [command, prefix] of candidates) {
    try {
      execFileSync(command, [...prefix, '-c', 'import yaml'], { cwd: REPO, stdio: 'ignore' })
      return [command, prefix]
    } catch {
      // Not installed or no PyYAML: try the next one.
    }
  }
  return null
}

function isServed(rel: string, skip: ReadonlySet<string>): boolean {
  return !skip.has(rel.replace(/\/.*/su, '')) && existsSync(path.join(REPO, rel))
}

function stage(preview: boolean): void {
  process.stdout.write(`\n[build] stage ${path.relative(process.cwd(), OUT)}\n`)
  rmSync(OUT, { recursive: true, force: true })
  mkdirSync(OUT, { recursive: true })
  // Tracked files only, as a fresh checkout (what pages.yml deploys) has them.
  const tracked = execFileSync('git', ['ls-files', '-z'], { cwd: REPO, encoding: 'utf8' }).split('\0')
  // A preview is served from github.io, so it leaves out the custom domain.
  const skip = preview ? new Set([...NOT_SERVED, 'CNAME']) : NOT_SERVED
  for (const rel of tracked.filter((r) => r !== '' && isServed(r, skip))) {
    cpSync(path.join(REPO, rel), path.join(OUT, rel), { recursive: true, verbatimSymlinks: true })
  }
  cpSync(path.join(SITE, '.vitepress', 'dist'), path.join(OUT, 'docs'), { recursive: true })
  if (preview) {
    writeFileSync(path.join(OUT, '.nojekyll'), '')
  }
}

function liveNumbers(): void {
  const python = findPython()
  if (python === null) {
    process.stdout.write(
      '\n[build] live numbers skipped: no Python with PyYAML; index.html keeps its committed numbers\n',
    )
    return
  }
  const [command, prefix] = python
  step('live numbers', command, [...prefix, 'scripts/build_site.py', '--page', path.join(OUT, 'index.html')], REPO)
}

const node = process.execPath
const STEPS: Record<string, () => void> = {
  generate: () => {
    step('generate', node, ['.vitepress/scripts/generate.mts'])
  },
  vitepress: () => {
    step('vitepress', node, [path.join(SITE, 'node_modules', 'vitepress', 'bin', 'vitepress.js'), 'build'])
  },
  'agent-files': () => {
    step('agent files', node, ['.vitepress/scripts/agent-files.mts'])
  },
  redirects: () => {
    step('redirects', node, ['.vitepress/scripts/redirects.mts'])
  },
  stage: () => {
    stage(process.env['SITE_PREVIEW'] === '1')
  },
  'live-numbers': () => {
    if (process.env['SITE_LIVE_NUMBERS'] !== '0' && existsSync(path.join(REPO, 'scripts', 'build_site.py'))) {
      liveNumbers()
    }
  },
}
const onlyAt = process.argv.indexOf('--only')
const selected = onlyAt === -1 ? Object.keys(STEPS) : (process.argv[onlyAt + 1] ?? '').split(',')
for (const name of selected) {
  const run = STEPS[name]
  if (run === undefined) {
    throw new Error(`unknown build step ${name}; steps: ${Object.keys(STEPS).join(', ')}`)
  }
  run()
}
process.stdout.write(`\n[build] done: ${selected.join(', ')}\n`)
