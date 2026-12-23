// The herd's meals (herd.ts): a snack is laid on the grass or falls from the sky, and a rex goes to
// it and eats it. One that eats a piece of the chromosome is big for a few seconds (power-up.ts).
import { GROWN, ahead, later, place } from './pen.ts'
import type { Pen, Walker } from './pen.ts'
import { GROWS, grow } from './power-up.ts'
import { fall, serve } from './snacks.ts'
import type { Point, Snack } from './snacks.ts'

/** Seconds a rex stays evolved. */
export const EVOLVED = 7
/** Seconds a snack is there to see before it is eaten, for a visitor who prefers reduced motion. */
export const GLIMPSE = 0.9

const nearest = (from: readonly Walker[], { x, y }: Point): Walker | undefined =>
  from.toSorted((a, b) => Math.hypot(a.x - x, a.y - y) - Math.hypot(b.x - x, b.y - y))[0]

export function clearAway({ snacks }: Pen, eaten: Snack): void {
  snacks.delete(eaten)
  eaten.element.remove()
}

/** Turns a rex to its snack: it stops with its mouth over it. */
export function aim({ height }: Pen, w: Walker, target: Snack): void {
  w.snack = target
  w.toX = target.spot.x + (w.x < target.spot.x ? -1 : 1) * w.width * 0.42
  w.toY = Math.max(w.height * (w.evolved > 0 ? GROWN : 1), Math.min(height - 6, target.spot.y + 2))
  w.element.classList.remove('running')
  place(w)
  w.body.classList.toggle('flip', target.spot.x < w.x)
}

export function eat(pen: Pen, w: Walker, eaten: Snack): void {
  const index = pen.walkers.indexOf(w)
  clearAway(pen, eaten)
  w.snack = undefined
  w.wait = 0.8 + pen.rand() * 2
  w.toX = w.x
  w.toY = w.y
  if (eaten.gene) {
    w.evolved = EVOLVED + pen.rand() * 2
    w.wait += GROWS
    grow(w.body)
    pen.onEvolve(index, true)
  } else {
    pen.onEat(index)
  }
}

/** Sends the nearest rex without a snack to each snack no rex is after. */
export function call(pen: Pen): void {
  const wanted = new Set(pen.walkers.map((w) => w.snack))
  for (const s of pen.snacks) {
    const w = wanted.has(s)
      ? undefined
      : nearest(
          pen.walkers.filter((o) => !o.snack),
          s.spot,
        )
    if (w) {
      w.wait = 0.2
      aim(pen, w, s)
    }
  }
}

/** Without motion a snack is there for a moment, and then `w` has eaten it. */
function glimpse(pen: Pen, s: Snack, w: Walker | undefined): void {
  later(pen, GLIMPSE, () => {
    if (w && pen.snacks.has(s)) {
      eat(pen, w, s)
    }
  })
}

/** Lays a snack just where the visitor pressed the ground. */
export function lay(pen: Pen, point: Point): void {
  const s = serve(pen.pen, pen.snack, point)
  pen.snacks.add(s)
  if (pen.still.matches) {
    glimpse(pen, s, nearest(pen.walkers, point))
  }
}

/** Sends one snack down from the sky, from higher the more `heat` there is, in front of a rex that has none if there is one. */
export function send(pen: Pen, heat: number): void {
  const free = pen.walkers.filter((o, i) => !o.snack && i !== pen.held)
  const from = free.length > 0 ? free : pen.walkers
  const w = from[Math.floor(Math.random() * from.length)]
  if (!w) {
    return
  }
  const to = ahead(pen, w)
  const flight = { at: fall(to, 30 + Math.random() * 40 * Math.min(6, heat)), seconds: 0.8 + Math.random() * 0.4 }
  const s = serve(pen.pen, pen.snack, to, pen.still.matches ? {} : { flight })
  pen.snacks.add(s)
  if (pen.still.matches) {
    glimpse(pen, s, w)
  } else if (!w.snack) {
    w.wait = 0.1
    aim(pen, w, s)
  }
}
