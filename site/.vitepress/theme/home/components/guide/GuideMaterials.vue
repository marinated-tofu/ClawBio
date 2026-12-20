<script setup lang="ts">
// A workshop guide's materials: its links, the skills it uses and what you need.
import type { GuideMaterialsData } from '../../guide.ts'
import { url } from '../../url.ts'

const { materials } = defineProps<{ materials: GuideMaterialsData }>()
</script>

<template>
  <section id="materials">
    <div class="section-inner">
      <p class="section-label">Materials</p>
      <h2 class="section-title">Workshop materials and links</h2>
      <p class="section-sub">Everything you need to run the practical. No local installation required.</p>

      <h3 class="u-mb-1rem">Essential links</h3>
      <table class="data-table">
        <thead>
          <tr>
            <th>Resource</th>
            <th>Link</th>
            <th>Notes</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="link in materials.links" :key="link.name">
            <td>
              <strong>{{ link.name }}</strong>
            </td>
            <td>
              <a v-if="link.internal" :href="url(link.href)" class="u-c-accent2">{{ link.text }}</a>
              <a v-else :href="link.href" target="_blank" class="u-c-accent2">{{ link.text }}</a>
            </td>
            <td>{{ link.notes }}</td>
          </tr>
        </tbody>
      </table>

      <h3 class="u-mt-2p5rem-mb-1rem">Skills used in this workshop</h3>
      <div class="card-grid">
        <div v-for="skill in materials.skills" :key="skill.title" class="card">
          <h3>{{ skill.title }}</h3>
          <p>{{ skill.text }}</p>
        </div>
      </div>

      <h3 class="u-mt-2p5rem-mb-1rem">Requirements</h3>
      <ul class="checklist">
        <li>A Google account (for Colab access)</li>
        <li>A web browser (Chrome, Firefox, or Safari)</li>
        <li>No installation, no API keys, no payment required</li>
        <li>Approximately {{ materials.minutes }} minutes for the guided practical</li>
      </ul>
    </div>
  </section>
</template>
