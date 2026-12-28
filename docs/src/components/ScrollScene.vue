<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, useTemplateRef } from 'vue'
import DrugRule from './DrugRule.vue'
import NotebookField from './NotebookField.vue'
import type { Rule } from './DrugRule.vue'

interface Step {
  figure: string
  text: string
  note?: string
}

const { steps, picture } = defineProps<{
  /** The story, a step at a time. */
  steps: readonly Step[]
  /** What it is told with: a medicine's rule, or a study's notebooks. */
  picture: Rule | { left: readonly number[]; labels: { going: string; lost: string } }
}>()

const items = useTemplateRef<HTMLElement[]>('items')
const step = ref(0)
let watching: IntersectionObserver | undefined

onMounted(() => {
  watching = new IntersectionObserver(
    (entries) => {
      for (const { isIntersecting, target } of entries) {
        if (isIntersecting) {
          step.value = items.value?.indexOf(target as HTMLElement) ?? 0
        }
      }
    },
    { rootMargin: '-66% 0px -33% 0px' },
  )
  for (const item of items.value ?? []) {
    watching.observe(item)
  }
})
onBeforeUnmount(() => {
  watching?.disconnect()
})
</script>

<template>
  <div class="scene">
    <div class="stage" aria-hidden="true">
      <NotebookField v-if="'left' in picture" v-bind="picture" :step="step" />
      <DrugRule v-else :rule="picture" :step="step" />
    </div>
    <ol>
      <li v-for="(s, i) in steps" :key="s.figure" ref="items" :class="{ on: i === step }">
        <p v-if="/^\d/u.test(s.figure)">
          <span class="figure number">{{ s.figure }}</span> {{ s.text }}
        </p>
        <template v-else>
          <h3 class="figure">{{ s.figure }}</h3>
          <p>{{ s.text }}</p>
        </template>
        <p v-if="s.note" class="note">{{ s.note }}</p>
      </li>
    </ol>
  </div>
</template>

<style scoped>
/* fallow-ignore-file css-dead-surface -- .vp-doc is the page's text around this component */
.scene {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
  gap: 0 var(--cb-space-64);
}

.stage {
  position: sticky;
  top: calc((var(--cb-viewport-min) + var(--cb-nav-height) - var(--cb-story-step)) / 2);
  display: grid;
  grid-row: 1;
  grid-column: 2;
  align-content: center;
  height: var(--cb-story-step);
}

.vp-doc ol {
  grid-row: 1;
  grid-column: 1;
  margin: 0;
  padding: 0;
  list-style: none;
}

.vp-doc li {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-height: var(--cb-story-step);
  margin: 0;
}

.vp-doc li p {
  max-width: var(--cb-measure-event);
  margin: var(--cb-space-12) 0 0;
  font-size: var(--cb-font-size-17-6);
}

.vp-doc li .figure {
  display: block;
  margin: 0;
  font-family: var(--cb-font-heading);
  font-size: var(--cb-font-size-hero);
  font-weight: var(--cb-weight-title);
  line-height: var(--cb-leading-hero);
  letter-spacing: var(--cb-tracking-heading);
  text-wrap: balance;
  color: var(--cb-text-muted);
  transition: color var(--cb-duration-300) var(--cb-ease-standard);
}

.vp-doc li .number {
  margin-bottom: var(--cb-space-12);
  font-size: var(--cb-font-size-poster);
  font-variant-numeric: tabular-nums;
}

.vp-doc li.on .figure {
  color: var(--cb-text);
}

.vp-doc li .note {
  font-size: var(--cb-font-size-14);
  color: var(--cb-text-muted);
}

@media (width <= 768px) {
  .scene,
  .stage,
  .stage::after {
    background: inherit;
  }

  .scene {
    grid-template-columns: minmax(0, 1fr);
  }

  .stage {
    top: 0;
    z-index: var(--cb-z-1);
    grid-column: 1;
    height: auto;
    padding-block: var(--cb-space-16);
  }

  .stage::after {
    content: '';
    position: absolute;
    inset: 100% 0 auto;
    height: var(--cb-space-64);
    mask-image: linear-gradient(var(--cb-bg), transparent);
    pointer-events: none;
  }

  .vp-doc ol {
    grid-row: 2;
  }

  .vp-doc li {
    min-height: var(--cb-story-step-phone);
  }
}

@media (prefers-reduced-motion: reduce) {
  .vp-doc li .figure {
    transition: none;
  }
}
</style>
