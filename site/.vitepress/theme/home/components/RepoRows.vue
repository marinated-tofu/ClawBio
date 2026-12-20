<script setup lang="ts">
// One repository of the marketplace table: its row and, under it, its readiness checklist.
import { computed, inject } from 'vue'
import { MARK_ICON, READINESS_LABEL, REPO_TABLE } from '../marketplace.ts'
import type { Repo } from '../marketplace.ts'

const { repo } = defineProps<{ repo: Repo }>()
const table = inject(REPO_TABLE)
const open = computed(() => table?.isOpen(repo.name) ?? false)
const shown = computed(() => table?.shown(repo.name) ?? true)

function toggle(event: Event): void {
  // A click on the repository's own link follows the link and leaves the checklist as it is.
  if (event.target instanceof Element && event.target.closest('a')) {
    return
  }
  table?.toggle(repo.name)
}
</script>

<template>
  <tr v-show="shown" class="clickable" @click="toggle">
    <td>
      <div class="col-repo">
        <button
          type="button"
          class="org"
          :aria-expanded="open"
          :aria-controls="`checklist-${repo.name}`"
          :aria-label="`${repo.org}: readiness checklist`"
          @click.stop="toggle"
        >
          {{ repo.org }}</button><a :href="repo.url" target="_blank">{{ repo.name }}</a>
      </div>
    </td>
    <td class="col-desc">{{ repo.description }}</td>
    <td class="col-num u-ta-right">{{ repo.skills }}</td>
    <td class="col-stars u-ta-right">&#9733; {{ repo.starsText }}</td>
    <td class="col-forks u-ta-right">&#9741; {{ repo.forksText }}</td>
    <td>
      <span class="readiness" :class="repo.readiness">{{ READINESS_LABEL[repo.readiness] }}</span>
    </td>
    <td>
      <div class="col-tags">
        <span v-for="tag in repo.tags" :key="tag" class="tag">{{ tag }}</span>
      </div>
    </td>
  </tr>
  <tr v-show="shown" :id="`checklist-${repo.name}`" class="detail-row" :class="{ open }">
    <td colspan="7">
      <div class="detail-inner">
        <div class="detail-grid">
          <div v-for="[mark, text] in repo.checklist" :key="text" class="chk">
            <span class="ico" :class="mark">{{ MARK_ICON[mark] }}</span><span>{{ text }}</span>
          </div>
        </div>
      </div>
    </td>
  </tr>
</template>
