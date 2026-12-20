<script setup lang="ts">
// A workshop guide's bar: the ClawBio home link and the guide's section links (id, label).
import { url } from '../../url.ts'

const { links } = defineProps<{ links: [string, string][] }>()
</script>

<template>
  <nav>
    <a :href="url('/')" class="nav-logo">ClawBio</a>
    <ul class="nav-links">
      <li v-for="[id, label] in links" :key="id">
        <a :href="`#${id}`">{{ label }}</a>
      </li>
    </ul>
  </nav>
</template>
