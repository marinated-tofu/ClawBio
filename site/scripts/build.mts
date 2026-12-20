// The one build of the whole deployable site (`npm run build` in site/, `make site` at the root).
// Writes site/.output/: clawbio.ai's root pages plus the docs at docs/, exactly what pages.yml
// uploads to GitHub Pages and preview.yml pushes to a fork's gh-pages.
//
//   1. generate      .vitepress/scripts/generate.mts: checks skills/catalog.json against the skill
//                    folders, writes every docs page, the skill index, facts, sidebars and the
//                    leaderboard (fails on any coverage or URL problem).
//   2. vitepress     the one VitePress site (.vitepress/config.ts) to .vitepress/dist: the root
//                    pages (home/*.md: landing, skills, benchmarks, marketplace, workshops,
//                    definitions, release notes) at the root and the docs at docs/, as one site with
//                    one top bar, then the redirects (data/root-urls.json, redirects/*.json).
//                    The root pages' data loaders read skills/catalog.json, skills/directory.json,
//                    bench_runs/leaderboard.json and the GitHub API (.vitepress/data/).
//   3. agent files   robots.txt and the agent-skills index in dist.
//   4. redirects     the docs.clawbio.ai -> clawbio.ai/docs/ bundle in redirects-dist/.
//   5. stage         the build, with the repository's img/ (and CNAME on clawbio.ai), into
//                    .output/, symbolic links resolved (it fails if one is left).
//
// Environment: DOCS_BASE (docs base path; the site's base is it without docs/), SITE_PREVIEW=1 (no
// CNAME, adds .nojekyll: a fork's gh-pages preview must not claim clawbio.ai), SITE_LIVE_NUMBERS=0
// (the root pages use the committed GitHub numbers in .vitepress/data/github-stats.json instead of
// the API). `--only <step>[,<step>]` runs just those steps (the ClawBio/docs cutover workflow runs
// `--only redirects`, which needs nothing else).
import { execFileSync } from 'node:child_process'
import { cpSync, existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import process from 'node:process'

const SITE = path.join(import.meta.dirname, '..')
const REPO = path.join(SITE, '..')
const OUT = path.join(SITE, '.output')
/**
 * The repository files the site serves beside its build: the root pages' images (img/) and, on
 * clawbio.ai only, CNAME. Everything else in the repository (the Python package, tests, lockfiles,
 * skills, Markdown sources) is rendered by the site or not served at all.
 */
const SERVED = new Set(['img', 'CNAME'])

function step(name: string, command: string, args: string[], cwd = SITE): void {
  process.stdout.write(`\n[build] ${name}\n`)
  execFileSync(command, args, { cwd, stdio: 'inherit', env: process.env })
}

function isServed(rel: string, served: ReadonlySet<string>): boolean {
  return served.has(rel.replace(/\/.*/su, '')) && existsSync(path.join(REPO, rel))
}

/** Paths under a folder that are symbolic links (GitHub Pages refuses a deploy holding one). */
function symlinks(dir: string): string[] {
  return readdirSync(dir, { recursive: true, encoding: 'utf8' }).filter((f) =>
    lstatSync(path.join(dir, f)).isSymbolicLink(),
  )
}

function stage(preview: boolean): void {
  process.stdout.write(`\n[build] stage ${path.relative(process.cwd(), OUT)}\n`)
  rmSync(OUT, { recursive: true, force: true })
  mkdirSync(OUT, { recursive: true })
  // Tracked files only, as a fresh checkout (what pages.yml deploys) has them.
  const tracked = execFileSync('git', ['ls-files', '-z'], { cwd: REPO, encoding: 'utf8' }).split('\0')
  // A preview is served from github.io, so it leaves out the custom domain.
  const served = preview ? new Set([...SERVED].filter((f) => f !== 'CNAME')) : SERVED
  // Repository files the docs render or replace (generate.mts): exact paths, or folders ending in '/'.
  const unstaged = JSON.parse(
    readFileSync(path.join(SITE, '.vitepress', 'generated', 'unstaged.json'), 'utf8'),
  ) as string[]
  const replaced = (rel: string): boolean => unstaged.some((u) => (u.endsWith('/') ? rel.startsWith(u) : rel === u))
  for (const rel of tracked.filter((r) => r !== '' && isServed(r, served) && !replaced(r))) {
    cpSync(path.join(REPO, rel), path.join(OUT, rel), { recursive: true, dereference: true })
  }
  cpSync(path.join(SITE, '.vitepress', 'dist'), OUT, { recursive: true, dereference: true })
  const links = symlinks(OUT)
  if (links.length > 0) {
    throw new Error(`[build] stage: symbolic links in the output (GitHub Pages refuses them):\n  ${links.join('\n  ')}`)
  }
  if (preview) {
    writeFileSync(path.join(OUT, '.nojekyll'), '')
  }
  // The build's id, which checks/live.mts waits for on the live site after a deploy.
  const commit = execFileSync('git', ['rev-parse', 'HEAD'], { cwd: REPO, encoding: 'utf8' }).trim()
  const id = process.env['SITE_BUILD_ID'] ?? `${commit}-${Date.now()}`
  writeFileSync(path.join(OUT, 'build.json'), `${JSON.stringify({ id, commit }, null, 2)}\n`)
}

const node = process.execPath
const STEPS: Record<string, () => void> = {
  generate: () => {
    step('generate', node, ['.vitepress/scripts/generate.mts'])
  },
  vitepress: () => {
    step('vitepress', node, [path.join(SITE, 'node_modules', 'vitepress', 'bin', 'vitepress.js'), 'build'])
    step('site redirects', node, ['.vitepress/scripts/root-redirects.mts'])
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
