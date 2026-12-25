// The live numbers that the root pages show, each from its one source. img/build_stats_hero.py counts the
// same way in Python (scripts/build_site.py).
import { execFileSync } from 'node:child_process'
import benchmarks from '../../../bench_runs/leaderboard.json' with { type: 'json' }
import { everyone } from './contributors.ts'
import { siteDate } from './dates.ts'
import snapshot from './github-stats.json' with { type: 'json' }
import { fromGitHub, listFromGitHub, liveOr } from './github.ts'
import { totals } from './leaderboard.ts'
import type { BenchData } from './leaderboard.ts'
import { skills } from './skills.ts'
import { REPO } from '../site.ts'

const OWN = 'ClawBio/ClawBio'

/**
 * Stars and forks, and the contributors: GitHub's list misses anyone without an attributed commit, so it is
 * joined with the authors of merged pull requests.
 */
export const github = await liveOr<{ stars: number; forks: number; contributors: number }>(snapshot, async () => {
  const repo = await fromGitHub<{ stargazers_count: number; forks_count: number }>(OWN)
  const pulls = await listFromGitHub<{ merged_at: string | null; user: { login: string } | null }>(
    `${OWN}/pulls?state=closed`,
  )
  const authors = pulls.flatMap(({ merged_at, user }) => (merged_at !== null && user ? [user.login] : []))
  return {
    stars: repo.stargazers_count,
    forks: repo.forks_count,
    contributors: new Set([...everyone.map(({ login }) => login), ...authors]).size,
  }
})

/** The pytest test functions in the repository, one to a line. */
const tests = execFileSync('git', ['grep', '-hE', String.raw`^\s*def test_`, '--', '*.py'], {
  cwd: REPO,
  encoding: 'utf8',
})

/** 1,234 */
export const formatCount = (value: number): string => value.toLocaleString('en-US')

export const n = {
  stars: formatCount(github.stars),
  forks: formatCount(github.forks),
  contributors: formatCount(github.contributors),
  skills: formatCount(skills.length),
  demo: formatCount(skills.filter((skill) => skill.has_demo).length),
  cli: formatCount(skills.filter((skill) => skill.has_script).length),
  tests: formatCount(tests.trim().split('\n').length),
}

/** The public benchmark (bench_runs/leaderboard.json). */
export const bench = benchmarks as BenchData
export const passing = totals(bench)
export const benchRows = bench.rows.length
/** "26 Jul 2026" */
export const benchDate = siteDate(bench.date)
