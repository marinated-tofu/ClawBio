// The herd's motion: every rex wanders its pen, and the nearest ones run to a snack that lands. The
// component (ContributorHerd.vue) draws the rexes; this moves them.

export interface Rex {
  readonly element: HTMLElement
  /** Turns to face the way the rex walks. */
  readonly body: HTMLElement
}

interface Sized extends Rex {
  readonly width: number
  readonly height: number
}

interface Walker extends Sized {
  readonly speed: number
  x: number
  y: number
  toX: number
  toY: number
  /** Seconds left standing still. */
  wait: number
  hungry: boolean
}

export interface Herd {
  /** Drops a snack at a point of the pen (a random one without a point). */
  feed: (point?: { x: number; y: number }) => void
  /** The rex under the pointer or focus stands still, in front of the others; -1 for none. */
  hold: (index: number) => void
  /** One more rex, after the others in the list; a second call replaces it. */
  join: (rex: Rex) => void
  stop: () => void
}

interface Pen {
  readonly pen: HTMLElement
  /** An SVG has no `hidden` property, only the attribute. */
  readonly snack: SVGElement
  readonly rexes: readonly Rex[]
  /** Words laid over the pen's top left corner, which the herd keeps clear of. */
  readonly words?: HTMLElement | null
  /** A rex reached the snack. */
  readonly onEat: (index: number) => void
}

/** How many rexes run for one snack. */
const RUNNERS = 14
/** The pen's grass starts this far down; above it is sky (and room for names). */
const HORIZON = 0.34

/** The rex pointed at or focused stands in front of the others (their z-index is how far down they are). */
const IN_FRONT = 9999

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

function place(w: Walker): void {
  const { style } = w.element
  style.transform = `translate(${(w.x - w.width / 2).toFixed(1)}px, ${(w.y - w.height).toFixed(1)}px)`
  style.zIndex = String(Math.round(w.y))
  w.body.classList.toggle('flip', w.toX < w.x - 2)
}

export function startHerd({ pen, snack, rexes, words, onEat }: Pen): Herd {
  const rand = random(11)
  const still = matchMedia('(prefers-reduced-motion: reduce)')
  let width = pen.clientWidth
  let height = pen.clientHeight
  let held = -1
  let food: { x: number; y: number } | null = null
  let frame = 0
  let last = 0

  /** The words' right and bottom edges. Read here and on a resize only: a read after a rex has moved lays the page out again. */
  const edges = (): { right: number; bottom: number } | undefined =>
    words ? { right: words.offsetLeft + words.offsetWidth, bottom: words.offsetTop + words.offsetHeight } : undefined
  let clear = edges()
  /** The highest a rex may stand at `toX`: on the grass, below the words or beside them. */
  const highest = (w: Walker): number => {
    if (!clear) {
      return Math.max(w.height + 34, height * HORIZON)
    }
    const beside = w.toX - w.width / 2 > clear.right
    return Math.min((beside ? height * 0.2 : clear.bottom + 16) + w.height + 22, height - 30)
  }
  const spot = (w: Walker): void => {
    w.toX = w.width / 2 + rand() * (width - w.width)
    const top = highest(w)
    w.toY = top + rand() * (height - 14 - top)
  }
  const walker = (rex: Sized): Walker => {
    const w: Walker = {
      ...rex,
      speed: 22 + rand() * 20,
      x: 0,
      y: 0,
      toX: 0,
      toY: 0,
      wait: rand() * 5,
      hungry: false,
    }
    spot(w)
    w.x = w.toX
    w.y = w.toY
    place(w)
    return w
  }
  // All measured, then all placed: one layout, not one for each rex.
  const walkers = rexes.map((rex) => measure(rex)).map((rex) => walker(rex))

  const eat = (index: number): void => {
    food = null
    snack.toggleAttribute('hidden', true)
    for (const w of walkers.filter((o) => o.hungry)) {
      w.hungry = false
      w.wait = 0.8 + rand() * 2
      w.toX = w.x
      w.toY = w.y
    }
    onEat(index)
  }
  /** One walker's step of `dt` seconds. */
  const move = (w: Walker, index: number, dt: number): void => {
    const dx = w.toX - w.x
    const dy = w.toY - w.y
    const left = Math.hypot(dx, dy)
    const step = (w.hungry ? 190 + w.speed : w.speed) * dt
    const arrived = left <= step + 1
    w.element.classList.toggle('running', !arrived)
    if (!arrived) {
      place(w)
      w.x += (dx / left) * step
      w.y += (dy / left) * step
    } else if (w.hungry && food !== null) {
      eat(index)
    } else {
      w.wait = 1 + rand() * 6
    }
  }
  const tick = (now: number): void => {
    frame = requestAnimationFrame(tick)
    const dt = Math.min(0.05, (now - last) / 1000)
    last = now
    for (const [i, w] of walkers.entries()) {
      if (w.wait > 0) {
        w.wait -= dt
        if (w.wait <= 0 && !w.hungry) {
          spot(w)
        }
      } else if (i !== held || w.hungry) {
        move(w, i, dt)
      }
    }
  }

  const resized = new ResizeObserver(() => {
    const scale = pen.clientWidth / (width || 1)
    width = pen.clientWidth
    height = pen.clientHeight
    clear = edges()
    for (const w of walkers) {
      w.x *= scale
      w.toX *= scale
      if (clear) {
        spot(w)
        w.x = w.toX
        w.y = w.toY
      }
      place(w)
    }
  })
  // The herd rests while it is off the screen.
  const shown = new IntersectionObserver((entries) => {
    cancelAnimationFrame(frame)
    if (entries.some((e) => e.isIntersecting) && !still.matches) {
      last = performance.now()
      frame = requestAnimationFrame(tick)
    }
  })
  resized.observe(pen)
  shown.observe(pen)

  return {
    feed: (point) => {
      const x = Math.max(20, Math.min(width - 20, point?.x ?? width * (0.15 + Math.random() * 0.7)))
      const y = Math.max(
        height * 0.4,
        clear ? clear.bottom + 50 : 0,
        Math.min(height - 12, point?.y ?? height * (0.5 + Math.random() * 0.45)),
      )
      food = { x, y }
      snack.style.transform = `translate(${String(x - 9)}px, ${String(y - 22)}px)`
      snack.toggleAttribute('hidden', false)
      const near = [...walkers]
        .toSorted((a, b) => Math.hypot(a.x - x, a.y - y) - Math.hypot(b.x - x, b.y - y))
        .slice(0, RUNNERS)
      if (still.matches) {
        eat(near[0] === undefined ? 0 : walkers.indexOf(near[0]))
        return
      }
      for (const [i, w] of near.entries()) {
        w.hungry = true
        w.wait = 0.3 + i * 0.03
        w.toX = x + (w.x < x ? -1 : 1) * w.width * 0.42
        w.toY = Math.min(height - 6, y + 2)
      }
    },
    hold: (index) => {
      const before = walkers[held]
      if (before) {
        place(before)
      }
      held = index
      const w = walkers[index]
      if (w) {
        w.element.classList.remove('running')
        w.element.style.zIndex = String(IN_FRONT)
      }
    },
    join: (rex) => {
      walkers[rexes.length] = walker(measure(rex))
    },
    stop: () => {
      cancelAnimationFrame(frame)
      resized.disconnect()
      shown.disconnect()
    },
  }
}
