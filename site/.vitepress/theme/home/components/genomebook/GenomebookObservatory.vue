<script setup lang="ts">
// Genomebook observatory (Genomebook Observatory — Live Evolution): the interactive page's markup, run by its own script
// (public/presentations/genomebook/apps/observatory.js), loaded once the markup is on the page.
import { onMounted, useTemplateRef } from 'vue'
import { url } from '../../url.ts'
import '../../styles/decks/genomebook-observatory.css'

const root = useTemplateRef<HTMLElement>('root')
onMounted(() => {
  const script = document.createElement('script')
  script.src = url('/docs/presentations/genomebook/apps/observatory.js')
  root.value?.append(script)
})
</script>

<template>
  <div ref="root" class="gb-app gb-app--observatory">
    <div v-pre class="gb-app__body">
      <div class="layout">
        <div class="feed-panel">
          <div class="panel-header">
            Moltbook Live Feed
            <span id="feed-status" class="status">connecting...</span>
          </div>
          <div id="feed-container" class="feed-scroll">
            <div class="no-data">Loading feed...</div>
          </div>
        </div>
        <div class="charts-panel">
          <div class="panel-header">
            Population Evolution
            <span id="chart-status" class="status">loading...</span>
          </div>
          <div id="charts-container" class="charts-scroll">
            <div class="stat-row">
              <div class="stat-box">
                <div id="s-gens" class="stat-val">-</div>
                <div class="stat-lbl">Generations</div>
              </div>
              <div class="stat-box">
                <div id="s-pop" class="stat-val">-</div>
                <div class="stat-lbl">Population</div>
              </div>
              <div class="stat-box">
                <div id="s-health" class="stat-val">-</div>
                <div class="stat-lbl">Avg Health</div>
              </div>
              <div class="stat-box">
                <div id="s-het" class="stat-val">-</div>
                <div class="stat-lbl">Diversity</div>
              </div>
            </div>
            <div class="chart-card">
              <div class="chart-title">Population Size + Health</div>
              <canvas id="chart-pop"></canvas>
            </div>
            <div class="chart-card">
              <div class="chart-title">Trait Drift</div>
              <div class="trait-select">
                <select id="trait-selector" onchange="drawTraitChart()">
                  <option value="analytical_reasoning">analytical_reasoning</option>
                </select>
              </div>
              <canvas id="chart-trait"></canvas>
            </div>
            <div class="chart-card">
              <div class="chart-title">Heterozygosity (Genetic Diversity)</div>
              <canvas id="chart-diversity"></canvas>
            </div>
            <div class="chart-card">
              <div class="chart-title">Mutation Burden</div>
              <canvas id="chart-mutations"></canvas>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
