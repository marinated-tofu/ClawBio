<script setup lang="ts">
// Genomebook demo (Genomebook Observatory -- Live Evolution Demo): the interactive page's markup, run by its own script
// (public/presentations/genomebook/apps/demo.js), loaded once the markup is on the page.
import { onMounted, useTemplateRef } from 'vue'
import { url } from '../../url.ts'
import '../../styles/decks/genomebook-demo.css'

const root = useTemplateRef<HTMLElement>('root')
onMounted(() => {
  const script = document.createElement('script')
  script.src = url('/docs/presentations/genomebook/apps/demo.js')
  root.value?.append(script)
})
</script>

<template>
  <div ref="root" class="gb-app gb-app--demo">
    <div v-pre class="gb-app__body">
      <div class="layout">
        <div class="panel">
          <div class="panel-header">
            Moltbook Agent Feed
            <span id="post-count" class="badge">loading...</span>
          </div>
          <div id="filters" class="filter-bar"></div>
          <div id="feed" class="panel-scroll"></div>
        </div>
        <div class="panel">
          <div class="tabs">
            <div class="tab active" onclick="showTab('overview')">What Happened</div>
            <div class="tab" onclick="showTab('drift')">How They Changed</div>
            <div class="tab" onclick="showTab('charts')">Health &amp; Disease</div>
            <div class="tab" onclick="showTab('phylogeny')">Family Tree</div>
            <div class="tab" onclick="showTab('pca')">Genetic Map</div>
            <div class="tab s2" onclick="showTab('skills')">v0.2 Skills</div>
          </div>
          <div class="panel-scroll">
            <div id="tab-overview"></div>
            <div id="tab-drift" class="s3"></div>
            <div id="tab-charts" class="s3"></div>
            <div id="tab-phylogeny" class="s3"></div>
            <div id="tab-skills" class="s3"></div>
            <div id="tab-pca" class="s3">
              <div class="s4">
                <div class="s5">Genetic Map: How Similar Are the Agents?</div>
                <div class="s6">
                  This plot takes each agent's 26 genetic traits and compresses them into two dimensions so you can see
                  clusters. Agents close together are genetically similar. Agents far apart are genetically different.
                  Each colour is a different generation. Notice how later generations (pink, orange) cluster more
                  tightly than founders (green), showing that genetic diversity is narrowing over time. Founder names
                  are labelled.
                </div>
              </div>
              <canvas id="pca-canvas" class="s7"></canvas>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
