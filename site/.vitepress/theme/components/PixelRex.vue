<script setup lang="ts">
// The ClawBio rex in pixels, in the colour of the text around it, with a crown for the people who
// run the project. Its legs step while an ancestor has the class `running`.
const { crown } = defineProps<{ crown?: boolean }>()
</script>

<template>
  <svg class="rex" viewBox="0 0 144 112" shape-rendering="crispEdges" aria-hidden="true">
    <path
      d="M88 0h48v4h-48zM84 4h56v4h-56zM80 8h20v4h-20zM108 8h36v4h-36zM80 12h20v4h-20zM108 12h36v4h-36zM80 16h20v4h-20zM108 16h36v4h-36zM80 20h64v4h-64zM80 24h48v4h-48zM80 28h36v4h-36zM80 32h56v4h-56zM84 36h48v4h-48zM80 40h36v4h-36zM76 44h36v4h-36zM72 48h40v4h-40zM68 52h48v4h-48zM60 56h56v4h-56zM52 60h76v4h-76zM44 64h88v4h-88zM36 68h84v4h-84zM124 68h8v4h-8zM28 72h92v4h-92zM20 76h96v4h-96zM12 80h100v4h-100zM8 84h32v4h-32zM48 84h64v4h-64zM0 88h20v4h-20zM56 88h52v4h-52zM60 92h44v4h-44z"
    />
    <path class="left" d="M60 96h16v4h-16zM60 100h12v4h-12zM60 104h12v4h-12zM52 108h24v4h-24z" />
    <path class="right" d="M88 96h16v4h-16zM88 100h12v4h-12zM88 104h12v4h-12zM88 108h24v4h-24z" />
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
  fill: var(--cb-warn);
}

@media (prefers-reduced-motion: no-preference) {
  .running .left {
    animation: step var(--cb-duration-280) steps(1) infinite;
  }

  .running .right {
    animation: step var(--cb-duration-280) steps(1) infinite reverse;
  }
}

@keyframes step {
  50% {
    transform: translateY(-7%);
  }
}
</style>
