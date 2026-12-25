// The public benchmark's results: bench_runs/leaderboard.json, and how a clawbio_bench aggregate_report.json becomes
// it in scripts/leaderboard.mts. data/benchmarks.ts shows them.

type Status = 'clear' | 'watch' | 'p1' | 'p0' | 'infra' | 'regressed'

export interface BenchRow {
  /** Bench name as shown (clawbio-finemapping is shown as fine-mapping). */
  skill: string
  /** Folder under skills/ that the row links to. */
  folder: string
  pass: number
  evaluated: number
  harnessErrors: number
  /** Up to three worst failing categories, "name (count)" when count > 1. */
  findings: string[]
  status: Status
}

export interface BenchData {
  date: string
  suite: string
  author: string
  commit: string
  baseline: { date: string; commit: string; pass: number; total: number }
  /** What changed since the run before, in plain words, under the results; empty when nothing needs saying. */
  note: string
  rows: BenchRow[]
}

/** One decimal, as clawbio_bench reports pass rates. */
export const percent = (pass: number, total: number): string =>
  total === 0 ? '0.0' : ((100 * pass) / total).toFixed(1)

export function totals(data: Pick<BenchData, 'rows'>): { pass: number; total: number; rate: string } {
  const pass = data.rows.reduce((n, r) => n + r.pass, 0)
  const total = data.rows.reduce((n, r) => n + r.evaluated, 0)
  return { pass, total, rate: percent(pass, total) }
}

// ---------- from a clawbio_bench aggregate_report.json ----------

interface AggregateHarness {
  evaluated?: number
  pass_count?: number
  pass_rate?: number
  harness_errors?: number
  fail_categories?: string[]
  categories?: Record<string, number>
}

export interface AggregateReport {
  benchmark_suite_version?: string
  date?: string
  clawbio_commit?: string
  harnesses: Record<string, AggregateHarness>
}

/** Bench names whose skill folder differs from the name. */
const BENCH_FOLDER: Record<string, string> = {
  'clawbio-finemapping': 'fine-mapping',
  'cvr-variant-identity': 'clinical-variant-reporter',
  'cvr-acmg-correctness': 'clinical-variant-reporter',
}
const DISPLAY_NAME: Record<string, string> = { 'clawbio-finemapping': 'fine-mapping' }

function status(rate: number, h: Required<Pick<AggregateHarness, 'evaluated' | 'harness_errors'>>): Status {
  if (h.evaluated === 0 && h.harness_errors > 0) {
    return 'infra'
  }
  if (rate >= 75) {
    return 'clear'
  }
  if (rate >= 50) {
    return 'watch'
  }
  return rate >= 25 ? 'p1' : 'p0'
}

function findings(h: AggregateHarness): string[] {
  const failing = new Set(h.fail_categories)
  return Object.entries(h.categories ?? {})
    .filter(([c, n]) => failing.has(c) && n > 0)
    .toSorted((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([c, n]) => (n > 1 ? `${c} (${String(n)})` : c))
}

/** The leaderboard of one bench run: rows by pass rate (harness errors last), then name. */
export function fromAggregate(report: AggregateReport, previous: BenchData): BenchData {
  const rows = Object.entries(report.harnesses).map(([name, h]): BenchRow & { rate: number } => {
    const evaluated = h.evaluated ?? 0
    const harnessErrors = h.harness_errors ?? 0
    const rate = h.pass_rate ?? 0
    return {
      skill: DISPLAY_NAME[name] ?? name,
      folder: BENCH_FOLDER[name] ?? name,
      pass: h.pass_count ?? 0,
      evaluated,
      harnessErrors,
      findings: evaluated > 0 ? findings(h) : [`harness_error (${String(harnessErrors)})`],
      status: status(rate, { evaluated, harness_errors: harnessErrors }),
      rate: evaluated > 0 ? rate : -1,
    }
  })
  return {
    date: report.date ?? '?',
    suite: report.benchmark_suite_version ?? '?',
    author: previous.author,
    commit: (report.clawbio_commit ?? '?').slice(0, 7),
    baseline: previous.baseline,
    note: '',
    rows: rows
      .toSorted((a, b) => b.rate - a.rate || a.skill.localeCompare(b.skill))
      .map(({ rate: _rate, ...row }) => row),
  }
}
