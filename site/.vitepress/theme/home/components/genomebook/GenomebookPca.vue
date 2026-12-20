<script setup lang="ts">
// Genomebook pca (Genomebook PCA -- Genetic Clustering): the interactive page's markup, run by its own script
// (public/presentations/genomebook/apps/pca.js), loaded once the markup is on the page.
import { onMounted, useTemplateRef } from 'vue'
import { url } from '../../url.ts'
import '../../styles/decks/genomebook-pca.css'

const root = useTemplateRef<HTMLElement>('root')
onMounted(() => {
  const script = document.createElement('script')
  script.src = url('/docs/presentations/genomebook/apps/pca.js')
  root.value?.append(script)
})
</script>

<template>
  <div ref="root" class="gb-app gb-app--pca">
    <div v-pre class="gb-app__body">
      <div class="controls">
        <label for="color-mode"
          >Color by:
          <select id="color-mode" onchange="draw()">
            <option value="generation">Generation</option>
            <option value="lineage">Founder Lineage</option>
            <option value="sex">Sex</option>
            <option value="health">Health Score</option>
          </select></label
        >
        <label for="size-mode"
          >Size by:
          <select id="size-mode" onchange="draw()">
            <option value="fixed">Fixed</option>
            <option value="health">Health</option>
            <option value="generation">Generation</option>
          </select></label
        >
        <label for="gen-filter"
          >Highlight gen:
          <select id="gen-filter" onchange="draw()">
            <option value="all">All</option>
            <option value="0">0</option>
            <option value="1">1</option>
            <option value="2">2</option>
            <option value="3">3</option>
            <option value="4">4</option>
            <option value="5">5</option>
            <option value="6">6</option>
            <option value="7">7</option>
          </select></label
        >
      </div>
      <div class="chart-area">
        <canvas id="canvas"></canvas>
        <div id="legend" class="legend"></div>
      </div>
      <div id="tooltip" class="tooltip"></div>
    </div>
  </div>
</template>
