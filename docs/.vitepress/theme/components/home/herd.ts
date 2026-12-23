// The herd's motion: every rex wanders its pen (pen.ts) and goes to eat the snacks in it (meals.ts). A
// snack dropped from the sky lands in front of one of them. Dropping them fast builds a chromosome,
// which bursts into a piece for every rex (finale.ts), and a rex that eats one is big for a few
// seconds (power-up.ts). The component (ContributorHerd.vue) draws the rexes; this moves them.
import { startFinale } from './finale.ts'
import type { Finale } from './finale.ts'
import { aim, call, eat, lay, send } from './meals.ts'
import { paused } from './motion.ts'
import { IN_FRONT, admit, openPen, place, resize, spot } from './pen.ts'
import type { Pen, Rex, Setting, Walker } from './pen.ts'
import { shrink } from './power-up.ts'

export interface Herd {
  /** Drops a snack from the sky, in front of a rex. */
  drop: () => void
  /** One more rex, after the others in the list; a second call replaces it. */
  join: (rex: Rex) => void
  stop: () => void
}

/** The rain gets heavier: one more snack a drop for each of this much heat, up to `POUR` at once. */
const HEAVIER = 6
const POUR = 6
/** The longest step in seconds. On a slow screen the herd skips ahead rather than slow down. */
const LONGEST = 0.25

/** The rex under the pointer, -1 for none. */
const under = (event: Event): number => {
  const rex = event.target instanceof Element ? event.target.closest<HTMLElement>('.walker') : null
  return Number(rex?.dataset['index'] ?? -1)
}

/** One walker's step of `dt` seconds. */
function move(pen: Pen, w: Walker, dt: number): void {
  const dx = w.toX - w.x
  const dy = w.toY - w.y
  const left = Math.hypot(dx, dy)
  const step = (w.snack ? 130 + w.speed : w.speed) * dt
  const arrived = left <= step + 1
  w.element.classList.toggle('running', !arrived)
  if (!arrived) {
    place(w)
    w.x += (dx / left) * step
    w.y += (dy / left) * step
  } else if (w.snack) {
    eat(pen, w, w.snack)
  } else {
    w.wait = 1 + pen.rand() * 6
  }
}

/** Brings an evolved rex `dt` seconds nearer to its usual size. */
function age(pen: Pen, w: Walker, index: number, dt: number): void {
  if (w.evolved > 0) {
    w.evolved -= dt
    if (w.evolved <= 0) {
      shrink(w.body)
      pen.onEvolve(index, false)
    }
  }
}

/** What a rex does for `dt` seconds: it watches its snack come down, rests or walks. */
function live(pen: Pen, w: Walker, index: number, dt: number): void {
  if (w.snack?.flight) {
    return
  }
  if (paused.value && !w.snack) {
    w.element.classList.remove('running')
  } else if (w.wait > 0) {
    w.wait -= dt
    if (w.wait <= 0 && !w.snack) {
      spot(pen, w)
    }
  } else if (index !== pen.held || w.snack) {
    move(pen, w, dt)
  }
}

/** The rex under the pointer stands still, in front of the others; -1 for none. */
function hold(pen: Pen, index: number): void {
  const before = pen.walkers[pen.held]
  if (before) {
    place(before)
  }
  pen.held = index
  const w = pen.walkers[index]
  if (w) {
    w.element.classList.remove('running')
    w.element.style.zIndex = String(IN_FRONT)
  }
}

/** Answers the visitor's pointer. */
function listen(pen: Pen): void {
  const { pen: ground } = pen
  ground.addEventListener('click', (event) => {
    const index = under(event)
    if (index === -1) {
      const box = ground.getBoundingClientRect()
      lay(pen, { x: event.clientX - box.left, y: event.clientY - box.top })
    } else {
      pen.onChoose(index)
    }
  })
  ground.addEventListener('pointerover', (event) => {
    hold(pen, under(event))
  })
  ground.addEventListener('pointerleave', () => {
    hold(pen, -1)
  })
}

/** Moves the herd while the pen is on the screen; returns what ends it. */
function run(pen: Pen, finale: Finale): () => void {
  let frame = 0
  let last = 0
  const tick = (now: number): void => {
    frame = requestAnimationFrame(tick)
    const dt = Math.min(LONGEST, (now - last) / 1000)
    last = now
    if (finale.step(dt)) {
      call(pen)
    }
    for (const [i, w] of pen.walkers.entries()) {
      age(pen, w, i, dt)
      live(pen, w, i, dt)
    }
  }
  const resized = new ResizeObserver(() => {
    resize(pen)
    for (const w of pen.walkers) {
      if (w.snack) {
        aim(pen, w, w.snack)
      }
    }
  })
  // The herd rests while it is off the screen.
  const shown = new IntersectionObserver((entries) => {
    cancelAnimationFrame(frame)
    if (entries.some((e) => e.isIntersecting) && !pen.still.matches) {
      last = performance.now()
      frame = requestAnimationFrame(tick)
    }
  })
  resized.observe(pen.pen)
  shown.observe(pen.pen)
  return () => {
    cancelAnimationFrame(frame)
    resized.disconnect()
    shown.disconnect()
  }
}

export function startHerd(setting: Setting): Herd {
  const pen = openPen(setting)
  const finale = startFinale(pen)
  const rest = run(pen, finale)
  listen(pen)

  return {
    drop: () => {
      if (finale.coming()) {
        return
      }
      const heat = finale.warm()
      if (finale.coming()) {
        return
      }
      for (let i = Math.min(POUR, 1 + Math.floor(heat / HEAVIER)); i > 0; i -= 1) {
        send(pen, heat)
      }
      if (pen.still.matches) {
        finale.cool()
      }
    },
    join: (rex) => {
      admit(pen, rex)
    },
    stop: () => {
      rest()
      for (const timer of pen.timers) {
        clearTimeout(timer)
      }
    },
  }
}
