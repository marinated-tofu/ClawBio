// The live numbers the landing page's Markdown (home/index.md) shows: GitHub stars, forks and
// contributors, the skill and test counts, and the benchmark totals, all read at build time.
import { data as bench } from './leaderboard.data.ts'
import { totals } from './leaderboard.ts'
import { data as facts } from './site-facts.data.ts'
import { formatCount } from './site-facts.ts'
import generated from '../generated/facts.json' with { type: 'json' }

/** How many skills home/index.md shows as cards (keep in step with its .skill-card list); the rest are counted in "+ N more skills". */
export const SHOWCASE_COUNT = 5

export const n = {
  stars: formatCount(facts.stars),
  forks: formatCount(facts.forks),
  contributors: formatCount(facts.contributors),
  // The skill count every page shows: the generator's (skills with a page), not catalog.json's.
  skills: formatCount(generated.skillCount),
  demo: formatCount(facts.demo),
  cli: formatCount(facts.cli),
  tests: formatCount(facts.tests),
  moreSkills: formatCount(generated.skillCount - SHOWCASE_COUNT),
}

export const passing = totals(bench)
export const benchRows = bench.rows.length

/** "26 Jul 2026" */
export const benchDate = new Date(`${bench.date}T00:00:00Z`).toLocaleDateString('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})
