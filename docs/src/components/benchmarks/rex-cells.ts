import { REX } from '../home/rex-path.ts'

interface Cell {
  x: number
  y: number
}

const PIXELS = new Set(
  [...`${REX.body}${REX.left}${REX.right}`.matchAll(/M(\d+) (\d+)h(\d+)/gu)].flatMap(([, x, y, width]) =>
    Array.from({ length: Number(width) / 4 }, (_, i) => `${String(Number(x) / 4 + i)},${String(Number(y) / 4)}`),
  ),
)
const STEPS = 6

function cover(cell: Cell, size: number): number {
  let hits = 0
  for (let i = 0; i < STEPS * STEPS; i += 1) {
    const x = Math.floor((cell.x + ((i % STEPS) + 0.5) / STEPS) * size)
    const y = Math.floor((cell.y + (Math.floor(i / STEPS) + 0.5) / STEPS) * size)
    hits += PIXELS.has(`${String(x)},${String(y)}`) ? 1 : 0
  }
  return hits
}

export function rexCells(total: number): { cells: Cell[]; width: number; height: number } {
  const size = Math.sqrt(PIXELS.size / Math.max(total, 1))
  const width = Math.ceil(36 / size)
  const height = Math.ceil(28 / size)
  const cells = Array.from({ length: width * height }, (_, i) => ({ x: i % width, y: Math.floor(i / width) }))
    .map((cell) => ({ cell, covered: cover(cell, size) }))
    .toSorted((a, b) => b.covered - a.covered)
    .slice(0, total)
    .map(({ cell }) => cell)
    .toSorted((a, b) => a.x - b.x || a.y - b.y)
  return { cells, width, height }
}

export type State = 'failed' | 'passed' | 'untested'

export function guessFirstStates(failedNow: readonly boolean[], first: { pass: number; total: number }): State[] {
  const passing = failedNow.flatMap((failed, i) => (failed ? [] : [i]))
  const fixed = Math.max(0, first.total - first.pass - (failedNow.length - passing.length))
  const added = Math.max(0, failedNow.length - first.total)
  const states = failedNow.map((failed): State => (failed ? 'failed' : 'passed'))
  const spread = passing.toSorted((a, b) => ((a * 0.618) % 1) - ((b * 0.618) % 1))
  for (const [n, i] of spread.slice(0, fixed + added).entries()) {
    states[i] = n < fixed ? 'failed' : 'untested'
  }
  return states
}
