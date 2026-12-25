// What the benchmarks page (home/benchmarks/index.mdx) shows of the public benchmark's last run.
import { siteDate } from './dates.ts'
import { percent } from './leaderboard.ts'
import type { BenchRow } from './leaderboard.ts'
import { bench, passing } from './site-facts.ts'
import type { ListItem } from '../components/data-list.ts'
import { SITE } from '../site.ts'

export const { baseline } = bench
/** The first audit, which the rex starts from. */
export const first = { date: siteDate(baseline.date), pass: baseline.pass, total: baseline.total }

export const headline = `${String(passing.pass)} / ${String(passing.total)} tests passing (${passing.rate}%)`
/** What changed since the run before, without its full stop. A new run has no such note until someone writes it. */
export const note = bench.note === '' ? 'Every skill of this run is in the list' : bench.note.replace(/\.$/u, '')
/** The run's facts, as cards. */
export const meta = [
  { title: bench.date, details: 'Last Run' },
  {
    title: `clawbio_bench v${bench.suite}`,
    details: 'Bench',
    link: 'https://github.com/biostochastics/clawbio_bench',
  },
  { title: bench.author, details: 'Bench Author' },
  {
    title: bench.commit,
    details: 'ClawBio Commit',
    link: `https://github.com/ClawBio/ClawBio/commit/${bench.commit}`,
  },
]

/** A status as a badge. */
const BADGE: Record<BenchRow['status'], NonNullable<ListItem['badge']>> = {
  clear: { text: 'Clear', type: 'tip' },
  watch: { text: 'Watch', type: 'warning' },
  p1: { text: 'P1', type: 'info' },
  p0: { text: 'P0', type: 'danger' },
  infra: { text: 'Infra', type: 'danger' },
  regressed: { text: 'Regressed', type: 'warning' },
}

/** The run's rows as the list has them. A skill has a row for each of its harnesses, and its page's name is the id of the first. */
export const itemsOf = (rows: readonly BenchRow[]): ListItem[] =>
  rows.map(({ folder, skill, pass, evaluated, harnessErrors, findings, status }, n) => {
    // Its folder's name was changed after the run.
    const page = folder === 'nutrigx-advisor' ? 'nutrigx' : folder
    const badge = BADGE[status]
    return {
      id: rows.findIndex((row) => row.folder === folder) === n ? page : `${page}-${String(n)}`,
      title: skill,
      link: `/docs/skills/${page}`,
      badge,
      tags: findings.length > 0 ? findings : ['none'],
      cells: {
        pass: evaluated > 0 ? `${String(pass)} / ${String(evaluated)}` : `0 / 0 (${String(harnessErrors)} infra)`,
        rate: evaluated > 0 ? `${percent(pass, evaluated)}%` : 'infra',
      },
      facets: { status: badge.text },
    }
  })
export const benchItems = itemsOf(bench.rows)

/** The same run as a picture, a square for each test. */
export const tests = bench.rows.map(({ skill, pass, evaluated }) => ({ name: skill, pass, total: evaluated }))

const columns = [
  { key: 'title', label: 'Skill' },
  { key: 'pass', label: 'Pass / Total', numeric: true },
  { key: 'rate', label: 'Rate', numeric: true },
  { key: 'tags', label: 'Worst Findings' },
  { key: 'badge', label: 'Status' },
]
export const benchLabels = {
  filter: 'Filter benchmark results',
  search: 'Search skills',
  placeholder: 'Skill or finding…',
  reset: 'Reset',
  count: '{shown} of {total} skills benchmarked',
  list: 'Benchmark results per skill',
  tags: 'Findings:',
}
export const testLabels = {
  summary: headline,
  passed: 'Test passed',
  failed: 'Test failed',
  list: benchLabels.list,
  replay: 'Replay',
}
const statuses = [...new Set(bench.rows.map(({ status }) => BADGE[status].text))]
export const benchView = {
  id: 'bench',
  columns,
  filters: [
    { key: 'status', label: 'Status', all: 'All statuses', options: statuses.map((v) => ({ value: v, label: v })) },
  ],
}

/** The benchmark for search engines (schema.org), dated by the run it shows. */
export const dataset = {
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'ClawBio Benchmark Leaderboard',
  description:
    'Public scientific-correctness leaderboard for ClawBio bioinformatics skills, audited by an independent third-party benchmark suite.',
  url: `${SITE}/benchmarks/`,
  creator: { '@type': 'Organization', name: 'ClawBio', url: SITE },
  license: 'https://opensource.org/licenses/MIT',
  isAccessibleForFree: true,
  dateModified: bench.date,
  keywords:
    'bioinformatics, benchmark, scientific-correctness, AI-agents, genomics, equity-scorer, fine-mapping, pharmgx, nutrigx, clawbio_bench',
}
