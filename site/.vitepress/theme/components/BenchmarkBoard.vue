<script setup lang="ts">
import lb from '../../generated/leaderboard.json'

/** Pill class per tone (generate.mts gives each row the tone of its status on the benchmarks page). */
const toneClass: Record<string, string> = {
  clear: 'status-clear',
  watch: 'status-watch',
  p1: 'status-p1',
  p0: 'status-p0',
}
</script>

<!-- The benchmarks page's meta cards, summary bar and leaderboard table, read from generated/leaderboard.json. -->
<template>
  <div class="board">
    <dl class="meta-grid">
      <div v-for="m in lb.meta" :key="m.label" class="meta-card">
        <dt class="meta-label">{{ m.label }}</dt>
        <dd class="meta-value">
          <a v-if="m.href" :href="m.href">{{ m.value }}</a>
          <template v-else>{{ m.value }}</template>
        </dd>
      </div>
    </dl>
    <div class="summary-bar">
      <!-- One paragraph, two lines: a bold lead line styled as a <p> reads as an unmarked heading (axe p-as-heading). -->
      <p class="summary-text">
        <strong class="summary-headline">{{ lb.headline }}</strong>
        <span class="summary-rest">{{ lb.summary }}</span>
      </p>
    </div>
    <div class="table-wrap" role="region" aria-label="Benchmark leaderboard" tabindex="0">
      <table class="leaderboard">
        <caption class="sr-only">
          Benchmark results per skill
        </caption>
        <thead>
          <tr>
            <th scope="col">Skill</th>
            <th scope="col">Pass / total</th>
            <th scope="col">Rate</th>
            <th scope="col">Worst findings</th>
            <th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in lb.rows" :key="r.skill">
            <th scope="row">{{ r.skill }}</th>
            <td class="rate-cell">{{ r.pass }}</td>
            <td class="rate-cell">{{ r.rate }}</td>
            <td>
              <span v-for="f in r.findings" :key="f" class="finding-tag">{{ f }}</span>
              <template v-if="!r.findings.length">none</template>
            </td>
            <td>
              <span :class="['pill-status', toneClass[r.tone]]">{{ r.status }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
/* fallow-ignore-file css-dead-surface -- .vp-doc is VitePress' content wrapper, an ancestor outside this component */
.meta-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr));
  gap: var(--cb-space-16);
  margin: var(--cb-space-24) 0 var(--cb-space-32);
}

.meta-card {
  padding: var(--cb-space-16) var(--cb-space-20);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-xl);
  background: var(--cb-bg-2);
}

.meta-label {
  margin-bottom: var(--cb-space-6);
  font-size: var(--cb-font-size-12);
  font-weight: var(--cb-weight-semibold);
  letter-spacing: var(--cb-tracking-meta);
  text-transform: uppercase;
  color: var(--cb-text-muted);
}

.meta-value {
  margin: 0;
  font-size: var(--cb-font-size-17);
  font-weight: var(--cb-weight-semibold);
}

.meta-value a {
  color: var(--cb-link);
  text-decoration: none;
}

.meta-value a:hover {
  text-decoration: underline;
}

.summary-bar {
  margin-bottom: var(--cb-space-32);
  padding: var(--cb-space-24) var(--cb-space-28);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-2xl);
  background: var(--cb-bg-2);
}

.summary-text {
  margin: 0;
}

.summary-headline {
  display: block;
  font-size: var(--cb-font-size-26);
  font-weight: var(--cb-weight-extrabold);
  line-height: var(--cb-leading-snug);
}

.summary-rest {
  display: block;
  margin: var(--cb-space-8) 0 0;
  font-size: var(--cb-font-size-15);
  color: var(--cb-text-muted);
}

.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-2xl);
}

.vp-doc .leaderboard {
  display: table;
  width: 100%;
  margin: 0;
  border: 0;
  border-collapse: collapse;
  background: var(--cb-bg-2);
}

.vp-doc .leaderboard thead th {
  padding: var(--cb-space-14) var(--cb-space-16);
  font-size: var(--cb-font-size-13);
  font-weight: var(--cb-weight-bold);
  letter-spacing: var(--cb-tracking-caps);
  text-align: left;
  text-transform: uppercase;
  color: var(--cb-text-muted);
  background: var(--cb-bg-3);
}

.vp-doc .leaderboard tbody th,
.vp-doc .leaderboard tbody td {
  padding: var(--cb-space-16) var(--cb-space-16);
  border-bottom: 1px solid var(--cb-border);
  font-size: var(--cb-font-size-15);
  text-align: left;
  vertical-align: middle;
  background: var(--cb-bg-2);
}

.vp-doc .leaderboard tbody tr:hover > * {
  background: var(--cb-bg-3);
}

.rate-cell {
  font-weight: var(--cb-weight-bold);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.finding-tag {
  display: inline-block;
  margin: var(--cb-space-2) var(--cb-space-4) var(--cb-space-2) 0;
  padding: var(--cb-space-2) var(--cb-space-8);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-sm);
  font-family: var(--cb-font-mono);
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
  background: var(--cb-bg-3);
}

.pill-status {
  display: inline-block;
  padding: var(--cb-space-2) var(--cb-space-8);
  border: 1px solid;
  border-radius: var(--cb-radius-full);
  font-size: var(--cb-font-size-12);
  font-weight: var(--cb-weight-bold);
  letter-spacing: var(--cb-tracking-caps);
  text-transform: uppercase;
}

.status-clear {
  color: var(--cb-accent);
  background: var(--cb-accent-soft);
}

.status-watch {
  color: var(--cb-info);
  background: var(--cb-info-soft);
}

.status-p1 {
  color: var(--cb-warn);
  background: var(--cb-warn-soft);
}

.status-p0 {
  color: var(--cb-danger);
  background: var(--cb-danger-soft);
}
</style>
