<script setup lang="ts">
// The landing page's first screen: its Markdown (the headline, how to install and the buttons) over the helix, with a
// prompt box that types out what someone might ask and names the skill that answers. It is an
// illustration, not a form: its buttons step through the examples and the agents that run skills.
import { computed, onBeforeUnmount, onMounted, useTemplateRef } from 'vue'
import { startHelix } from './home/helix.ts'
import { useTyping } from './home/use-typing.ts'
import type { Example } from './home/use-typing.ts'

const { examples, agents, labels } = defineProps<{
  examples: readonly Example[]
  /** The agents and editors that run skills: the box names a different one each time. */
  agents: readonly string[]
  /** "Show the next example", "in {agent}", "Ran". */
  labels: { next: string; where: string; ran: string }
}>()
defineSlots<{ default: () => unknown; actions: () => unknown }>()

const canvas = useTemplateRef<HTMLCanvasElement>('canvas')
const stage = useTemplateRef<HTMLElement>('stage')
const { example, typed, answered, turn, play } = useTyping(() => examples)
const where = computed(() => labels.where.replace('{agent}', agents[turn.value % agents.length] ?? ''))
let stop: (() => void) | null = null
onMounted(() => {
  if (canvas.value && stage.value) {
    stop = startHelix(canvas.value, stage.value)
  }
})
onBeforeUnmount(() => {
  stop?.()
})
</script>

<template>
  <div ref="stage" class="hero">
    <canvas ref="canvas" aria-hidden="true"></canvas>
    <div class="words">
      <slot />
      <div class="ask">
        <p class="typed">{{ typed }}<span class="caret"></span></p>
        <p class="ran">
          <template v-if="answered">
            <span class="tick"></span>{{ labels.ran }} <b>{{ example.skill }}</b><span class="result">{{
              example.result
            }}</span>
          </template>
        </p>
        <div class="row">
          <span class="where">{{ where }}</span>
          <button type="button" class="next" :aria-label="labels.next" @click="play(turn + 1)"></button>
        </div>
      </div>
      <div class="actions"><slot name="actions" /></div>
    </div>
  </div>
</template>

<style scoped>
.hero {
  position: relative;
  overflow: hidden;
  min-height: calc(var(--cb-viewport-min) - var(--cb-nav-height));
  padding: var(--cb-hero-top) var(--cb-gutter) var(--cb-hero-bottom);
}

canvas {
  --ink-1: var(--cb-helix-1);
  --ink-2: var(--cb-helix-2);
  --ink-3: var(--cb-helix-3);
  --ink-4: var(--cb-helix-4);
  --ink-5: var(--cb-helix-5);

  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  font-family: var(--cb-font-mono);
  pointer-events: none;
}

.words {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  max-width: var(--cb-measure-wide);
  margin: 0 auto;
  text-align: center;
}

/* how to install and the buttons: one row */
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-12);
  justify-content: center;
  width: 100%;
  margin-top: var(--cb-space-24);
}

.ask {
  width: 100%;
  max-width: var(--cb-measure-prompt);
  margin-top: var(--cb-space-32);
  border: var(--cb-border-width) solid var(--cb-border);
  border-radius: var(--cb-radius-2xl);
  text-align: start;
  background: var(--cb-bg-2);
}

.ask .typed {
  min-height: var(--cb-space-48);
  margin: 0;
  padding: var(--cb-space-20) var(--cb-space-20) 0;
  font-size: var(--cb-font-size-16);
  color: var(--cb-text);
}

.caret {
  display: inline-block;
  width: var(--cb-border-width-2);
  height: var(--cb-space-20);
  margin-inline-start: var(--cb-border-width);
  vertical-align: text-bottom;
  background: var(--cb-accent);
  animation: caret var(--cb-duration-1000) steps(1) infinite;
}

.ask .ran {
  min-height: var(--cb-space-36);
  margin: 0;
  padding: var(--cb-space-4) var(--cb-space-20) var(--cb-space-12);
  font-size: var(--cb-font-size-13);
  line-height: var(--cb-leading-normal);
  color: var(--cb-text-muted);
}

.ran b {
  font-weight: inherit;
  color: var(--cb-text);
}

.tick::before {
  margin-inline-end: var(--cb-space-8);
  color: var(--cb-accent);
  content: '✓' / '';
}

.result::before {
  content: ' · ';
}

.row {
  display: flex;
  gap: var(--cb-space-8);
  align-items: center;
  justify-content: flex-end;
  padding: var(--cb-space-9-6) var(--cb-space-12);
  border-top: var(--cb-border-width) solid var(--cb-border);
}

.where {
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}

.next {
  display: grid;
  place-items: center;
  width: var(--cb-space-32);
  height: var(--cb-space-32);
  border-radius: var(--cb-radius-sm);
  color: var(--cb-on-accent);
  background: var(--cb-accent);
}

.next::before {
  content: '↑' / '';
}

.next:hover {
  background: var(--cb-accent-hover);
}

@keyframes caret {
  50% {
    opacity: 0;
  }
}

/* room for two lines each, so nothing below moves */
@media (width <= 768px) {
  .ask .typed {
    min-height: calc(5 * var(--cb-space-16));
  }

  .ask .ran {
    min-height: var(--cb-space-64);
  }
}

@media (prefers-reduced-motion: reduce) {
  .caret {
    animation: none;
  }
}
</style>
