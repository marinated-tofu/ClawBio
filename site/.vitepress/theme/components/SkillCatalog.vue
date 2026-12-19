<script setup lang="ts">
import { computed, ref } from 'vue'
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
}

const all = skills as Skill[]
const query = ref('')
const status = ref('all')
const tag = ref('all')

const tagOptions = computed(() => {
  const counts = new Map<string, number>()
  for (const s of all) for (const t of s.tags) counts.set(t, (counts.get(t) ?? 0) + 1)
  return [...counts.entries()]
    .filter(([, n]) => n > 1)
    .toSorted((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .map(([t, n]) => ({ value: t, label: `${t} (${n})` }))
})

const results = computed(() => {
  const q = query.value.trim().toLowerCase()
  return all.filter(
    (s) =>
      (status.value === 'all' || s.status === status.value) &&
      (tag.value === 'all' || s.tags.includes(tag.value)) &&
      (!q || `${s.name} ${s.alias} ${s.description} ${s.tags.join(' ')}`.toLowerCase().includes(q)),
  )
})

function reset() {
  query.value = ''
  status.value = 'all'
  tag.value = 'all'
}
</script>

<template>
  <div class="skill-catalog not-prose">
    <form class="filters" role="search" aria-label="Filter skills" @submit.prevent>
      <div class="field grow">
        <label for="skill-q">Search skills</label>
        <input id="skill-q" v-model="query" type="search" placeholder="e.g. pharmacogenomics, vcf, gwas" />
      </div>
      <div class="field">
        <label for="skill-status">Status</label>
        <select id="skill-status" v-model="status">
          <option value="all">All statuses</option>
          <option value="mvp">MVP</option>
          <option value="planned">Planned</option>
        </select>
      </div>
      <div class="field">
        <label for="skill-tag">Tag</label>
        <select id="skill-tag" v-model="tag">
          <option value="all">All tags</option>
          <option v-for="t in tagOptions" :key="t.value" :value="t.value">{{ t.label }}</option>
        </select>
      </div>
      <button type="button" class="reset" @click="reset">Reset filters</button>
    </form>

    <p class="count" role="status" aria-live="polite">Showing {{ results.length }} of {{ all.length }} skills</p>

    <ul class="grid" aria-label="Skills">
      <li v-for="s in results" :key="s.name" class="card">
        <h2 class="card-title">
          <a :href="withBase(`/skills/${s.name}`)">{{ s.name }}</a>
          <SkillStatus :status="s.status" />
        </h2>
        <p class="desc">{{ s.description }}</p>
        <p v-if="s.tags.length" class="tags">
          <span class="sr-only">Tags: </span>
          <span v-for="t in s.tags.slice(0, 4)" :key="t" class="tag">{{ t }}</span>
        </p>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 1rem;
  align-items: flex-end;
  margin: 1.5rem 0 0.5rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  min-width: 10rem;
}

.field.grow {
  flex: 1 1 16rem;
}

.field label {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--vp-c-text-1);
}

.field input,
.field select {
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--vp-c-text-3);
  border-radius: 6px;
  color: var(--vp-c-text-1);
  background: var(--vp-c-bg);
  font-size: 0.95rem;
}

.field input:focus-visible,
.field select:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
}

.reset {
  padding: 0.45rem 0.9rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  color: var(--vp-c-text-1);
  font-size: 0.9rem;
}

.reset:hover {
  border-color: var(--vp-c-brand-1);
}

.reset:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
}

.count {
  margin: 0.75rem 0;
  color: var(--vp-c-text-2);
  font-size: 0.9rem;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr));
  gap: 1rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.card {
  margin: 0;
  padding: 1rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 10px;
  background: var(--vp-c-bg-soft);
}

.card-title {
  margin: 0 0 0.5rem;
  padding: 0;
  border: 0;
  font-size: 1rem;
  line-height: 1.6rem;
  letter-spacing: normal;
}

.card-title a {
  font-weight: 600;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.desc {
  display: -webkit-box;
  overflow: hidden;
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.4rem;
  color: var(--vp-c-text-1);
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 4;
  line-clamp: 4;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin: 0.6rem 0 0;
}

.tag {
  padding: 0 0.45rem;
  border-radius: 4px;
  font-size: 0.75rem;
  color: var(--vp-c-text-1);
  background: var(--vp-c-default-soft);
}
</style>
