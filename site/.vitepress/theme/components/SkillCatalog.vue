<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { withBase } from 'vitepress'
import skills from '../../generated/skills.json'

interface Skill {
  name: string
  title: string
  description: string
  status: string
  tier: string
  tags: string[]
  category: string
  alias: string
  version: string
  license: string
}

const all = skills as Skill[]
// Lower-cased search text per skill, built once.
const haystack = new Map(
  all.map((s) => [s.name, `${s.name} ${s.alias} ${s.description} ${s.tags.join(' ')}`.toLowerCase()]),
)
const query = ref('')
// Filter on a debounced copy so typing stays responsive across 100+ cards.
const search = ref('')
let timer: ReturnType<typeof setTimeout> | undefined
watch(query, (q) => {
  clearTimeout(timer)
  timer = setTimeout(() => (search.value = q), 120)
})
const status = ref('all')
const tag = ref('all')

const tagOptions = computed(() => {
  const counts = new Map<string, number>()
  for (const s of all) {
    for (const t of s.tags) {
      counts.set(t, (counts.get(t) ?? 0) + 1)
    }
  }
  return [...counts.entries()]
    .filter(([, n]) => n > 1)
    .toSorted((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .map(([t, n]) => ({ value: t, label: `${t} (${n})` }))
})

const results = computed(() => {
  const q = search.value.trim().toLowerCase()
  return all.filter(
    (s) =>
      (status.value === 'all' || s.status === status.value) &&
      (tag.value === 'all' || s.tags.includes(tag.value)) &&
      (!q || haystack.get(s.name)?.includes(q) === true),
  )
})

function reset(): void {
  query.value = ''
  search.value = ''
  status.value = 'all'
  tag.value = 'all'
}
</script>

<template>
  <!-- Same cards, search and wording as clawbio.ai/skills.html, plus status and tag filters. -->
  <div class="skill-catalog">
    <form class="controls" role="search" aria-label="Filter skills" @submit.prevent>
      <label class="search" for="skill-q">
        Search skills
        <input
          id="skill-q"
          v-model="query"
          type="search"
          placeholder="Try RNA-seq, variants, proteomics…"
          autocomplete="off"
        />
      </label>
      <label for="skill-status">
        Status
        <select id="skill-status" v-model="status">
          <option value="all">All statuses</option>
          <option value="mvp">MVP</option>
          <option value="planned">Planned</option>
        </select>
      </label>
      <label for="skill-tag">
        Tag
        <select id="skill-tag" v-model="tag">
          <option value="all">All tags</option>
          <option v-for="t in tagOptions" :key="t.value" :value="t.value">{{ t.label }}</option>
        </select>
      </label>
      <button type="button" class="reset" @click="reset">Reset</button>
    </form>

    <p id="count" role="status" aria-live="polite">{{ results.length }} of {{ all.length }} skills</p>

    <ul id="results" aria-label="Skills">
      <li v-for="s in results" :id="s.name" :key="s.name" class="card">
        <div class="skill-info">
          <h2 class="name">{{ s.name }}</h2>
          <span class="badge">
            <template v-if="s.version">v{{ s.version.replace(/^v/, '') }}</template>
            <SkillStatus :status="s.status" />
          </span>
          <span v-if="s.license" class="license">Licence: {{ s.license }}</span>
          <span class="description">{{ s.description }}</span>
          <span v-if="s.tags.length" class="keywords">
            <span class="sr-only">Tags: </span>
            <span v-for="t in s.tags.slice(0, 6)" :key="t" class="keyword">{{ t }}</span>
          </span>
        </div>
        <p class="detail">
          <a :href="withBase(`/docs/skills/${s.name}`)">Read the {{ s.name }} documentation</a>
        </p>
      </li>
    </ul>
  </div>
</template>

<style scoped>
/* fallow-ignore-file css-dead-surface -- .vp-doc is VitePress' content wrapper, an ancestor outside this component */
.controls {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto auto;
  gap: var(--cb-space-16);
  align-items: end;
  margin: var(--cb-space-36) 0 var(--cb-space-20);
}

label {
  display: block;
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}

input,
select,
.reset {
  width: 100%;
  min-height: var(--cb-control-height);
  margin-top: var(--cb-space-4);
  padding: var(--cb-space-12);
  border: 1px solid var(--cb-input-border);
  border-radius: var(--cb-radius-md);
  font: inherit;
  font-size: var(--cb-font-size-16);
  color: var(--cb-text);
  background: var(--cb-bg-2);
}

.reset {
  width: auto;
  padding: var(--cb-space-12) var(--cb-space-16);
  cursor: pointer;
}

.reset:hover {
  border-color: var(--cb-accent);
}

input:focus-visible,
select:focus-visible,
.reset:focus-visible,
a:focus-visible {
  outline: var(--cb-focus-width) solid var(--cb-accent);
  outline-offset: var(--cb-focus-offset);
}

#count {
  min-height: 1.6em;
  font-size: var(--cb-font-size-14);
  color: var(--cb-text-muted);
}

#results {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--cb-space-20);
  align-items: stretch;
  margin: 0;
  padding: 0;
  list-style: none;
}

.card {
  /* Off-screen cards skip layout and paint; the intrinsic size keeps the scrollbar steady. */
  content-visibility: auto;
  contain-intrinsic-size: auto 420px;
  display: flex;
  flex-direction: column;
  min-width: 0;
  margin: 0;
  padding: var(--cb-space-24);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-3xl);
  background: var(--cb-bg-2);
  scroll-margin-top: calc(var(--cb-nav-height) + var(--cb-space-20));
}

.skill-info {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--cb-space-12);
}

.vp-doc .name {
  margin: 0;
  padding: 0;
  border: 0;
  font-size: var(--cb-font-size-18);
  font-weight: var(--cb-weight-title);
  line-height: var(--cb-leading-title);
  letter-spacing: normal;
  overflow-wrap: anywhere;
}

.badge {
  justify-self: start;
  font-size: var(--cb-font-size-12);
  color: var(--cb-text-muted);
}

.license {
  font-size: var(--cb-font-size-12);
  color: var(--cb-text-muted);
}

.description {
  font-size: var(--cb-font-size-14);
  line-height: var(--cb-leading-normal);
  color: var(--cb-text);
}

.keywords {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-6);
  margin-top: var(--cb-space-8);
}

.keyword {
  padding: var(--cb-space-2) var(--cb-space-8);
  border-radius: var(--cb-radius-sm);
  font-size: var(--cb-font-size-12);
  color: var(--cb-text-muted);
  background: var(--cb-bg);
}

.vp-doc .detail {
  margin: auto 0 0;
  padding-top: var(--cb-space-20);
  font-size: var(--cb-font-size-14);
  line-height: var(--cb-leading-normal);
}

.detail a {
  display: inline-block;
  min-height: var(--cb-target-min);
}

@media (width <= 1100px) {
  #results {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (width <= 680px) {
  .controls {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }

  .search {
    grid-column: 1 / -1;
  }

  #results {
    grid-template-columns: minmax(0, 1fr);
  }

  .card {
    padding: var(--cb-space-20);
  }
}
</style>
