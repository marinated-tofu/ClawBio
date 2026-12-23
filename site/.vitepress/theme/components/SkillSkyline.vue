<script setup lang="ts">
// The library as a skyline: a column for each theme and a square for each of its skills, an outline
// when the skill has no demo data. A rex looks out from the tallest. Its text is one sentence.
import { computed } from 'vue'
import PixelRex from './PixelRex.vue'

export interface Tower {
  /** The theme's class in skills/themes.css. */
  id: string
  name: string
  skills: number
  demo: number
}

const { towers } = defineProps<{
  towers: readonly Tower[]
  /** `summary`: the picture in one sentence; `demo`, `none`: the key. */
  labels: Record<'demo' | 'none' | 'summary', string>
}>()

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
const tallest = computed(() => Math.max(...towers.map((t) => t.skills)))
</script>

<template>
  <figure>
    <div class="skyline" role="img" :aria-label="labels.summary">
      <div v-for="t in skyline" :key="t.id" :class="['tower', t.id]">
        <div class="squares">
          <i v-for="n in t.skills" :key="n" :class="{ none: n > t.demo }"></i>
          <div v-if="t.skills === tallest" class="rex-seat"><PixelRex /></div>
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

<style scoped>
figure {
  margin: var(--cb-space-48) 0;
}

.skyline {
  display: grid;
  grid-template-columns: repeat(12, minmax(0, 1fr));
  gap: var(--cb-space-16);
  align-items: end;
}

.tower {
  display: grid;
  grid-template-rows: auto auto minmax(calc(3 * var(--cb-space-20)), auto);
  align-self: end;
  font-size: var(--cb-font-size-13);
  line-height: var(--cb-leading-title);
  color: var(--cb-text-body);
}

/* three squares to a floor, from the ground up */
.squares {
  position: relative;
  display: flex;
  flex-wrap: wrap-reverse;
  gap: var(--cb-space-4);
}

i {
  border: var(--cb-border-width-2) solid var(--theme, var(--cb-accent));
  background: var(--theme, var(--cb-accent));
}

figcaption i {
  display: inline-block;
  width: var(--cb-space-9-6);
  height: var(--cb-space-9-6);
  margin-inline-end: var(--cb-space-8);
}

.squares i {
  width: calc((100% - 2 * var(--cb-space-4)) / 3);
  aspect-ratio: 1;
}

i.none {
  background: none;
}

.rex-seat {
  position: absolute;
  bottom: 100%;
  width: 100%;
  color: var(--cb-accent);
}

.tower b {
  margin-top: var(--cb-space-12);
  font-family: var(--cb-font-heading);
  font-size: var(--cb-font-size-24);
  font-weight: var(--cb-weight-title);
  color: var(--cb-text);
}

figcaption {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-8) var(--cb-space-20);
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}

/* On a phone the towers lie down: a row to a theme. */
@media (width <= 768px) {
  .skyline {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--cb-space-12);
  }

  .tower {
    grid-template-rows: none;
    grid-template-columns: 1fr auto;
    gap: var(--cb-space-4) var(--cb-space-12);
    align-items: baseline;
  }

  .squares {
    flex-wrap: wrap;
    grid-row: 2;
    grid-column: 1 / -1;
  }

  .squares i {
    width: var(--cb-space-12);
  }

  .rex-seat {
    display: none;
  }

  .tower b {
    grid-column: 2;
    margin: 0;
    font-size: var(--cb-font-size-16);
  }

  .tower span {
    grid-row: 1;
    grid-column: 1;
  }
}
</style>

<style scoped src="./skills/themes.css"></style>
