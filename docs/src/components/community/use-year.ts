import { onBeforeUnmount, onMounted, ref } from 'vue'
import type { Ref } from 'vue'
import { calm } from '../../scripts/dom.ts'
import { withBase } from '../links.ts'
import type { SpotName } from './london.ts'
import type { CityName } from './map.ts'
import { pose } from './walk.ts'
import type { Place, Pose } from './walk.ts'

interface Event {
  readonly place?: CityName
  readonly spot?: SpotName
  readonly image?: string
}

interface Parts {
  readonly trail: Readonly<Ref<HTMLElement | null>>
  readonly stage: Readonly<Ref<HTMLElement | null>>
  readonly buttons: Readonly<Ref<HTMLElement[] | null>>
}

interface Year {
  at: Ref<number>
  playing: Ref<boolean>
  moving: Ref<boolean>
  scrolled: Ref<boolean>
  rex: Ref<Pose>
  passed: Ref<number>
  play: () => void
  choose: (index: number) => void
}

const WALK = 1600
const STAY = 3200
const WAY = 0.7
const SETTLE = 180

export function useYear(events: () => readonly Event[], { trail, stage, buttons }: Parts): Year {
  const at = ref(0)
  const playing = ref(false)
  const moving = ref(false)
  const scrolled = ref(false)

  function placeOf(index: number): Place {
    const last = events()
      .slice(0, index + 1)
      .findLast((s) => s.place)
    return { city: last?.place ?? 'London', spot: last?.spot }
  }
  const start: Place = { city: placeOf(0).city }
  let here = start
  const rex = ref(pose(start, start, 0))
  const passed = ref(0)
  let frame = 0
  let drawing = 0
  let timer: ReturnType<typeof setTimeout> | undefined
  let settling: ReturnType<typeof setTimeout> | undefined
  let scrollTop = 0

  const range = (): number => (trail.value?.offsetHeight ?? 0) - (stage.value?.offsetHeight ?? 0)

  function walk(to: Place): void {
    cancelAnimationFrame(frame)
    const from = here
    here = to
    if (calm()) {
      rex.value = pose(to, to, 0)
      return
    }
    moving.value = true
    const began = performance.now()
    const step = (now: number): void => {
      const part = Math.max(0, Math.min(1, (now - began) / WALK))
      rex.value = pose(from, to, part)
      moving.value = part < 1
      if (part < 1) {
        frame = requestAnimationFrame(step)
      }
    }
    frame = requestAnimationFrame(step)
  }

  function turnTo(index: number): void {
    at.value = index
    const button = buttons.value?.[index]
    const row = button?.parentElement
    row?.scrollTo({
      left: button ? button.offsetLeft - (row.clientWidth - button.offsetWidth) / 2 : 0,
      behavior: calm() ? 'auto' : 'smooth',
    })
    for (const near of [events()[index - 1], events()[index + 1]]) {
      if (near?.image) {
        new Image().src = withBase(near.image)
      }
    }
  }

  function show(index: number): void {
    scrolled.value = false
    turnTo(index)
    passed.value = (index + 1) / events().length
    const length = range()
    if (length > 0 && trail.value && stage.value) {
      const top = trail.value.getBoundingClientRect().top - Number(getComputedStyle(stage.value).top.replace('px', ''))
      const share = (index + (1 + WAY) / 2) / events().length
      scrollTo({ top: scrollY + top + length * share, behavior: 'instant' })
      scrollTop = scrollY
    }
    walk(placeOf(index))
  }
  function pause(): void {
    clearTimeout(timer)
    playing.value = false
  }
  function advance(): void {
    timer = setTimeout(() => {
      if (at.value < events().length - 1) {
        show(at.value + 1)
        advance()
      } else {
        pause()
      }
    }, STAY)
  }
  function play(): void {
    if (playing.value) {
      pause()
      return
    }
    playing.value = true
    show(0)
    advance()
  }
  function choose(index: number): void {
    pause()
    show(index)
  }

  function follow(back: boolean): void {
    if (!trail.value || !stage.value) {
      return
    }
    const gone = stage.value.getBoundingClientRect().top - trail.value.getBoundingClientRect().top
    passed.value = Math.max(0, Math.min(1, gone / range()))
    const year = passed.value * events().length
    const index = Math.min(events().length - 1, Math.floor(year))
    const part = Math.min(1, (year - index) / WAY)
    const next = pose(index > 0 ? placeOf(index - 1) : start, placeOf(index), part)
    rex.value = { ...next, left: next.left !== back }
    const nearest = part < 0.5 ? Math.max(0, index - 1) : index
    here = placeOf(nearest)
    if (nearest !== at.value) {
      turnTo(nearest)
    }
  }

  function scroll(): void {
    const moved = scrollY - scrollTop
    if (Math.abs(moved) < 2 || range() <= 0) {
      return
    }
    scrollTop = scrollY
    pause()
    cancelAnimationFrame(frame)
    scrolled.value = true
    moving.value = true
    clearTimeout(settling)
    settling = setTimeout(() => {
      moving.value = false
    }, SETTLE)
    cancelAnimationFrame(drawing)
    drawing = requestAnimationFrame(() => {
      follow(moved < 0)
    })
  }

  onMounted(() => {
    scrollTop = scrollY
    if (range() > 0) {
      follow(false)
    }
    addEventListener('scroll', scroll, { passive: true })
  })
  onBeforeUnmount(() => {
    pause()
    clearTimeout(settling)
    cancelAnimationFrame(frame)
    cancelAnimationFrame(drawing)
    removeEventListener('scroll', scroll)
  })

  return { at, playing, moving, scrolled, rex, passed, play, choose }
}
