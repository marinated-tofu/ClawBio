import { readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import process from 'node:process'
import { fromAggregate, totals } from '../src/data/leaderboard.ts'
import type { AggregateReport, BenchData } from '../src/data/leaderboard.ts'

const REPO = path.join(import.meta.dirname, '..', '..')
const aggregate = path.resolve(process.argv[2] ?? path.join(REPO, 'bench_runs/latest/aggregate_report.json'))
const out = path.resolve(process.argv[3] ?? path.join(REPO, 'bench_runs/leaderboard.json'))

const previous = JSON.parse(readFileSync(out, 'utf8')) as BenchData & { $comment?: string }
const next = fromAggregate(JSON.parse(readFileSync(aggregate, 'utf8')) as AggregateReport, previous)
const text = `${JSON.stringify({ $comment: previous.$comment, ...next }, null, 2)}\n`
if (text === readFileSync(out, 'utf8')) {
  process.stdout.write(`${path.basename(out)} unchanged\n`)
} else {
  writeFileSync(out, text)
  const sum = totals(next)
  process.stdout.write(`${path.basename(out)} written: ${String(sum.pass)}/${String(sum.total)} (${sum.rate}%)\n`)
}
