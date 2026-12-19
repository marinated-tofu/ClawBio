<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  MARK_ICON,
  READINESS_LABEL,
  nativeSkills,
  nextSort,
  repoColumns,
  repoCount,
  repoMatches,
  repos,
  skillColumns,
  sortRows,
} from '../marketplace.ts'
import type { Filter, Sort } from '../marketplace.ts'
import '../styles/market.css'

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
const sortedSkills = computed(() => sortRows(nativeSkills, skillColumns, skillSort.value))
const shown = computed(() => new Set(repos.filter((r) => repoMatches(r, query.value, filter.value)).map((r) => r.name)))
const ready = repos.filter((r) => r.readiness === 'ready').length
const partial = repos.filter((r) => r.readiness === 'partial').length

const ariaSort = (sort: Sort | null, column: number): 'ascending' | 'descending' | undefined => {
  if (sort?.column !== column) {
    return undefined
  }
  return sort.ascending ? 'ascending' : 'descending'
}
const headerClass = (sort: Sort | null, column: number, align?: string): (string | undefined)[] => [
  sort?.column === column ? 'sorted' : undefined,
  sort?.column === column && !sort.ascending ? 'desc' : undefined,
  align === 'right' ? 'u-ta-right' : undefined,
  align === 'center' ? 'u-ta-center' : undefined,
]

function toggle(name: string, event: Event): void {
  // A click on the repository's own link follows the link and leaves the checklist as it is.
  if (event.target instanceof Element && event.target.closest('a')) {
    return
  }
  const next = new Set(open.value)
  if (!next.delete(name)) {
    next.add(name)
  }
  open.value = next
}
</script>

<template>
  <div class="cb-market">
    <div class="ambient"></div>

    <div class="container">
      <header>
        <div class="header-badge fade-in"><span class="pulse"></span> OpenClaw Ecosystem</div>
        <h1 class="fade-in delay-1">Biology <span class="highlight">Skill</span> Marketplace</h1>
        <p class="subtitle fade-in delay-2">
          Curated biology &amp; biomedical AI agent skills from across GitHub. Click any column header to sort. Click a
          row to expand the readiness checklist.
        </p>
      </header>

      <div class="stats-bar fade-in delay-3">
        <div class="stat">
          <span class="stat-value">{{ repos.length }}</span><span class="stat-label">Repositories</span>
        </div>
        <div class="stat"><span class="stat-value">2,000+</span><span class="stat-label">Total Skills</span></div>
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
        <div class="legend-item">
          <span class="readiness ready u-p-2px-8px-fs-10px">&#10003; READY</span> SKILL.md + OpenClaw frontmatter
        </div>
        <div class="legend-item">
          <span class="readiness partial u-p-2px-8px-fs-10px">~ PARTIAL</span> SKILL.md but missing metadata
        </div>
        <div class="legend-item">
          <span class="readiness not-ready u-p-2px-8px-fs-10px">&mdash; FRAMEWORK</span> Needs adaptation
        </div>
      </div>

      <div class="section-header fade-in delay-4">
        <h2>Repositories</h2>
        <span class="count" aria-live="polite">{{ repoCount(shown.size) }}</span>
      </div>

      <div class="table-wrap fade-in delay-4">
        <table class="s-table">
          <thead>
            <tr>
              <th
                v-for="(column, i) in repoColumns"
                :key="column.label"
                :class="headerClass(repoSort, i, column.align)"
                :aria-sort="ariaSort(repoSort, i)"
              >
                <button type="button" class="sort" @click="repoSort = nextSort(repoSort, i)">
                  {{ column.label }} <span class="sort-arrow" aria-hidden="true">&#9650;</span>
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            <template v-for="repo in sortedRepos" :key="repo.name">
              <tr
                v-show="shown.has(repo.name)"
                class="clickable"
                tabindex="0"
                :aria-expanded="open.has(repo.name)"
                @click="toggle(repo.name, $event)"
                @keydown.enter.self="toggle(repo.name, $event)"
                @keydown.space.self.prevent="toggle(repo.name, $event)"
              >
                <td>
                  <div class="col-repo">
                    <span class="org">{{ repo.org }}</span><a :href="repo.url" target="_blank">{{ repo.name }}</a>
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
              <tr v-show="shown.has(repo.name)" class="detail-row" :class="{ open: open.has(repo.name) }">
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
          </tbody>
        </table>
      </div>

      <div class="section-header fade-in">
        <h2>ClawBio Native Skills</h2>
        <span class="count">{{ nativeSkills.length }} skills</span>
      </div>

      <div class="table-wrap fade-in">
        <table class="s-table">
          <thead>
            <tr>
              <th
                v-for="(column, i) in skillColumns"
                :key="column.label"
                :class="headerClass(skillSort, i, column.align)"
                :aria-sort="ariaSort(skillSort, i)"
              >
                <button type="button" class="sort" @click="skillSort = nextSort(skillSort, i)">
                  {{ column.label }} <span class="sort-arrow" aria-hidden="true">&#9650;</span>
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="skill in sortedSkills" :key="skill.name">
              <td>
                <div class="skill-name-cell">
                  <span class="skill-emoji">{{ skill.emoji }}</span><span class="skill-name">{{ skill.name }}</span>
                </div>
              </td>
              <td class="skill-desc-text">{{ skill.description }}</td>
              <td>
                <span class="status-dot" :class="skill.live ? 'live' : 'beta'"></span
                ><span class="status-label">{{ skill.status }}</span>
              </td>
              <td :class="skill.python ? 'u-ta-center-c-accent-green' : 'u-ta-center-c-text-muted'">
                {{ skill.python ? MARK_ICON.y : MARK_ICON.n }}
              </td>
              <td :class="skill.tests === null ? 'u-ta-center-c-text-muted' : 'u-ta-center-c-accent-green-plus2'">
                {{ skill.tests ?? MARK_ICON.n }}
              </td>
              <td :class="skill.demo ? 'u-ta-center-c-accent-green' : 'u-ta-center-c-text-muted'">
                {{ skill.demo ? MARK_ICON.y : MARK_ICON.n }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <footer>
        <p class="u-mb-8px">
          <strong class="u-c-text-secondary">BioSkill Marketplace</strong> &mdash; curated by
          <a href="https://github.com/ClawBio/ClawBio">ClawBio</a>
        </p>
        <p>
          Data sourced from GitHub &middot; March 2026 &middot;
          <a href="https://github.com/openclaw/clawhub">ClawHub Registry</a> &middot;
          <a href="https://clawbio.github.io/">clawbio.github.io</a>
        </p>
        <p class="u-mt-12px-fs-11px-plus1">To submit a skill, follow the OpenClaw SKILL.md template and open a PR.</p>
      </footer>
    </div>
  </div>
</template>
