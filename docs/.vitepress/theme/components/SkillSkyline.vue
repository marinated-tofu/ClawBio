<script setup lang="ts">
// The library as a skyline: a column for each theme and a square for each of its skills, an outline
// when the skill has no demo data. Above it someone types a question; when a skill answers, the rex
// hops to that skill's theme and the others dim. An illustration, not a form: its button shows the
// next example. The skyline's text is one sentence.
import { computed, ref, watch } from 'vue'
import PixelRex from './PixelRex.vue'
import { useTyping } from './home/use-typing.ts'
import type { Example } from './home/use-typing.ts'

export interface Tower {
  /** The theme's class in skills/themes.css. */
  id: string
  name: string
  skills: number
  demo: number
  /** The skills' folder names. */
  names: readonly string[]
}

const { towers, examples, agents, labels } = defineProps<{
  towers: readonly Tower[]
  examples: readonly Example[]
  /** The agents and editors that run skills: a different one with each question. */
  agents: readonly string[]
  /** `summary`: the picture in one sentence; `demo`, `none`: the key; `next`: the button; `where`: "in {agent}"; `ran`: before the skill's name. */
  labels: Record<'demo' | 'next' | 'none' | 'ran' | 'summary' | 'where', string>
}>()

const { example, typed, answered, turn, play } = useTyping(() => examples)
const where = computed(() => labels.where.replace('{agent}', agents[turn.value % agents.length] ?? ''))

/** The tallest in the middle, falling away to both sides. */
const skyline = computed(() => {
  const [left, right]: [Tower[], Tower[]] = [[], []]
  for (const [i, t] of towers.toSorted((a, b) => b.skills - a.skills).entries()) {
    if (i % 2 === 0) {
      right.push(t)
    } else {
      left.unshift(t)
    }
  }
  return [...left, ...right]
})
const tallest = computed(() => towers.toSorted((a, b) => b.skills - a.skills)[0]?.id)
/** The theme of the skill that answered, while its answer shows. */
const lit = computed(() => (answered.value ? towers.find((t) => t.names.includes(example.value.skill))?.id : undefined))
/** The rex stays where the last answer was until the next one. */
const seat = ref<string>()
watch(lit, (id) => {
  seat.value = id ?? seat.value
})
</script>

<template>
  <figure>
    <div class="ask">
      <div class="words">
        <p class="typed">{{ typed }}<span class="caret"></span></p>
        <p :class="['ran', lit]">
          <template v-if="answered">
            <span class="tick"></span>{{ labels.ran }} <b>{{ example.skill }}</b><span class="result">{{
              example.result
            }}</span>
          </template>
        </p>
      </div>
      <span class="where">{{ where }}</span>
      <button type="button" class="next" :aria-label="labels.next" @click="play(turn + 1)"></button>
    </div>
    <div class="skyline" role="img" :aria-label="labels.summary">
      <div v-for="t in skyline" :key="t.id" :class="['tower', t.id, { dim: lit && lit !== t.id }]">
        <div class="squares">
          <i v-for="n in t.skills" :key="n" :class="{ none: n > t.demo }"></i>
          <div v-if="t.id === (seat ?? tallest)" class="rex-seat"><PixelRex /></div>
        </div>
        <b>{{ t.skills }}</b>
        <span>{{ t.name }}</span>
      </div>
    </div>
    <figcaption>
      <span><i></i>{{ labels.demo }}</span>
      <span><i class="none"></i>{{ labels.none }}</span>
    </figcaption>
  </figure>
</template>

<style scoped src="./home/skyline.css"></style>

<style scoped src="./skills/themes.css"></style>
