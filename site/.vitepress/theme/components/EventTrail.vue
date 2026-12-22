<script setup lang="ts">
// A year of events as a walk: a rex crosses a dotted map from one city to the next, with a card
// for the event it stands at. Choose an event, or play the year from its start. An event without a
// place was online. All words come from the page's Markdown.
import { computed, onBeforeUnmount, ref, useTemplateRef } from 'vue'
import { withBase } from 'vitepress'
import PixelRex from './PixelRex.vue'
import { linkTo } from './community/links.ts'
import type { Link } from './community/links.ts'
import { CITIES, along, landPath, roads } from './community/map.ts'
import type { CityName } from './community/map.ts'

export interface Stop {
  /** "19 Mar" */
  date: string
  /** The event's name on its button. */
  short: string
  title: string
  venue: string
  text: string
  place?: CityName
  /** A number worth its own line. */
  figure?: string
  /** A site path, 800 by 450. */
  image?: string
  links: readonly Link[]
}

const { stops, labels } = defineProps<{
  stops: readonly [Stop, ...Stop[]]
  /** `map`, `list`: accessible names; `online`: shown on the map while the event has no place. */
  labels: { play: string; pause: string; online: string; map: string; list: string }
}>()

/** How long the walk to the next city takes, and how long the year stays at an event (ms). */
const WALK = 1100
const STAY = 2800

const cities = Object.entries(CITIES).map(([name, c]) => ({ name, city: c }))
const route = computed(() => stops.flatMap((s) => (s.place ? [s.place] : [])))
const buttons = useTemplateRef<HTMLElement[]>('buttons')
const at = ref(0)
const playing = ref(false)
const stop = computed(() => stops[at.value] ?? stops[0])
let here: CityName = stops[0].place ?? 'London'
const rex = ref({ x: CITIES[here].x, y: CITIES[here].y, left: false })
let frame = 0
let timer: ReturnType<typeof setTimeout> | undefined

const calm = (): boolean => matchMedia('(prefers-reduced-motion: reduce)').matches

function walk(to: CityName): void {
  cancelAnimationFrame(frame)
  const from = here
  here = to
  if (from === to || calm()) {
    rex.value = { x: CITIES[to].x, y: CITIES[to].y, left: false }
    return
  }
  const left = CITIES[to].x < CITIES[from].x
  const start = performance.now()
  const step = (now: number): void => {
    const part = Math.max(0, Math.min(1, (now - start) / WALK))
    const { x, y } = along(from, to, part)
    const hop = part < 1 ? Math.abs(Math.sin((now - start) / 70)) * 8 : 0
    rex.value = { x, y: y - hop, left }
    if (part < 1) {
      frame = requestAnimationFrame(step)
    }
  }
  frame = requestAnimationFrame(step)
}

function show(index: number): void {
  at.value = index
  const button = buttons.value?.[index]
  const row = button?.parentElement
  row?.scrollTo({
    left: button ? button.offsetLeft - (row.clientWidth - button.offsetWidth) / 2 : 0,
    behavior: calm() ? 'auto' : 'smooth',
  })
  if (stop.value.place) {
    walk(stop.value.place)
  }
}
function pause(): void {
  clearTimeout(timer)
  playing.value = false
}
function advance(): void {
  timer = setTimeout(() => {
    if (at.value < stops.length - 1) {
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
onBeforeUnmount(() => {
  pause()
  cancelAnimationFrame(frame)
})
</script>

<template>
  <div class="trail">
    <button type="button" class="play" @click="play">{{ playing ? labels.pause : labels.play }}</button>
    <div class="trip">
      <div class="map">
        <svg viewBox="0 0 1060 470" role="img" :aria-label="labels.map">
          <defs>
            <pattern id="land-dots" width="10" height="10" patternUnits="userSpaceOnUse">
              <path class="dot" d="M2 2h6v6h-6z" />
            </pattern>
          </defs>
          <path :d="landPath" fill="url(#land-dots)" />
          <path v-for="d in roads(route)" :key="d" class="road" :d="d" />
          <g v-for="c in cities" :key="c.name" :class="['city', { on: c.name === stop.place }]">
            <path :d="`M${c.city.x - 7} ${c.city.y - 7}h14v14h-14z`" />
            <text :x="c.city.x + c.city.dx" :y="c.city.y + c.city.dy" :text-anchor="c.city.anchor">{{ c.name }}</text>
          </g>
          <g class="trek" :transform="`translate(${rex.x} ${rex.y})${rex.left ? ' scale(-1 1)' : ''}`">
            <svg x="-34" y="-58" width="68" height="53" aria-hidden="true"><PixelRex /></svg>
          </g>
        </svg>
        <p v-if="!stop.place" class="online">{{ labels.online }}</p>
      </div>
      <article class="stop" aria-live="polite">
        <div class="picture">
          <img v-if="stop.image" :src="withBase(stop.image)" alt="" width="800" height="450" decoding="async" />
          <PixelRex v-else />
        </div>
        <div class="words">
          <p class="date">{{ stop.date }}</p>
          <h3>{{ stop.title }}</h3>
          <p>{{ stop.venue }}. {{ stop.text }}</p>
          <p v-if="stop.figure" class="figure">{{ stop.figure }}</p>
          <p class="links">
            <a v-for="l in stop.links" :key="l.href" v-bind="linkTo(l.href)">{{ l.text }}</a>
          </p>
        </div>
      </article>
    </div>
    <div class="stops" role="group" :aria-label="labels.list">
      <button
        v-for="(s, i) in stops"
        :key="s.short"
        ref="buttons"
        type="button"
        :aria-pressed="i === at"
        @click="choose(i)"
      >
        <small>{{ s.date.replace(/ \d{4}$/u, '') }}</small> {{ s.short }}
      </button>
    </div>
  </div>
</template>

<style scoped src="./community/trail.css"></style>
