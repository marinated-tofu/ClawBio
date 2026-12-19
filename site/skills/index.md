---
title: Skill catalog
layout: page
outline: false
---

<script setup>
import facts from '../.vitepress/generated/facts.json'
</script>

<div class="vp-doc skills-page">

<p class="eyebrow">The ClawBio library</p>

# Browse ClawBio skills

<p class="intro">Search {{ facts.skillCount }} ClawBio skills by name, scientific task or keyword. Each card links to its documentation, generated from the skill's <code>SKILL.md</code> and <code>skills/catalog.json</code>. <strong>MVP</strong> skills have a runnable demo and tests; <strong>planned</strong> skills are specified and in progress (<a href="./highlights">highlights</a>, <a href="../guide/concepts/skill-lifecycle">skill lifecycle</a>).</p>

<SkillCatalog />

</div>
