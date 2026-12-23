// What fast snack drops build in the middle of the herd's pen (herd.ts), on a canvas over it. Pixels
// rain from the sky into a turning double helix, longer and faster with every drop. A finished one
// coils up into a chromosome, which beats, shrinks to a point and bursts.
import type { Point } from './snacks.ts'

/** The chromosome's drawing, in pixels, and the row where its two chromatids meet. */
const COLUMNS = 36
const ROWS = 46
const WAIST = 18
/** Half turns of the helix from its middle to an end, its radius as a part of its height, and its rungs. */
const TURNS = 2.6
const RADIUS = 0.17
const RUNGS = 18
/** The seconds from a finished helix to the burst: it coils, beats, and shrinks from `SHRINK` on. */
export const FINALE = 2.1
/** The canvas has one pixel for this many of the page's, each way: a quarter of the painting. */
const COARSE = 2
const COILED = 0.8
const SHRINK = 1.75
/** Seconds the sparks fly. */
const SPARKS = 1.3

export interface Stage {
  readonly width: number
  readonly height: number
  readonly middle: Point
  /** The chromosome's height. */
  readonly tall: number
}

interface Scene extends Stage {
  /** The side of a pixel. */
  readonly cell: number
}

export interface Chromosome {
  /** How much of the helix there is, 0 to 1; it gets there over the next steps, or `now`. */
  readonly grow: (part: number, now?: boolean) => void
  /** Coils the helix up, `now` or over the next steps. */
  readonly coil: (now?: boolean) => void
  readonly burst: () => void
  readonly step: (dt: number) => void
}

interface Pixel {
  /** Its place in the chromosome, in pixels from the middle. */
  readonly x: number
  readonly y: number
  readonly tone: 'text' | 'warn' | 'accent'
  /** Its place in the helix: how far along (-1 to 1), and how far across, -1 and 1 being the strands. */
  readonly along: number
  readonly across: number
  /** Three random numbers from 0 to 1, for where it falls from and how it flies off. */
  readonly dice: readonly [number, number, number]
  /** How much it has joined the helix, 0 to 1. */
  joined: number
}

const nothing = (): void => undefined
const ease = (t: number): number => t * t * (3 - 2 * t)
const mix = (from: number, to: number, part: number): number => from + (to - from) * part
const within = (value: number): number => Math.max(0, Math.min(1, value))

/** The columns of one chromatid's arm in a row, from the drawing's middle outwards. */
function arm(row: number): number[] {
  const away = Math.abs(row - WAIST)
  const end = Math.min(row, ROWS - 1 - row)
  const middle = 4 + Math.min(9.5, away * 0.62)
  const half = Math.min(4, 1.6 + end)
  return Array.from({ length: COLUMNS / 2 }, (_, x) => x).filter((x) => Math.abs(x + 0.5 - middle) <= half)
}

function pixels(): Pixel[] {
  const all = Array.from({ length: ROWS }, (_, row) => {
    const band = Math.abs(row - WAIST) % 12 > 7
    return arm(row).flatMap((x) => [x, -x - 1].map((side) => ({ x: side, y: row - ROWS / 2, band })))
  }).flat()
  return all.map(({ x, y, band }, i) => {
    const dice = [Math.random(), Math.random(), Math.random()] as const
    const rung = i % 3 === 0
    const along = (y / ROWS) * 2 + (dice[2] - 0.5) * 0.06
    return {
      x,
      y,
      tone: band ? 'warn' : 'text',
      along: rung ? Math.round((along * RUNGS) / 2) / (RUNGS / 2) : along,
      across: rung ? dice[0] * 1.8 - 0.9 : Math.sign(x + 0.5),
      dice,
      joined: 0,
    }
  })
}

/** The chromosome's size: it swells over two beats, and shrinks to almost nothing. */
const beat = (clock: number): number => {
  if (clock < COILED) {
    return 1
  }
  if (clock < SHRINK) {
    const part = (clock - COILED) / (SHRINK - COILED)
    return 1 + 0.12 * part + 0.1 * Math.abs(Math.sin(part * Math.PI * 2))
  }
  return mix(1.12, 0.06, within((clock - SHRINK) / (FINALE - SHRINK)) ** 2)
}

export function startChromosome(canvas: HTMLCanvasElement, stage: () => Stage): Chromosome {
  const brush = canvas.getContext('2d')
  if (!brush) {
    return { grow: nothing, coil: nothing, burst: nothing, step: nothing }
  }
  const all = pixels()
  let inks = { text: '', warn: '', accent: '', ground: '' }
  let target = 0
  let part = 0
  let turn = 0
  /** Seconds since the helix began to coil, or since the burst. */
  let coiling: number | undefined
  let sparks: number | undefined
  let blank = true

  const read = (): void => {
    const style = getComputedStyle(canvas)
    const ink = (name: string): string => style.getPropertyValue(name).trim()
    inks = { text: ink('--cb-text'), warn: ink('--cb-warn'), accent: ink('--cb-accent'), ground: ink('--cb-bg-2') }
  }
  const square = (x: number, y: number, side: number, cell: number): void => {
    // On a grid, as pixels are.
    brush.fillRect(Math.round(x / cell) * cell, Math.round(y / cell) * cell, side, side)
  }
  /** The herd steps back into the dark, and light gathers behind the chromosome. */
  const light = ({ width, height, middle, tall }: Stage, strength: number): void => {
    if (strength <= 0) {
      return
    }
    brush.globalAlpha = 0.72 * strength
    brush.fillStyle = inks.ground
    brush.fillRect(0, 0, width, height)
    const reach = tall * 0.75
    const glow = brush.createRadialGradient(middle.x, middle.y, 0, middle.x, middle.y, reach)
    glow.addColorStop(0, inks.accent)
    // The same colour without its strength: plain `transparent` is black, which greys a light page.
    glow.addColorStop(1, /^#[\da-f]{6}$/iu.test(inks.accent) ? `${inks.accent}00` : 'transparent')
    brush.globalAlpha = 0.34 * strength
    brush.fillStyle = glow
    brush.fillRect(middle.x - reach, middle.y - reach, reach * 2, reach * 2)
  }
  const paintHelix = (at: Scene): void => {
    const { middle, tall, width, cell } = at
    const coil = ease(within((coiling ?? 0) / COILED))
    const size = beat(coiling ?? 0)
    light(at, Math.max(part, coiling === undefined ? 0 : 1))
    for (const front of [false, true]) {
      for (const p of all) {
        const angle = p.along * TURNS * Math.PI + turn
        const depth = Math.sin(angle) * p.across
        if (p.joined > 0.01 && depth >= 0 === front) {
          const near = mix((depth + 1) / 2, 1, coil)
          const x = mix(Math.cos(angle) * p.across * tall * RADIUS, p.x * cell, coil) * size
          const y = mix((p.along * tall) / 2, p.y * cell, coil) * size
          const joined = ease(p.joined)
          brush.globalAlpha = within(p.joined * 2) * mix(0.35, 1, near)
          brush.fillStyle =
            coil < 0.5 && Math.abs(p.across) === 1 ? inks[p.across > 0 ? 'accent' : 'warn'] : inks[p.tone]
          square(
            mix(p.dice[0] * width, middle.x + x, joined),
            mix(-40 - p.dice[1] * 160, middle.y + y, joined),
            coil < 1 ? cell * mix(0.7, 1, near) : Math.ceil(cell * size) + 1,
            // A coiled one swells as a whole, off the grid.
            coil < 1 ? cell : 1,
          )
        }
      }
    }
  }
  /** A ring runs over the ground, and the pixels fly off and fall. */
  const paintSparks = (at: Scene, clock: number): void => {
    const { middle, tall, width, height, cell } = at
    const left = 1 - clock / SPARKS
    light(at, left ** 3)
    const ring = Math.max(width, height) * 0.75 * ease(within(clock / 0.9))
    brush.globalAlpha = left * 0.8
    brush.fillStyle = inks.accent
    for (let i = 0; i < 160; i += 1) {
      const angle = (i / 160) * Math.PI * 2
      square(middle.x + Math.cos(angle) * ring, middle.y + Math.sin(angle) * ring * 0.55, cell, cell)
    }
    for (const p of all) {
      const angle = p.dice[0] * Math.PI * 2
      const reach = (0.25 + p.dice[1]) * tall * 1.6 * (1 - (1 - clock / SPARKS) ** 2)
      brush.globalAlpha = within(left * 1.6)
      brush.fillStyle = inks[p.dice[2] > 0.66 ? 'accent' : p.tone]
      square(
        middle.x + Math.cos(angle) * reach,
        middle.y + Math.sin(angle) * reach * 0.8 + 240 * clock * clock,
        cell * (0.5 + p.dice[2] * 0.6),
        cell,
      )
    }
  }
  const paint = (): void => {
    const seen = stage()
    const cell = COARSE * Math.max(2, Math.round(seen.tall / ROWS / COARSE))
    const { x, y } = seen.middle
    // On the grid, as every pixel is.
    const at = { ...seen, cell, middle: { x: Math.round(x / cell) * cell, y: Math.round(y / cell) * cell } }
    if (blank) {
      read()
    }
    const [wide, high] = [Math.ceil(at.width / COARSE), Math.ceil(at.height / COARSE)]
    if (canvas.width !== wide || canvas.height !== high) {
      // A new size gives the canvas new memory, so it is set only when it changes.
      canvas.width = wide
      canvas.height = high
      canvas.style.width = `${String(wide * COARSE)}px`
      canvas.style.height = `${String(high * COARSE)}px`
    }
    brush.setTransform(1 / COARSE, 0, 0, 1 / COARSE, 0, 0)
    brush.clearRect(0, 0, wide * COARSE, high * COARSE)
    if (sparks !== undefined) {
      paintSparks(at, sparks)
    } else if (part > 0) {
      paintHelix(at)
    }
    blank = part <= 0 && sparks === undefined
  }

  return {
    grow: (to, now = false) => {
      target = within(to)
      if (now) {
        part = target
        for (const p of all) {
          p.joined = Math.abs(p.along) <= part ? Math.ceil(part) : 0
        }
        paint()
      }
    },
    coil: (now = false) => {
      target = 1
      coiling = now ? COILED : 0
      if (now) {
        part = 1
        for (const p of all) {
          p.joined = 1
        }
        paint()
        coiling = undefined
      }
    },
    burst: () => {
      coiling = undefined
      target = 0
      part = 0
      for (const p of all) {
        p.joined = 0
      }
      sparks = 0
    },
    step: (dt) => {
      if (blank && target === 0 && sparks === undefined) {
        return
      }
      const swift = coiling === undefined ? 3.5 : 9
      part += (target - part) * Math.min(1, dt * 7)
      part = target === 0 && part < 0.01 ? 0 : part
      turn += dt * (1.6 + 5 * part + (coiling === undefined ? 0 : 8))
      for (const p of all) {
        const joins = part > 0 && Math.abs(p.along) <= part + 0.04
        p.joined = within(p.joined + (joins ? swift : -swift) * dt * (0.5 + p.dice[1]))
      }
      coiling = coiling === undefined ? undefined : coiling + dt
      sparks = sparks === undefined || sparks + dt >= SPARKS ? undefined : sparks + dt
      paint()
    },
  }
}
