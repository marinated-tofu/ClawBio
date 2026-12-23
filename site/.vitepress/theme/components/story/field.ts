// The squares of PixelField.vue: how many of each kind there are, and where each one stands.

/** Squares in the field, and in a row of it. */
export const SQUARES = 1000
export const ROW = 40

/**
 * Shares the squares out over `counts`, which fall from step to step (all, then those that got
 * further, then fewer still): one group for the squares each step loses, and the last for those that are left.
 */
export function groupsOf(counts: readonly number[]): number[] {
  const all = counts[0] ?? 1
  const left = counts.map((c) => Math.round((c / all) * SQUARES))
  return left.map((n, i) => n - (left[i + 1] ?? 0))
}

/** 0 to `n` - 1 in a mixed order that is the same on every visit. */
function mixed(n: number): number[] {
  const order = Array.from({ length: n }, (_, i) => i)
  let seed = 11
  for (let i = n - 1; i > 0; i -= 1) {
    seed = (seed * 48_271) % 2_147_483_647
    const j = seed % (i + 1)
    const other = order[j] ?? 0
    order[j] = order[i] ?? 0
    order[i] = other
  }
  return order
}

/** One SVG path to a group, a square of 8 on a grid of 10 for each of its squares. */
export function pathsOf(counts: readonly number[]): string[] {
  const order = mixed(SQUARES)
  let from = 0
  return groupsOf(counts).map((n) => {
    const own = order.slice(from, from + n).toSorted((a, b) => a - b)
    from += n
    return own.map((i) => `M${String((i % ROW) * 10 + 1)} ${String(Math.floor(i / ROW) * 10 + 1)}h8v8h-8z`).join('')
  })
}
