---
title: Contributors
description: Everyone who has committed to ClawBio on GitHub, with their contribution counts.
---

<script setup lang="ts">
import { data } from '../.vitepress/data/contributors.data.ts'
import { data as live } from '../.vitepress/data/site-facts.data.ts'
import ContributorGrid from '../.vitepress/theme/components/ContributorGrid.vue'

const total = data.contributors.reduce((sum, c) => sum + c.contributions, 0)
</script>

# Contributors

ClawBio is built by **{{ live.contributors }} people** with
**{{ total.toLocaleString('en-GB') }} commits** between them. Each card links to the
contributor's GitHub profile; the count is commits on the default branch, as GitHub counts them.

<ContributorGrid :contributors="data.contributors" />

<p class="source-note">List from the GitHub REST API (<code>/repos/ClawBio/ClawBio/contributors</code>),
read when the site is built ({{ data.source }}). Bots are left out. Want to join them? Start with
<a href="/contributing/">Contributing</a>.</p>

## About a contributor map

A geographic map of contributors is not shown: GitHub does not record where people are, and the
free-text location on a profile is optional and unverified. A map would need each contributor to
opt in with a location of their choice, so it is left out.
