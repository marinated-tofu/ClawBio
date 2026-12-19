---
title: Skill catalog
outline: false
---

<script setup>
import facts from '../.vitepress/generated/facts.json'
</script>

# Skill catalog

{{ facts.skillCount }} skills, generated from each skill's `SKILL.md` and
`skills/catalog.json`. **MVP** skills have a runnable demo and tests; **planned**
skills are specified and in progress. See the [skill lifecycle](/guide/concepts/skill-lifecycle).

<SkillCatalog />
