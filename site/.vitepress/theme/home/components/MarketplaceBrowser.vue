<script setup lang="ts">
// The marketplace's interactive part: the counts, the search box and readiness filters, and the two
// sortable tables. The rows come from home/marketplace/index.md's frontmatter (`repos`, `nativeSkills`);
// the page's words, the legend and the section titles are Markdown passed in as slots.
import { computed, provide, ref } from 'vue'
import { REPO_TABLE, repoColumns, repoCount, repoMatches, skillColumns, sortRows } from '../marketplace.ts'
import type { Filter, NativeSkill, Repo, Sort } from '../marketplace.ts'
import NativeSkillRow from './NativeSkillRow.vue'
import RepoRows from './RepoRows.vue'
import SortableHead from './SortableHead.vue'

const { repos, skills, totalSkills } = defineProps<{
  repos: readonly Repo[]
  skills: readonly NativeSkill[]
  /** The "Total Skills" figure, as the page states it. */
  totalSkills: string
}>()
defineSlots<{ legend: () => unknown; repos: () => unknown; skills: () => unknown }>()

const FILTERS: { filter: Filter; label: string }[] = [
  { filter: 'all', label: 'All' },
  { filter: 'ready', label: 'OpenClaw Ready' },
  { filter: 'partial', label: 'Partial' },
  { filter: 'not-ready', label: 'Framework' },
]

const query = ref('')
const filter = ref<Filter>('all')
const repoSort = ref<Sort | null>(null)
const skillSort = ref<Sort | null>(null)
/** Repositories whose readiness checklist is open. */
const open = ref(new Set<string>())

const sortedRepos = computed(() => sortRows(repos, repoColumns, repoSort.value))
const sortedSkills = computed(() => sortRows(skills, skillColumns, skillSort.value))
const shown = computed(() => new Set(repos.filter((r) => repoMatches(r, query.value, filter.value)).map((r) => r.name)))
const ready = computed(() => repos.filter((r) => r.readiness === 'ready').length)
const partial = computed(() => repos.filter((r) => r.readiness === 'partial').length)

function toggle(name: string): void {
  const next = new Set(open.value)
  if (!next.delete(name)) {
    next.add(name)
  }
  open.value = next
}
provide(REPO_TABLE, {
  shown: (name) => shown.value.has(name),
  isOpen: (name) => open.value.has(name),
  toggle,
})
</script>

<template>
  <div class="stats-bar fade-in delay-3">
    <div class="stat">
      <span class="stat-value">{{ repos.length }}</span><span class="stat-label">Repositories</span>
    </div>
    <div class="stat">
      <span class="stat-value">{{ totalSkills }}</span><span class="stat-label">Total Skills</span>
    </div>
    <div class="stat">
      <span class="stat-value">{{ ready }}</span><span class="stat-label">OpenClaw Ready</span>
    </div>
    <div class="stat">
      <span class="stat-value">{{ partial }}</span><span class="stat-label">Partially Ready</span>
    </div>
  </div>

  <div class="controls fade-in delay-3">
    <div class="search-box">
      <span class="search-icon" aria-hidden="true">&#x2315;</span>
      <input
        v-model="query"
        type="text"
        aria-label="Search repos, skills, or domains"
        placeholder="Search repos, skills, or domains..."
      />
    </div>
    <div class="filter-pills">
      <button
        v-for="f in FILTERS"
        :key="f.filter"
        type="button"
        class="pill"
        :class="{ active: filter === f.filter }"
        :aria-pressed="filter === f.filter"
        @click="filter = f.filter"
      >
        {{ f.label }}
      </button>
    </div>
  </div>

  <div class="legend fade-in delay-3">
    <slot name="legend" />
  </div>

  <div class="section-header fade-in delay-4">
    <h2><slot name="repos" /></h2>
    <span class="count" aria-live="polite">{{ repoCount(shown.size) }}</span>
  </div>

  <div class="table-wrap fade-in delay-4">
    <table class="s-table">
      <SortableHead v-model="repoSort" :columns="repoColumns" />
      <tbody>
        <RepoRows v-for="repo in sortedRepos" :key="repo.name" :repo="repo" />
      </tbody>
    </table>
  </div>

  <div class="section-header fade-in">
    <h2><slot name="skills" /></h2>
    <span class="count">{{ skills.length }} skills</span>
  </div>

  <div class="table-wrap fade-in">
    <table class="s-table">
      <SortableHead v-model="skillSort" :columns="skillColumns" />
      <tbody>
        <NativeSkillRow v-for="skill in sortedSkills" :key="skill.name" :skill="skill" />
      </tbody>
    </table>
  </div>
</template>
