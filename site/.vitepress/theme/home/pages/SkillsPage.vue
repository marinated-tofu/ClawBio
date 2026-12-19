<script setup lang="ts">
import { computed, ref } from 'vue'
import { data as skills } from '../../../data/skills-directory.data.ts'
import type { DirectorySkill } from '../../../data/skills-directory.data.ts'
import { url } from '../url.ts'
import '../styles/skills.css'

/** Tags once each, in their frontmatter order. */
const uniqueTags = (s: DirectorySkill): string[] => [...new Set(s.tags)]
const badge = (s: DirectorySkill): string => (s.version ? `v${s.version}` : 'Version not specified')
const licence = (s: DirectorySkill): string => (s.license ? `Licence: ${s.license}` : 'Licence not specified')
/** Everything a search word can match: the card's text, as shown, and its trigger keywords. */
const haystack = (s: DirectorySkill): string =>
  [s.name, badge(s), licence(s), s.description, ...uniqueTags(s), 'Documentation ↗', ...s.trigger_keywords]
    .join(' ')
    .toLowerCase()
const searchable = skills.map((s) => ({ skill: s, text: haystack(s) }))

const query = ref('')
const words = computed(() => query.value.toLowerCase().trim().split(/\s+/u).filter(Boolean))
const shown = computed(
  () => new Set(searchable.filter((s) => words.value.every((w) => s.text.includes(w))).map((s) => s.skill.slug)),
)
</script>

<!-- skills.html: every skill from skills/directory.json, searchable by name, task or keyword. -->
<template>
  <div class="cb-skills">
    <a class="skip-link" href="#main">Skip to skills</a>
    <nav aria-label="Main">
      <a class="logo" :href="url('/')">🦖 ClawBio</a>
      <a :href="url('/skills.html')" aria-current="page">Skills</a>
      <a :href="url('/marketplace.html')">Ecosystem</a>
      <a :href="url('/docs/')">Documentation</a>
    </nav>
    <main id="main" tabindex="-1">
      <div class="eyebrow">The ClawBio library</div>
      <h1>Browse ClawBio skills</h1>
      <p class="intro">
        Search ClawBio skills by name, scientific task or keyword. Each card links to its documentation.
      </p>
      <div class="controls">
        <label class="search"
          >Search skills<input
            id="search"
            v-model="query"
            type="search"
            placeholder="Try RNA-seq, variants, proteomics…"
            autocomplete="off"
        /></label>
      </div>
      <p id="count" class="count" role="status" aria-live="polite">{{ shown.size }} of {{ skills.length }} skills</p>
      <div id="results" class="results">
        <article
          v-for="s in skills"
          :id="s.slug"
          :key="s.slug"
          :hidden="!shown.has(s.slug)"
          :data-search-keywords="s.trigger_keywords.join(' ')"
        >
          <div class="skill-info">
            <h2 class="name">{{ s.name }}</h2>
            <span class="badge">{{ badge(s) }}</span>
            <span class="license">{{ licence(s) }}</span>
            <span class="description">{{ s.description }}</span>
            <span v-if="s.tags.length > 0" class="keywords">
              <span v-for="t in uniqueTags(s)" :key="t" class="keyword">{{ t }}</span>
            </span>
          </div>
          <div class="detail">
            <a
              :aria-label="`Documentation for ${s.name}`"
              :href="`https://github.com/ClawBio/ClawBio/blob/main/skills/${s.slug}/SKILL.md`"
              >Documentation ↗</a
            >
          </div>
        </article>
      </div>
      <p id="empty" :hidden="shown.size !== 0">No matching skills. Try a broader search or clear the search box.</p>
      <p><a :href="url('/skills/directory.json')">Skill metadata (JSON)</a></p>
      <footer>
        Names, descriptions, versions, licences and tags come from each skill’s frontmatter.
        <p>
          ClawBio is a research and educational tool. It is not a medical device and does not provide clinical
          diagnoses. Consult a healthcare professional before making any medical decisions.
        </p>
      </footer>
    </main>
  </div>
</template>
