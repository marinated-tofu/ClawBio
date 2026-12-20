---
description: "Search ClawBio skills by name, scientific task or keyword. Each card links to its documentation, generated from the skill's SKILL.md."
title: 'Skill catalogue'
aside: false
outline: false
pageClass: cb-wide
---

<script setup lang="ts">
import skills from '../.vitepress/generated/skills.json'

// The catalog's words (its controls and counts), with the page's other text.
const labels = {
  filter: 'Filter skills',
  search: 'Search skills',
  placeholder: 'Try RNA-seq, variants, proteomics…',
  reset: 'Reset',
  count: '{shown} of {total} skills',
  list: 'Skills',
  tags: 'Tags:',
  read: 'Read the {name} documentation',
}
const STATUS = {
  mvp: { text: 'MVP', type: 'tip' },
  planned: { text: 'Planned', type: 'info' },
} as const
const view = {
  id: 'skill',
  filters: [
  {
    key: 'status',
    label: 'Status',
    all: 'All statuses',
    options: [
      { value: 'mvp', label: 'MVP' },
      { value: 'planned', label: 'Planned' },
    ],
  },
  { key: 'tag', label: 'Tag', all: 'All tags' },
  ],
}
// Every skill, from skills/catalog.json via the build (generated/skills.json).
const items = skills.map((s) => ({
  id: s.name,
  title: s.name,
  link: `/docs/skills/${s.name}`,
  meta: [s.version ? `v${s.version.replace(/^v/u, '')}` : '', s.license ? `Licence: ${s.license}` : ''].filter(Boolean),
  badge: s.status === 'mvp' ? STATUS.mvp : STATUS.planned,
  description: s.description,
  tags: s.tags.slice(0, 6),
  facets: { status: s.status, tag: s.tags },
  keywords: `${s.alias} ${s.tags.join(' ')}`,
}))
</script>

<Badge type="tip" text="The ClawBio library" />

# Skill catalogue

Search ClawBio skills by name, scientific task or keyword. Each card links to its documentation.

**MVP** skills have a runnable demo and tests; **planned** skills are specified and in progress ([highlights](./highlights), [skill lifecycle](../guide/concepts/skill-lifecycle)).

<DataList :items="items" :labels="labels" :view="view">

<template #empty>

No matching skills. Try a broader search or clear the search box.

</template>
</DataList>

[Skill metadata (JSON)](/.well-known/agent-skills/index.json){target="_self"}

---

Names, descriptions, versions, licences and tags come from each skill’s frontmatter.

ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.
