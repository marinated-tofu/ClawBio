const ROW = 10
const WIDTH = 12
const HEIGHT = 14
export const VIEW = `0 0 ${String(ROW * WIDTH)} ${String(ROW * HEIGHT)}`

const PAGE = 'h6v2h2v9h-8z'
const LINES = 'm2 4v1h4v-1zm0 2v1h4v-1zm0 2v1h2v-1z'

export function groupsOf(left: readonly number[]): number[] {
  return left.map((n, i) => n - (left[i + 1] ?? 0))
}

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

export function pathsOf(left: readonly number[]): string[] {
  const order = mixed(left[0] ?? 0)
  let from = 0
  return groupsOf(left).map((n) => {
    const own = order.slice(from, from + n)
    from += n
    return own
      .map((i) => `M${String((i % ROW) * WIDTH + 2)} ${String(Math.floor(i / ROW) * HEIGHT + 1)}${PAGE}${LINES}`)
      .join('')
  })
}
