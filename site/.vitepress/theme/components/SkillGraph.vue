<script setup lang="ts">
// Every skill as a dot, coloured by theme, with a line between skills that work together. Choosing
// a dot shows what the skill does and its neighbours; choosing a theme picks out its skills; a dot
// can be dragged. The searchable list beside it holds the same skills for keyboard and screen reader.
import { computed, ref, useTemplateRef } from 'vue'
import { withBase } from 'vitepress'
import { layoutOf } from './skills/graph-data.ts'
import type { GraphSkill, GraphTheme } from './skills/graph-data.ts'
import { useGraph } from './skills/use-graph.ts'

const { skills, themes, labels } = defineProps<{
  skills: GraphSkill[]
  themes: GraphTheme[]
  /** `graph`: its accessible name; `replay`, `close`: buttons; `works`: "Works with"; `open`: the link. */
  labels: Record<'close' | 'graph' | 'open' | 'replay' | 'works', string>
}>()

const SIZE = { width: 1000, height: 600 }
const svg = useTemplateRef<SVGSVGElement>('svg')
const { links, near, bodies, replay, grab } = useGraph(() => layoutOf(skills, themes, SIZE), SIZE, svg)

const chosen = ref(-1)
const theme = ref('')
const card = computed(() => skills[chosen.value])
const neighbours = computed(() => [...(near[chosen.value] ?? [])])
const themeName = computed(() => themes.find((t) => t.id === card.value?.theme)?.name)
const round = (v: number | undefined): number => Math.round((v ?? 0) * 10) / 10
const names = computed(() =>
  themes.map((t) => {
    const own = bodies.value.filter((_, i) => skills[i]?.theme === t.id)
    const mean = (of: (b: { x: number; y: number }) => number): number =>
      own.reduce((sum, b) => sum + of(b), 0) / own.length
    return { id: t.id, name: t.name, x: round(mean((b) => b.x)), y: round(mean((b) => b.y) - 22) }
  }),
)
const lit = (i: number): boolean =>
  card.value ? i === chosen.value || neighbours.value.includes(i) : skills[i]?.theme === theme.value

function pick(i: number): void {
  chosen.value = i === chosen.value ? -1 : i
  theme.value = ''
}
function pickTheme(id: string): void {
  theme.value = id === theme.value ? '' : id
  chosen.value = -1
}
</script>

<template>
  <div class="graph">
    <div class="stage">
      <svg
        ref="svg"
        :viewBox="`0 0 ${SIZE.width} ${SIZE.height}`"
        role="img"
        :aria-label="labels.graph"
        :class="{ dim: card || theme }"
      >
        <line
          v-for="([a, b], n) in links"
          :key="n"
          :x1="round(bodies[a]?.x)"
          :y1="round(bodies[a]?.y)"
          :x2="round(bodies[b]?.x)"
          :y2="round(bodies[b]?.y)"
          :class="{ lit: a === chosen || b === chosen }"
        />
        <circle
          v-for="(s, i) in skills"
          :key="s.name"
          :cx="round(bodies[i]?.x)"
          :cy="round(bodies[i]?.y)"
          :r="round(4 + Math.sqrt(near[i]?.size ?? 0) * 1.8)"
          :class="[s.theme, { lit: lit(i), chosen: i === chosen }]"
          @pointerdown="grab($event, i, () => pick(i))"
        >
          <title>{{ s.title }}</title>
        </circle>
        <text v-for="t in names" :key="t.id" :x="t.x" :y="t.y" :class="{ lit: t.id === theme }">{{ t.name }}</text>
      </svg>
      <button type="button" class="replay" @click="replay">{{ labels.replay }}</button>
      <div v-if="card" class="card" aria-live="polite">
        <button type="button" class="close" :aria-label="labels.close" @click="pick(chosen)"></button>
        <p class="theme" :class="card.theme">{{ themeName }}</p>
        <p class="title">{{ card.title }}</p>
        <p>{{ card.description }}</p>
        <p v-if="neighbours.length" class="near">
          {{ labels.works }}
          <button v-for="i in neighbours" :key="i" type="button" @click="pick(i)">{{ skills[i]?.title }}</button>
        </p>
        <a :href="withBase(`/docs/skills/${card.name}`)">{{ labels.open }}</a>
      </div>
    </div>
    <div class="legend">
      <button
        v-for="t in themes"
        :key="t.id"
        type="button"
        :class="t.id"
        :aria-pressed="t.id === theme"
        @click="pickTheme(t.id)"
      >
        {{ t.name }}
      </button>
    </div>
  </div>
</template>

<style scoped src="./skills/themes.css"></style>

<style scoped src="./skills/graph.css"></style>
