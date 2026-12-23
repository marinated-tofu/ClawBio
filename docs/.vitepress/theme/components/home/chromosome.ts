// The chromosome that fast snack drops build up in the herd's sky (herd.ts), pixel by pixel.

/** In pixels. The two sister chromatids meet at row `WAIST`. */
export const COLUMNS = 17
export const ROWS = 23
const WAIST = 9

interface Pixel {
  readonly d: string
  readonly band: boolean
  /** How far from the waist: the nearest come first. */
  readonly order: number
}

const PIXELS: readonly Pixel[] = Array.from({ length: ROWS }, (_, y) => {
  const away = Math.abs(y - WAIST)
  const middle = 2 + Math.min(4, away * 0.7)
  const half = y === 0 || y === ROWS - 1 ? 1 : 2
  const arm = Array.from({ length: 9 }, (__, x) => x).filter((x) => Math.abs(x - middle) <= half)
  const band = away % 6 === 4 || away % 6 === 5
  return [...new Set(arm.flatMap((x) => [8 - x, 8 + x]))].map((x) => ({
    d: `M${String(x)} ${String(y)}h1v1h-1z`,
    band,
    order: away + ((x * 7 + y * 5) % 11) / 3,
  }))
})
  .flat()
  .toSorted((a, b) => a.order - b.order)

const ink = (pixels: readonly Pixel[], band: boolean): string =>
  pixels
    .filter((p) => p.band === band)
    .map((p) => p.d)
    .join('')

/** Shows the first `part` (0 to 1) of the chromosome; its two paths are the body and the bands. */
export function build(element: SVGElement, part: number): void {
  const count = Math.round(PIXELS.length * Math.max(0, Math.min(1, part)))
  if (element.dataset['count'] !== String(count)) {
    element.dataset['count'] = String(count)
    const [body, bands] = element.children
    body?.setAttribute('d', ink(PIXELS.slice(0, count), false))
    bands?.setAttribute('d', ink(PIXELS.slice(0, count), true))
  }
}
