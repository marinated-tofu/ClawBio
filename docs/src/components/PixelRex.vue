<script setup lang="ts">
import type { Dino } from './community/dinos.ts'
import { REX } from './home/rex-path.ts'

const { crown, dino = null } = defineProps<{
  /** Whether it wears a crown. */
  crown?: boolean
  /** Another species; without one, the rex. */
  dino?: Dino | null | undefined
}>()
</script>

<template>
  <svg
    v-if="dino?.path"
    class="rex"
    :viewBox="`0 0 ${dino.width} ${dino.height}`"
    shape-rendering="crispEdges"
    aria-hidden="true"
  >
    <path class="whole" :transform="dino.turned ? `translate(${dino.width}) scale(-1 1)` : undefined" :d="dino.path" />
  </svg>
  <svg v-else class="rex" viewBox="0 0 144 112" shape-rendering="crispEdges" aria-hidden="true">
    <path :d="REX.body" />
    <path class="left" :d="REX.left" />
    <path class="right" :d="REX.right" />
    <path class="pupil" d="M100 8h8v12h-8z" />
    <path class="eye" d="M100 8h4v4h-4z" />
    <path v-if="crown" class="crown" d="M92-24h8v8h8v-8h8v8h8v-8h8v20h-40z" />
  </svg>
</template>

<style scoped>
.rex {
  overflow: visible;
  display: block;
  width: 100%;
  height: auto;
  fill: currentcolor;
}

.pupil {
  fill: var(--cb-pupil);
}

.eye {
  fill: var(--cb-eye);
}

.crown {
  fill: var(--cb-crown);
}

@media (prefers-reduced-motion: no-preference) {
  :global(.running .rex .left) {
    animation: step var(--cb-duration-280) steps(1) infinite;
  }

  :global(.running .rex .right) {
    animation: step var(--cb-duration-280) steps(1) infinite reverse;
  }

  :global(.running .rex .whole) {
    animation: bob var(--cb-duration-280) steps(1) infinite;
  }
}

@keyframes step {
  50% {
    transform: translateY(-7%);
  }
}

@keyframes bob {
  50% {
    translate: 0 -5%;
  }
}
</style>
