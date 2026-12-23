<script setup lang="ts">
// Two runs of one analysis, file by file: each file's SHA-256 checksum is drawn as a print of 16 by
// 16 pixels, one for each of its 256 bits, so two files are the same only if their prints are.
import { bits } from './story/print.ts'

const { files } = defineProps<{
  files: readonly { name: string; first: string; replay: string }[]
  /** `first`, `replay`: the rows' names; `same`, `differs`: what a pair says to a screen reader. */
  labels: Record<'differs' | 'first' | 'replay' | 'same', string>
}>()
</script>

<template>
  <figure class="prints">
    <div class="runs" aria-hidden="true">
      <span>{{ labels.first }}</span><span>{{ labels.replay }}</span>
    </div>
    <ul>
      <li v-for="f in files" :key="f.name" :class="{ same: f.first === f.replay }">
        <svg viewBox="0 0 16 16" shape-rendering="crispEdges" aria-hidden="true"><path :d="bits(f.first)" /></svg>
        <span class="sign" aria-hidden="true"></span>
        <svg viewBox="0 0 16 16" shape-rendering="crispEdges" aria-hidden="true"><path :d="bits(f.replay)" /></svg>
        <span class="name"
          ><template v-for="part in f.name.split(/(?<=_)|(?=\.)/u)" :key="part">{{ part }}<wbr /></template
        ></span>
        <span class="visually-hidden">{{ f.first === f.replay ? labels.same : labels.differs }}</span>
      </li>
    </ul>
  </figure>
</template>

<style scoped>
.prints {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: var(--cb-space-24);
  margin: var(--cb-space-36) 0;
}

.runs {
  display: grid;
  grid-template-rows: 1fr var(--cb-space-32) 1fr var(--cb-space-36);
  align-items: center;
  font-size: var(--cb-font-size-14);
  font-weight: var(--cb-weight-title);
}

.runs span:last-child {
  grid-row: 3;
}

.vp-doc ul {
  display: grid;
  grid-template-columns: repeat(9, minmax(0, 1fr));
  gap: var(--cb-space-16);
  margin: 0;
  padding: 0;
  list-style: none;
}

.vp-doc li {
  display: grid;
  grid-template-rows: auto var(--cb-space-32) auto var(--cb-space-36);
  margin: 0;
}

svg {
  display: block;
  width: 100%;
  height: auto;
  fill: currentcolor;
}

.sign {
  place-self: center;
  font-family: var(--cb-font-mono);
  font-weight: var(--cb-weight-bold);
}

.sign::before {
  content: '≠';
}

.same .sign::before {
  content: '=';
}

.name {
  align-self: end;
  overflow-wrap: anywhere;
  font-size: var(--cb-font-size-13);
  line-height: var(--cb-leading-title);
}

/* On a phone the two prints of a file stand side by side, a row to a file. */
@media (width <= 768px) {
  .prints {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--cb-space-12);
  }

  .runs {
    grid-template-rows: none;
    grid-template-columns: var(--cb-rex-3) var(--cb-space-32) auto;
  }

  .runs span:last-child {
    grid-row: 1;
    grid-column: 3;
  }

  .vp-doc ul {
    grid-template-columns: minmax(0, 1fr);
  }

  .vp-doc li {
    grid-template-rows: none;
    grid-template-columns: var(--cb-rex-3) var(--cb-space-32) var(--cb-rex-3) minmax(0, 1fr);
    align-items: center;
  }

  .name {
    align-self: center;
    padding-inline-start: var(--cb-space-16);
  }
}
</style>
