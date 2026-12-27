import { SPOTS } from './london.ts'
import type { SpotName } from './london.ts'
import { CITIES, along, ease } from './map.ts'
import type { CityName, Point } from './map.ts'

export interface Place {
  readonly city: CityName
  readonly spot?: SpotName | undefined
}

export interface Pose extends Point {
  readonly left: boolean
  readonly close: number
}

const MIDDLE: Point = { x: 530, y: 235 }
const ZOOM = 14
const ZOOMING = 0.35
const PACE = 26

function lens(close: number): { scale: number; x: number; y: number } {
  const { x, y } = CITIES.London
  return {
    scale: ZOOM ** (close - 1),
    x: x + (MIDDLE.x - x) * close,
    y: y + (MIDDLE.y - y) * close,
  }
}

const transform = (x: number, y: number, scale: number, from: Point): string =>
  `translate(${x.toFixed(2)} ${y.toFixed(2)}) scale(${scale.toFixed(4)}) translate(${String(-from.x)} ${String(-from.y)})`

const fade = (opacity: number): number => Math.max(0, Math.min(1, opacity))

export function layers(close: number): Record<'world' | 'london', { transform: string; opacity: number }> {
  const { scale, x, y } = lens(close)
  return {
    world: { transform: transform(x, y, scale * ZOOM, CITIES.London), opacity: fade((1 - close) / 0.4) },
    london: { transform: transform(x, y, scale, MIDDLE), opacity: fade((close - 0.25) / 0.3) },
  }
}

function shown({ city, spot }: Place, close: number): Point {
  if (spot === undefined) {
    return CITIES[city]
  }
  const { scale, x, y } = lens(close)
  return { x: x + (SPOTS[spot].x - MIDDLE.x) * scale, y: y + (SPOTS[spot].y - MIDDLE.y) * scale }
}

function pace(place: Place, part: number): Pose {
  const close = place.spot === undefined ? 0 : 1
  const { x, y } = shown(place, close)
  return { x: x + Math.sin(part * 2 * Math.PI) * PACE, y, left: part > 0.25 && part < 0.75, close }
}

export function pose(from: Place, to: Place, part: number): Pose {
  const [near, far] = [from.spot !== undefined, to.spot !== undefined]
  if (from.city === to.city && from.spot === to.spot) {
    return pace(to, part)
  }
  if (near && far) {
    const [a, b] = [shown(from, 1), shown(to, 1)]
    return { ...along(a, b, part, 0), left: b.x < a.x, close: 1 }
  }
  const [a, b] = [shown(from, 0), shown(to, 0)]
  const left = b.x < a.x
  if (near && part < ZOOMING) {
    const close = ease(1 - part / ZOOMING)
    return { ...shown(from, close), left, close }
  }
  if (far && part > 1 - ZOOMING) {
    const close = ease(1 - (1 - part) / ZOOMING)
    return { ...shown(to, close), left, close }
  }
  const walked = near || far ? (part - (near ? ZOOMING : 0)) / (1 - ZOOMING) : part
  return { ...along(a, b, walked), left, close: 0 }
}
