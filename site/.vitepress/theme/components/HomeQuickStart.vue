<script setup lang="ts">
import facts from '../../generated/facts.json'
</script>

<template>
  <section aria-labelledby="quick-start" class="mx-auto max-w-[1152px] px-6 py-12 sm:px-12 lg:px-16">
    <h2 id="quick-start" class="mb-2 text-2xl font-semibold text-[var(--vp-c-text-1)]">Quick start</h2>
    <p class="mb-4 text-[var(--vp-c-text-2)]">
      Python {{ facts.pythonVersion }}. Runs the pharmacogenomics demo on a public genome in seconds, locally.
    </p>
    <pre
      class="overflow-x-auto rounded-lg bg-[var(--vp-code-block-bg)] p-4 text-sm"
      tabindex="0"
      aria-label="Install and run commands"
    ><code>{{ facts.installCommand }}
{{ facts.demoCommand }}</code></pre>
    <dl class="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
      <div class="rounded-lg border border-[var(--vp-c-divider)] p-4">
        <dt class="text-sm text-[var(--vp-c-text-2)]">Skills</dt>
        <dd class="text-2xl font-bold">{{ facts.skillCount }}</dd>
      </div>
      <div class="rounded-lg border border-[var(--vp-c-divider)] p-4">
        <dt class="text-sm text-[var(--vp-c-text-2)]">MVP</dt>
        <dd class="text-2xl font-bold">{{ facts.mvpCount }}</dd>
      </div>
      <div class="rounded-lg border border-[var(--vp-c-divider)] p-4">
        <dt class="text-sm text-[var(--vp-c-text-2)]">Planned</dt>
        <dd class="text-2xl font-bold">{{ facts.plannedCount }}</dd>
      </div>
      <div class="rounded-lg border border-[var(--vp-c-divider)] p-4">
        <dt class="text-sm text-[var(--vp-c-text-2)]">Galaxy tools bridged</dt>
        <dd class="text-2xl font-bold">{{ facts.galaxyToolCount.toLocaleString('en-GB') }}</dd>
      </div>
    </dl>
  </section>
</template>
