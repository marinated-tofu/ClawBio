<script setup lang="ts">
// A workshop guide's practical: its materials, then the walkthrough, whose steps after the
// shared setup step go in the default slot.
import type { GuideMaterialsData, GuideSetup } from '../../guide.ts'
import GuideMaterials from './GuideMaterials.vue'
import GuideWalkthrough from './GuideWalkthrough.vue'

const { practical } = defineProps<{ practical: { materials: GuideMaterialsData; setup: GuideSetup } }>()
defineSlots<{ default: () => unknown }>()
</script>

<template>
  <GuideMaterials :materials="practical.materials" />

  <GuideWalkthrough :setup="practical.setup">
    <slot />
  </GuideWalkthrough>
</template>
