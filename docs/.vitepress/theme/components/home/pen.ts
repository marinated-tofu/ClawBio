// The herd's pen (herd.ts): its size, the rexes and snacks in it, and where on its grass a rex may
// stand. The words that some pages lay over its top left corner stay clear.
import type { Stage } from './chromosome.ts'
import type { Point, Snack } from './snacks.ts'

export interface Rex {
  readonly element: HTMLElement
  /** Turns to face the way the rex walks. */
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
  /** Seconds left standing still. */
  wait: number
  /** The snack it is after. */
  snack: Snack | undefined
  /** Seconds left evolved. */
  evolved: number
}

/** What the component gives the herd. */
export interface Setting {
  readonly pen: HTMLElement
  /** The drawings to copy: the DNA snack, and a piece of the chromosome. */
  readonly snack: SVGElement
  readonly gene: SVGElement
  /** Laid over the pen. */
  readonly canvas: HTMLCanvasElement
  readonly rexes: readonly Rex[]
  /** Words laid over the pen's top left corner, which the herd keeps clear of. */
  readonly words?: HTMLElement | null
  /** A visitor pressed a rex. */
  readonly onChoose: (index: number) => void
  /** A rex ate a snack. */
  readonly onEat: (index: number) => void
  /** The chromosome burst. */
  readonly onBurst: () => void
  /** A rex ate a piece of the chromosome (`on`), or is itself again. */
  readonly onEvolve: (index: number, on: boolean) => void
}

export interface Pen extends Setting {
  /** Whether the visitor prefers reduced motion. */
  readonly still: MediaQueryList
  readonly walkers: Walker[]
  readonly snacks: Set<Snack>
  readonly timers: Set<ReturnType<typeof setTimeout>>
  /** The herd's own random numbers, 0 to 1. */
  readonly rand: () => number
  width: number
  height: number
  /** The words' right and bottom edges. */
  clear: { readonly right: number; readonly bottom: number } | undefined
  /** The rex under the pointer, which stands still; -1 for none. */
  held: number
}

/** How tall an evolved rex and its crown are, to its usual height. */
export const GROWN = 2.5
/** The rex pointed at stands in front of the others (their z-index is how far down they are). */
export const IN_FRONT = 9999
/** The pen's grass starts this far down; above it is sky (and room for names). */
const HORIZON = 0.34

/** Small, repeatable random numbers: the herd starts the same way on every visit. */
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

/** Read at the start and on a resize only: a read after a rex has moved lays the page out again. */
const edges = ({ words }: Setting): Pen['clear'] =>
  words ? { right: words.offsetLeft + words.offsetWidth, bottom: words.offsetTop + words.offsetHeight } : undefined

export function place(w: Walker): void {
  const { style } = w.element
  style.transform = `translate(${(w.x - w.width / 2).toFixed(1)}px, ${(w.y - w.height).toFixed(1)}px)`
  style.zIndex = String(Math.round(w.y))
  w.body.classList.toggle('flip', w.toX < w.x - 2)
}

/** The highest a rex may stand at `toX`: on the grass, below the words or beside them. */
function highest({ clear, height }: Pen, w: Walker): number {
  const tall = w.height * (w.evolved > 0 ? GROWN : 1)
  if (!clear) {
    return Math.min(Math.max(tall + 34, height * HORIZON), height - 30)
  }
  const beside = w.toX - w.width / 2 > clear.right
  return Math.min((beside ? height * 0.2 : clear.bottom + 16) + tall + 22, height - 30)
}

/** Gives a rex a new place to walk to. */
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
    clear: edges(setting),
    held: -1,
  }
  // All measured, then all placed: one layout, not one for each rex.
  pen.walkers.push(...setting.rexes.map((rex) => measure(rex)).map((rex) => walker(pen, rex)))
  return pen
}

/** One more rex, after the others; a second one replaces it. */
export function admit(pen: Pen, rex: Rex): void {
  pen.walkers[pen.rexes.length] = walker(pen, measure(rex))
}

/** Reads the pen's new size, and moves the snacks and rexes with it. */
export function resize(pen: Pen): void {
  const scale = pen.pen.clientWidth / (pen.width || 1)
  pen.width = pen.pen.clientWidth
  pen.height = pen.pen.clientHeight
  pen.clear = edges(pen)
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

/** A place on the grass a few steps ahead of a rex, or behind it at the pen's edge or the words'. */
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

/** Where the chromosome is: the middle of the grass, below the words. */
export function stage({ width, height, clear }: Pen): Stage {
  const top = clear?.bottom ?? 0
  return { width, height, middle: { x: width / 2, y: (top + height) / 2 }, tall: (height - top) * 0.9 }
}

/** Runs something in a few seconds, unless the herd stops first. */
export function later({ timers }: Pen, seconds: number, run: () => void): void {
  const timer = setTimeout(() => {
    timers.delete(timer)
    run()
  }, seconds * 1000)
  timers.add(timer)
}
