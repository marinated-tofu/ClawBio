<script setup lang="ts">
import 'vitepress/dist/client/theme-default/styles/vars.css'
import 'vitepress/dist/client/theme-default/styles/base.css'
import 'vitepress/dist/client/theme-default/styles/icons.css'
import 'vitepress/dist/client/theme-default/styles/utils.css'
import 'vitepress/dist/client/theme-default/styles/components/custom-block.css'
import 'vitepress/dist/client/theme-default/styles/components/vp-code.css'
import 'vitepress/dist/client/theme-default/styles/components/vp-code-group.css'
import 'vitepress/dist/client/theme-default/styles/components/vp-doc.css'
import 'vitepress/dist/client/theme-default/components/VPBadge.vue'
import 'vitepress/dist/client/theme-default/components/VPFeatures.vue'
import { h } from 'vue'
import type { VNode } from 'vue'
import DefaultLayout from 'vitepress/dist/client/theme-default/Layout.vue'
import NotFound from 'vitepress/dist/client/theme-default/NotFound.vue'
import SkillNeighbours from '../components/SkillNeighbours.vue'
import type { Neighbourhood } from '../components/skills/graph-data.ts'
import { NEW_TAB } from '../components/links.ts'
import { n } from '../data/site-facts.ts'
import { GITHUB } from '../site.ts'

const { graph = null, script } = defineProps<{
  /** What a skill's page shows of the library. */
  graph?: Neighbourhood | undefined
  /** Runs as soon as the sidebar is there. */
  script: string
}>()
const AfterSidebar = (): VNode => h('script', { innerHTML: script })
const starsLabel = `GitHub ${n.stars} stars${NEW_TAB}`
</script>

<template>
  <DefaultLayout>
    <template #nav-bar-content-after>
      <a class="cb-stars" :href="GITHUB" :aria-label="starsLabel" target="_blank" rel="noopener">
        GitHub <span class="count">{{ n.stars }}</span>
      </a>
    </template>
    <template #sidebar-nav-after>
      <AfterSidebar />
    </template>
    <template #aside-outline-before>
      <SkillNeighbours v-if="graph" :skill="graph.skill" :neighbours="graph.neighbours" title="Works with" />
    </template>
    <template #not-found>
      <main class="cb-not-found">
        <NotFound />
      </main>
    </template>
  </DefaultLayout>
</template>
