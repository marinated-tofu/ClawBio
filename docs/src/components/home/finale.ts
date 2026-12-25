// What fast snack drops lead to in the herd's pen (herd.ts): each one adds heat, which cools again.
// The hotter, the more there is of the chromosome (chromosome.ts). A whole one draws in the snacks,
// coils up and bursts into a piece for every rex.
import { FINALE, startChromosome } from './chromosome.ts'
import { EVOLVED, GLIMPSE, aim, clearAway } from './meals.ts'
import { GROWN, IN_FRONT, ahead, later, place, stage } from './pen.ts'
import type { Pen } from './pen.ts'
import { arc, fly, serve } from './snacks.ts'
import type { Point } from './snacks.ts'

export interface Finale {
  /** Whether a burst is coming; nothing drops until then. */
  readonly coming: () => boolean
  /** The heat after one more drop, which may make the chromosome whole and a burst come. */
  readonly warm: () => number
  /** Without motion: cools down, a second at a time. */
  readonly cool: () => void
  /** The snacks' and the chromosome's step of `dt` seconds; false while a burst is coming. */
  readonly step: (dt: number) => boolean
}

/** Each drop from the sky adds 1 to the heat, which cools by this much a second. */
const COOLING = 1.5
/** The heat at which the helix begins to show, and at which it is whole. */
const WARM = 21
const HOT = 38

/** Moves the pen a little sideways, back and forth. */
const shake = (part: number): string => `${(Math.sin(performance.now() / 22) * 3 * part).toFixed(1)}px 0`

function clearAll(pen: Pen): void {
  for (const s of pen.snacks) {
    clearAway(pen, s)
  }
}

/** Without motion every rex has evolved at once, and is itself again after a while. */
function evolveAll(pen: Pen): void {
  const all = (on: boolean): void => {
    for (const [i] of pen.walkers.entries()) {
      pen.onEvolve(i, on)
    }
  }
  clearAll(pen)
  all(true)
  later(pen, EVOLVED, () => {
    all(false)
  })
}

/** Every snack there is flies to the chromosome, and every rex looks at it. */
function gather({ snacks, walkers }: Pen, to: Point): void {
  for (const s of snacks) {
    const from = s.flight ? s.flight.at(s.flight.part) : s.spot
    s.spot = to
    s.flight = { at: arc(from, to, 0), seconds: 0.6, part: 0 }
  }
  for (const w of walkers) {
    w.snack = undefined
    w.wait = FINALE * 2
    w.toX = to.x
    w.element.classList.remove('running')
    place(w)
  }
}

/** A piece of the chromosome flies to every rex, and the blast makes each one jump as it passes. */
function scatter(pen: Pen, from: Point): void {
  const { height } = pen
  for (const w of pen.walkers) {
    // On its far side, so that the herd spreads out.
    const beside = ahead(pen, w, w.x < from.x ? -1 : 1)
    // Low enough for the rex to grow there and stay in the pen.
    const to = { x: beside.x, y: Math.max(beside.y, Math.min(height - 8, w.height * GROWN)) }
    const flight = { at: arc(from, to, height * (0.2 + Math.random() * 0.4)), seconds: 0.8 + Math.random() * 0.9 }
    const piece = serve(pen.pen, pen.gene, to, { gene: true, flight })
    piece.element.style.zIndex = String(IN_FRONT + 2)
    pen.snacks.add(piece)
    w.wait = 0
    aim(pen, w, piece)
    w.body.animate([{ translate: 0 }, { translate: '0 -60%' }, { translate: 0 }], {
      duration: 420,
      delay: Math.hypot(w.x - from.x, w.y - from.y) * 0.8,
      easing: 'ease-out',
    })
  }
}

export function startFinale(pen: Pen): Finale {
  const { still } = pen
  const { style } = pen.pen
  pen.canvas.style.zIndex = String(IN_FRONT + 1)
  const chromosome = startChromosome(pen.canvas, () => stage(pen))
  let heat = 0
  /** When the heat was last read. */
  let read = 0
  /** Seconds until the burst; 0 when none is coming. */
  let fuse = 0
  /** Without motion, whether a timer is cooling the heat. */
  let cooling = false

  /** The heat now, after cooling. */
  const warmth = (): number => {
    const now = performance.now()
    heat = Math.max(0, heat - ((now - read) / 1000) * COOLING)
    read = now
    return heat
  }
  /** Shows how near the burst is, 0 to 1: the helix grows, and the ground shakes. */
  const show = (part: number): void => {
    chromosome.grow(part, still.matches)
    style.translate = part > 0 && !still.matches ? shake(part) : ''
  }
  const showHeat = (): void => {
    show((warmth() - WARM) / (HOT - WARM))
  }
  /** The helix is whole: it draws in every snack there is and coils up. */
  const light = (): void => {
    heat = 0
    fuse = FINALE
    chromosome.coil(still.matches)
    if (still.matches) {
      later(pen, GLIMPSE, () => {
        fuse = 0
        show(0)
        pen.onBurst()
        evolveAll(pen)
      })
    } else {
      gather(pen, stage(pen).middle)
    }
  }
  const burst = (): void => {
    fuse = 0
    show(0)
    chromosome.burst()
    clearAll(pen)
    scatter(pen, stage(pen).middle)
    pen.onBurst()
  }
  const cool = (): void => {
    if (fuse === 0) {
      showHeat()
    }
    if (heat > 0 && !cooling) {
      cooling = true
      later(pen, 1, () => {
        cooling = false
        cool()
      })
    }
  }

  return {
    coming: () => fuse > 0,
    cool,
    warm: () => {
      // A new build-up starts once the last chromosome is eaten.
      if (![...pen.snacks].some((s) => s.gene)) {
        heat = warmth() + 1
        if (heat >= HOT) {
          light()
        }
      }
      return heat
    },
    step: (dt) => {
      chromosome.step(dt)
      for (const s of pen.snacks) {
        if (fly(s, dt) && fuse > 0) {
          clearAway(pen, s)
        }
      }
      if (fuse > 0) {
        fuse -= dt
        style.translate = shake(1)
        if (fuse <= 0) {
          burst()
        }
        return false
      }
      if (heat > 0) {
        showHeat()
      }
      return true
    },
  }
}
