<script setup lang="ts">
// One pixel rex per contributor, wandering a pen: the more commits, the bigger the rex. Pointing at
// one shows who it is, choosing it (or the first button) shows their commits and profile, and a
// click on the ground (or the second button) drops a DNA snack the nearest ones race to. Words put
// inside it lie over a taller pen, and a visitor's own rex (HatchRex.vue) can join as the
// `guest`. All words come from the page's Markdown.
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from 'vue'
import PixelRex from './PixelRex.vue'
import { startHerd } from './home/herd.ts'
import type { Herd } from './home/herd.ts'
import type { Person } from './home/people.ts'
import type { Guest } from './community/guest.ts'

const {
  people,
  labels,
  guest = null,
} = defineProps<{
  people: Person[]
  /** `rex`: "{name}, {count} commits"; `profile`: "View on GitHub"; `eaten`: "Eaten by"; `meet`, `feed`: the buttons; `guest`: "{name} the {kind}, hatched by you". */
  labels: { hint: string; rex: string; profile: string; eaten: string; feed: string; meet: string; guest?: string }
  /** The rex the visitor hatched, last in the herd. */
  guest?: Guest | null | undefined
}>()

const slots = defineSlots<{ default?: () => unknown }>()

/** The smallest rex starts at one commit; each size after it at this many. */
const SIZES = [2, 6, 21, 51, 501]
const sizeOf = (commits: number): string => `size-${String(SIZES.filter((s) => commits >= s).length)}`
const say = (p: Person): string =>
  labels.rex.replace('{name}', p.login).replace('{count}', p.commits.toLocaleString('en-GB'))

const pen = useTemplateRef<HTMLElement>('pen')
const snack = useTemplateRef<SVGSVGElement>('snack')
const rexes = useTemplateRef<HTMLElement[]>('rexes')
const visitor = useTemplateRef<HTMLElement>('visitor')
const words = useTemplateRef<HTMLElement>('words')
const chosen = ref(-1)
const ate = ref(false)
const met = computed(() => people[chosen.value])
const greeting = computed(() =>
  guest && chosen.value === people.length
    ? (labels.guest ?? '').replace('{name}', guest.name).replace('{kind}', guest.dino.name)
    : undefined,
)
let herd: Herd | undefined

function meet(index: number, eating = false): void {
  chosen.value = index
  ate.value = eating
  const body = (rexes.value?.[index] ?? visitor.value)?.firstElementChild
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    body?.animate([{ translate: '0 0' }, { translate: '0 -34%' }, { translate: '0 0' }], { duration: 420 })
  }
}
/** The rex under the pointer, -1 for none. */
const under = (event: Event): number => {
  const rex = event.target instanceof Element ? event.target.closest<HTMLElement>('.walker') : null
  return Number(rex?.dataset['index'] ?? -1)
}
function press(event: MouseEvent): void {
  const index = under(event)
  if (index === -1) {
    const box = (event.currentTarget as Element).getBoundingClientRect()
    herd?.feed({ x: event.clientX - box.left, y: event.clientY - box.top })
  } else {
    meet(index)
  }
}
const point = (event: Event): void => {
  herd?.hold(under(event))
}
const join = (): void => {
  if (visitor.value) {
    herd?.join({ element: visitor.value, body: visitor.value.firstElementChild as HTMLElement })
  }
}
watch(
  () => guest,
  async () => {
    await nextTick()
    join()
  },
)
onMounted(() => {
  if (pen.value && snack.value && rexes.value) {
    pen.value.addEventListener('click', press)
    pen.value.addEventListener('pointerover', point)
    pen.value.addEventListener('pointerleave', () => herd?.hold(-1))
    herd = startHerd({
      pen: pen.value,
      snack: snack.value,
      rexes: rexes.value.map((element) => ({ element, body: element.firstElementChild as HTMLElement })),
      words: words.value,
      onEat: (i) => {
        meet(i, true)
      },
    })
    join()
  }
})
onBeforeUnmount(() => {
  herd?.stop()
})
</script>

<template>
  <div :class="['herd', { tall: slots.default }]">
    <div v-if="slots.default" ref="words" class="words"><slot></slot></div>
    <!-- For the pointer only: the buttons under it do the same for the keyboard and a screen reader. -->
    <div ref="pen" class="pen" aria-hidden="true">
      <div class="ground"></div>
      <span
        v-for="(p, i) in people"
        :key="p.login"
        ref="rexes"
        :class="['walker', sizeOf(p.commits), `shade-${i % 4}`, { met: i === chosen }]"
        :data-name="p.login"
        :data-index="i"
      >
        <span class="body"><PixelRex :crown="p.role !== undefined" /></span>
      </span>
      <span
        v-if="guest"
        ref="visitor"
        :class="['walker', 'size-5', `ink-${guest.ink}`, { met: chosen === people.length }]"
        :data-name="guest.name"
        :data-index="people.length"
      >
        <span class="body"><PixelRex :dino="guest.dino" /></span>
      </span>
      <svg ref="snack" class="snack" viewBox="0 0 18 24" shape-rendering="crispEdges" aria-hidden="true" hidden>
        <path class="one" d="M0 0h4v4h-4zM4 4h4v4h-4zM10 10h4v4h-4zM14 14h4v4h-4zM14 18h4v6h-4z" />
        <path
          d="M14 0h4v4h-4zM10 4h4v4h-4zM7 7h4v4h-4zM4 10h4v4h-4zM0 14h4v4h-4zM0 18h4v6h-4zM4 1h10v2h-10zM4 15h10v2h-10zM4 20h10v2h-10z"
        />
      </svg>
    </div>
    <div class="bar">
      <p aria-live="polite">
        <template v-if="met">
          <template v-if="ate">{{ labels.eaten }} </template>{{ say(met) }}
          <b v-if="met.role">{{ met.role }}</b>
          <a :href="met.url" class="no-icon" target="_blank" rel="noopener">{{ labels.profile }}</a>
        </template>
        <template v-else-if="greeting">
          <template v-if="ate">{{ labels.eaten }} </template>{{ greeting }}
        </template>
        <template v-else>{{ labels.hint }}</template>
      </p>
      <div class="buttons">
        <button type="button" @click="meet((chosen + 1) % (people.length + (guest ? 1 : 0)))">{{ labels.meet }}</button>
        <button type="button" @click="herd?.feed()">{{ labels.feed }}</button>
      </div>
    </div>
  </div>
</template>

<style scoped src="./home/herd.css"></style>

<style scoped src="./community/inks.css"></style>
