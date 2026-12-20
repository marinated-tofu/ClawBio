<script setup lang="ts">
// One repository of the marketplace table: its row and, under it, its readiness checklist, as a
// Reka UI disclosure (Collapsible) in a <tbody> of its own (a table may have several). The
// organisation button is the trigger (aria-expanded, data-state); a click anywhere else on the row
// toggles it too. The checklist row stays rendered (force-mount) so it can slide open in CSS.
import { computed, inject } from 'vue'
import { CollapsibleContent, CollapsibleRoot, CollapsibleTrigger } from 'reka-ui'
import { MARK_ICON, READINESS_LABEL, REPO_TABLE } from '../marketplace.ts'
import type { Repo } from '../marketplace.ts'

const { repo } = defineProps<{ repo: Repo }>()
const table = inject(REPO_TABLE)
const open = computed(() => table?.isOpen(repo.name) ?? false)
const shown = computed(() => table?.shown(repo.name) ?? true)

function setOpen(value: boolean): void {
  if (value !== open.value) {
    table?.toggle(repo.name)
  }
}

function onRowClick(event: Event): void {
  // A click on the repository's own link follows the link, and one on the organisation button is
  // the trigger's own: both leave the row's toggle alone.
  if (event.target instanceof Element && event.target.closest('a, button')) {
    return
  }
  table?.toggle(repo.name)
}
</script>

<template>
  <CollapsibleRoot v-show="shown" as="tbody" :open="open" @update:open="setOpen">
    <tr class="clickable" @click="onRowClick">
      <td>
        <div class="col-repo">
          <CollapsibleTrigger as-child>
            <button
              type="button"
              class="org"
              :aria-controls="`checklist-${repo.name}`"
              :aria-label="`${repo.org}: readiness checklist`"
            >
              {{ repo.org }}
            </button></CollapsibleTrigger
          ><a :href="repo.url" target="_blank">{{ repo.name }}</a>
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
    <CollapsibleContent as-child force-mount>
      <tr :id="`checklist-${repo.name}`" class="detail-row" :class="{ open }">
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
    </CollapsibleContent>
  </CollapsibleRoot>
</template>
