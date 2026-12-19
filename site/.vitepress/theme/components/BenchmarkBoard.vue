<script setup lang="ts">
import lb from '../../generated/leaderboard.json'
</script>

<!-- benchmarks.html's meta cards, summary bar and leaderboard table, read from generated/leaderboard.json. -->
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
              <span :class="['pill-status', `status-${r.tone}`]">{{ r.status }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
.meta-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr));
  gap: 1rem;
  margin: 1.5rem 0 2rem;
}

.meta-card {
  padding: 1rem 1.2rem;
  border: 1px solid var(--cb-border);
  border-radius: 10px;
  background: var(--cb-bg-2);
}

.meta-label {
  margin-bottom: 0.35rem;
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--cb-text-muted);
}

.meta-value {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 600;
}

.meta-value a {
  color: var(--cb-link);
  text-decoration: none;
}

.meta-value a:hover {
  text-decoration: underline;
}

.summary-bar {
  margin-bottom: 2rem;
  padding: 1.5rem 1.8rem;
  border: 1px solid var(--cb-border);
  border-radius: 12px;
  background: var(--cb-bg-2);
}

.summary-text {
  margin: 0;
}

.summary-headline {
  display: block;
  font-size: 1.6rem;
  font-weight: 800;
  line-height: 1.3;
}

.summary-rest {
  display: block;
  margin: 0.5rem 0 0;
  font-size: 0.95rem;
  color: var(--cb-text-muted);
}

.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--cb-border);
  border-radius: 12px;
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
  padding: 0.9rem 1rem;
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-align: left;
  text-transform: uppercase;
  color: var(--cb-text-muted);
  background: var(--cb-bg-3);
}

.vp-doc .leaderboard tbody th,
.vp-doc .leaderboard tbody td {
  padding: 0.95rem 1rem;
  border-bottom: 1px solid var(--cb-border);
  font-size: 0.94rem;
  text-align: left;
  vertical-align: middle;
  background: var(--cb-bg-2);
}

.vp-doc .leaderboard tbody tr:hover > * {
  background: var(--cb-bg-3);
}

.rate-cell {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.finding-tag {
  display: inline-block;
  margin: 0.1rem 0.25rem 0.1rem 0;
  padding: 0.1rem 0.45rem;
  border: 1px solid var(--cb-border);
  border-radius: 4px;
  font-family: var(--cb-font-mono);
  font-size: 0.78rem;
  color: var(--cb-text-muted);
  background: var(--cb-bg-3);
}

.pill-status {
  display: inline-block;
  padding: 0.18rem 0.55rem;
  border: 1px solid;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.06em;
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
