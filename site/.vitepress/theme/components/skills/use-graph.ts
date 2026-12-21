// The skill graph's moving parts: where every dot is, dragging one, and playing the layout again.
import { onBeforeUnmount, onMounted, shallowRef, triggerRef } from 'vue'
import type { Ref, ShallowRef } from 'vue'
import { bodyAt, step } from './force.ts'
import type { Body, Size } from './force.ts'
import type { Layout } from './graph-data.ts'

const COOL = 0.985
const SETTLED = 0.012

export interface Graph extends Pick<Layout, 'links' | 'near'> {
  bodies: ShallowRef<Body[]>
  replay: () => void
  /** Starts dragging dot `i`; `onTap` runs if it is let go without moving. */
  grab: (event: PointerEvent, i: number, onTap: () => void) => void
}

/** `layout` is read once: the skills are the page's own data, set at the build. */
export function useGraph(layout: () => Layout, size: Size, svg: Readonly<Ref<SVGSVGElement | null>>): Graph {
  const { links, near, places } = layout()
  /** Every dot near the middle, a little apart (a sunflower's spiral). */
  const start = (): Body[] =>
    places.map(([x, y], i) => {
      const r = 3 * Math.sqrt(i)
      return bodyAt(size.width / 2 + r * Math.cos(i * 2.4), size.height / 2 + r * Math.sin(i * 2.4), x, y)
    })
  const settled = start()
  for (let heat = 1; heat > SETTLED; heat *= COOL) {
    step(settled, links, heat, size)
  }
  const bodies = shallowRef(settled)
  let heat = 0
  let held: Body | undefined
  let frame = 0
  let seen: IntersectionObserver | undefined

  const tick = (): void => {
    if (heat > SETTLED || held) {
      frame = requestAnimationFrame(tick)
      heat = Math.max(held ? 0.25 : 0, heat * COOL)
      step(bodies.value, links, heat, size, held)
      triggerRef(bodies)
    }
  }
  const warm = (to: number): void => {
    cancelAnimationFrame(frame)
    heat = Math.max(heat, to)
    frame = requestAnimationFrame(tick)
  }
  const replay = (): void => {
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      bodies.value = start()
      warm(1)
    }
  }
  const grab = (event: PointerEvent, i: number, onTap: () => void): void => {
    const drag = new AbortController()
    const { signal } = drag
    const from = { x: event.clientX, y: event.clientY }
    const move = (e: PointerEvent): void => {
      const box = svg.value?.getBoundingClientRect()
      const body = bodies.value[i]
      if (box && body && (held || Math.hypot(e.clientX - from.x, e.clientY - from.y) > 5)) {
        held = body
        body.x = ((e.clientX - box.left) / box.width) * size.width
        body.y = ((e.clientY - box.top) / box.height) * size.height
        warm(0.3)
      }
    }
    const drop = (): void => {
      drag.abort()
      if (held === undefined) {
        onTap()
      }
      held = undefined
    }
    event.preventDefault()
    addEventListener('pointermove', move, { signal })
    addEventListener('pointerup', drop, { signal })
    addEventListener('pointercancel', drop, { signal })
  }
  onMounted(() => {
    seen = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        seen?.disconnect()
        replay()
      }
    })
    if (svg.value) {
      seen.observe(svg.value)
    }
  })
  onBeforeUnmount(() => {
    cancelAnimationFrame(frame)
    seen?.disconnect()
  })
  return { links, near, bodies, replay, grab }
}
