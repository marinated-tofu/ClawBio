<script setup lang="ts">
// Genomebook phylogeny (Genomebook Phylogeny): the interactive page's markup, run by its own script
// (public/presentations/genomebook/apps/phylogeny.js), loaded once the markup is on the page.
import { onMounted, useTemplateRef } from 'vue'
import { url } from '../../url.ts'
import '../../styles/decks/genomebook-phylogeny.css'

const root = useTemplateRef<HTMLElement>('root')
onMounted(() => {
  const script = document.createElement('script')
  script.src = url('/docs/presentations/genomebook/apps/phylogeny.js')
  root.value?.append(script)
})
</script>

<template>
  <div ref="root" class="gb-app gb-app--phylogeny">
    <div v-pre class="gb-app__body">
      <div class="controls">
        <label for="founder-select"
          >Lineage of:
          <select id="founder-select" onchange="renderTree()">
            <option value="all">All Founders</option>
            <option value="anning-g0">Mary Anning (F)</option>
            <option value="cajal-g0">Santiago Ramón y Cajal (M)</option>
            <option value="cleopatra-g0">Cleopatra VII Philopator (F)</option>
            <option value="copernicus-g0">Mikołaj Kopernik (M)</option>
            <option value="curie-g0">Marie Skłodowska Curie (F)</option>
            <option value="darwin-g0">Charles Robert Darwin (M)</option>
            <option value="davinci-g0">Leonardo di ser Piero da Vinci (M)</option>
            <option value="einstein-g0">Albert Einstein (M)</option>
            <option value="euler-g0">Leonhard Euler (M)</option>
            <option value="franklin-g0">Rosalind Elsie Franklin (F)</option>
            <option value="hodgkin-g0">Dorothy Mary Crowfoot Hodgkin (F)</option>
            <option value="hypatia-g0">Hypatia (F)</option>
            <option value="ibnsina-g0">Abu Ali al-Husayn ibn Sina (Avicenna) (M)</option>
            <option value="lamarr-g0">Hedwig Eva Maria Kiesler (F)</option>
            <option value="leibniz-g0">Gottfried Wilhelm Leibniz (M)</option>
            <option value="lovelace-g0">Augusta Ada King, Countess of Lovelace (F)</option>
            <option value="nightingale-g0">Florence Nightingale (F)</option>
            <option value="noether-g0">Amalie Emmy Noether (F)</option>
            <option value="tesla-g0">Nikola Tesla (M)</option>
            <option value="turing-g0">Alan Mathison Turing (M)</option>
          </select></label
        >
        <label for="color-mode"
          >Color:
          <select id="color-mode" onchange="renderTree()">
            <option value="health">Health</option>
            <option value="sex">Sex</option>
          </select></label
        >
        <div class="chip" onclick="toggleShowAll(this)">Show all agents</div>
      </div>
      <div id="summary" class="summary"></div>
      <div id="tree-area" class="tree-area"></div>
      <div id="tooltip" class="tooltip"></div>
    </div>
  </div>
</template>
