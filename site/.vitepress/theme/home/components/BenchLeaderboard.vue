<script setup lang="ts">
// The benchmarks page's live part: the run's meta cards, the totals and one row per skill, read
// from bench_runs/leaderboard.json at build time. The page's words are in home/benchmarks.md.
import { data as bench } from '../../../data/leaderboard.data.ts'
import { STATUS_LABEL, rowView, skillPage, summaryText, totals } from '../../../data/leaderboard.ts'
import type { Status } from '../../../data/leaderboard.ts'
import { data as facts } from '../../../data/site-facts.data.ts'
import { url } from '../url.ts'

/** The pill class of each status; a harness error shares the P0 pill, a regression has a plain one. */
const STATUS_CLASS: Record<Status, string> = {
  clear: 'status-clear',
  watch: 'status-watch',
  p1: 'status-p1',
  p0: 'status-p0',
  infra: 'status-p0',
  regressed: 'status-regressed',
}

const rows = bench.rows.map((row) => ({ row, view: rowView(row) }))
const passing = totals(bench)
const summary = summaryText(bench, facts.skills)
const commitUrl = (sha: string): string => `https://github.com/ClawBio/ClawBio/commit/${sha}`
</script>

<template>
  <div class="meta-grid">
    <div class="meta-card">
      <div class="meta-label">Last Run</div>
      <div class="meta-value">{{ bench.date }}</div>
    </div>
    <div class="meta-card">
      <div class="meta-label">Bench</div>
      <div class="meta-value">
        <a href="https://github.com/biostochastics/clawbio_bench" target="_blank">clawbio_bench v{{ bench.suite }}</a>
      </div>
    </div>
    <div class="meta-card">
      <div class="meta-label">Bench Author</div>
      <div class="meta-value">{{ bench.author }}</div>
    </div>
    <div class="meta-card">
      <div class="meta-label">ClawBio Commit</div>
      <div class="meta-value">
        <a :href="commitUrl(bench.commit)" target="_blank"
          ><code>{{ bench.commit }}</code></a
        >
      </div>
    </div>
  </div>

  <div class="summary-bar">
    <div>
      <div class="summary-headline">
        <span class="pass">{{ passing.pass }}</span> / {{ passing.total }} tests passing
        <span class="u-c-text-muted-fw-600">({{ passing.rate }}%)</span>
      </div>
      <div class="summary-rest">{{ summary }}</div>
    </div>
  </div>

  <div class="table-wrap" role="region" aria-label="Benchmark leaderboard" tabindex="0">
    <table class="leaderboard">
      <caption class="sr-only">
        Benchmark results per skill
      </caption>
      <thead>
        <tr>
          <th scope="col">Skill</th>
          <th scope="col">Pass / Total</th>
          <th scope="col">Rate</th>
          <th scope="col">Worst Findings</th>
          <th scope="col">Status</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="{ row, view } in rows" :key="row.skill">
          <th scope="row">
            <a class="skill-link" :href="url(`/docs/skills/${skillPage(row.folder)}`)">{{ row.skill }}</a>
          </th>
          <td>{{ view.passText }}</td>
          <td>
            <div class="rate-cell" :class="`tone-${view.tone}`">{{ view.rateText }}</div>
            <span class="rate-bar-wrap"
              ><svg class="rate-bar" :class="`tone-${view.tone}`" aria-hidden="true">
                <rect :width="`${view.width}%`" height="100%" rx="2" /></svg
            ></span>
          </td>
          <td>
            <template v-for="(finding, i) in view.findings" :key="finding"
              >{{ i > 0 ? ' ' : '' }}<span class="finding-tag">{{ finding }}</span></template
            >
          </td>
          <td>
            <span class="pill-status" :class="STATUS_CLASS[row.status]">{{ STATUS_LABEL[row.status] }}</span>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
