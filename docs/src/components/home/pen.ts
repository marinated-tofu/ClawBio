import type { Stage } from './chromosome.ts'
import type { Point, Snack } from './snacks.ts'

export interface Rex {
  readonly element: HTMLElement
  readonly body: HTMLElement
}

interface Sized extends Rex {
  readonly width: number
  readonly height: number
}

export interface Walker extends Sized {
  readonly speed: number
  x: number
  y: number
  toX: number
  toY: number
  wait: number
  snack: Snack | undefined
  evolved: number
}

export interface Setting {
  readonly pen: HTMLElement
  readonly snack: SVGElement
  readonly gene: SVGElement
  readonly canvas: HTMLCanvasElement
  readonly rexes: readonly Rex[]
  readonly words?: HTMLElement | null
  readonly onChoose: (index: number) => void
  readonly onEat: (index: number) => void
  readonly onBurst: () => void
  readonly onEvolve: (index: number, on: boolean) => void
}

export interface Pen extends Setting {
  readonly still: MediaQueryList
  readonly walkers: Walker[]
  readonly snacks: Set<Snack>
  readonly timers: Set<ReturnType<typeof setTimeout>>
  readonly rand: () => number
  width: number
  height: number
  clear: { readonly right: number; readonly bottom: number } | undefined
  held: number
}

export const GROWN = 2.5
export const IN_FRONT = 9999
const HORIZON = 0.34

function random(seed: number): () => number {
  let s = seed
  return () => {
    s = (s * 16_807) % 2_147_483_647
    return s / 2_147_483_647
  }
}

const measure = (rex: Rex): Sized => ({
  ...rex,
  width: rex.element.offsetWidth,
  height: rex.element.offsetHeight,
})

const measureEdges = ({ words }: Setting): Pen['clear'] =>
  words ? { right: words.offsetLeft + words.offsetWidth, bottom: words.offsetTop + words.offsetHeight } : undefined

export function place(w: Walker): void {
  const { style } = w.element
  style.transform = `translate(${(w.x - w.width / 2).toFixed(1)}px, ${(w.y - w.height).toFixed(1)}px)`
  style.zIndex = String(Math.round(w.y))
  w.body.classList.toggle('flip', w.toX < w.x - 2)
}

function highest({ clear, height }: Pen, w: Walker): number {
  const tall = w.height * (w.evolved > 0 ? GROWN : 1)
  if (!clear) {
    return Math.min(Math.max(tall + 34, height * HORIZON), height - 30)
  }
  const beside = w.toX - w.width / 2 > clear.right
  return Math.min((beside ? height * 0.2 : clear.bottom + 16) + tall + 22, height - 30)
}

export function spot(pen: Pen, w: Walker): void {
  w.toX = w.width / 2 + pen.rand() * (pen.width - w.width)
  const top = highest(pen, w)
  w.toY = top + pen.rand() * (pen.height - 14 - top)
}

function walker(pen: Pen, rex: Sized): Walker {
  const w: Walker = {
    ...rex,
    speed: 22 + pen.rand() * 20,
    x: 0,
    y: 0,
    toX: 0,
    toY: 0,
    wait: pen.rand() * 5,
    snack: undefined,
    evolved: 0,
  }
  spot(pen, w)
  w.x = w.toX
  w.y = w.toY
  place(w)
  return w
}

export function openPen(setting: Setting): Pen {
  const pen: Pen = {
    ...setting,
    still: matchMedia('(prefers-reduced-motion: reduce)'),
    walkers: [],
    snacks: new Set(),
    timers: new Set(),
    rand: random(11),
    width: setting.pen.clientWidth,
    height: setting.pen.clientHeight,
    clear: measureEdges(setting),
    held: -1,
  }
  // All measured, then all placed: one layout, not one for each rex.
  pen.walkers.push(...setting.rexes.map((rex) => measure(rex)).map((rex) => walker(pen, rex)))
  return pen
}

export function admit(pen: Pen, rex: Rex): void {
  pen.walkers[pen.rexes.length] = walker(pen, measure(rex))
}

export function resize(pen: Pen): void {
  const scale = pen.pen.clientWidth / (pen.width || 1)
  pen.width = pen.pen.clientWidth
  pen.height = pen.pen.clientHeight
  pen.clear = measureEdges(pen)
  for (const s of pen.snacks) {
    s.spot = { x: s.spot.x * scale, y: Math.min(pen.height - 8, s.spot.y) }
    s.flight ??= { at: () => s.spot, seconds: 0.05, part: 0 }
  }
  for (const w of pen.walkers) {
    w.x *= scale
    w.toX *= scale
    if (pen.clear) {
      spot(pen, w)
      w.x = w.toX
      w.y = w.toY
    }
    place(w)
  }
}

export function ahead(
  { width, height, clear }: Pen,
  w: Walker,
  side = w.body.classList.contains('flip') ? -1 : 1,
): Point {
  const step = w.width * 0.42 + 40 + Math.random() * 50
  const open = (x: number): boolean =>
    x > 20 && x < width - 20 && !(clear && w.y < clear.bottom + 30 && x < clear.right)
  const x = w.x + side * step
  return { x: open(x) ? x : w.x - side * step, y: Math.min(height - 8, w.y - 2) }
}

export function stage({ width, height, clear }: Pen): Stage {
  const top = clear?.bottom ?? 0
  return { width, height, middle: { x: width / 2, y: (top + height) / 2 }, tall: (height - top) * 0.9 }
}

export function later({ timers }: Pen, seconds: number, run: () => void): void {
  const timer = setTimeout(() => {
    timers.delete(timer)
    run()
  }, seconds * 1000)
  timers.add(timer)
}
