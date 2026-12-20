<script setup lang="ts">
// A workshop guide's numbered take-home messages and the medical disclaimer.
import type { GuideCard } from '../../guide.ts'

const { items } = defineProps<{ items: GuideCard[] }>()
</script>

<template>
  <section id="takeaways" class="alt-bg">
    <div class="section-inner">
      <p class="section-label">Summary</p>
      <h2 class="section-title">Take-home messages</h2>

      <div class="card-grid u-cols-1fr">
        <div v-for="(item, i) in items" :key="item.title" class="card u-d-flex-gap-1p2rem-plus1">
          <span class="u-fs-1p8rem-fsh-0">{{ i + 1 }}</span>
          <div>
            <h3>{{ item.title }}</h3>
            <p>{{ item.text }}</p>
          </div>
        </div>
      </div>

      <div class="callout danger u-mt-2rem">
        <strong>Medical disclaimer</strong>
        <p>
          ClawBio is a research and educational tool. It is not a medical device and does not provide clinical
          diagnoses. The findings discussed in this workshop are for educational purposes only. Consult a healthcare
          professional before making any medical decisions based on genetic data.
        </p>
      </div>
    </div>
  </section>
</template>
