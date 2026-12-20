<script setup lang="ts">
import { data as bench } from '../../../data/leaderboard.data.ts'
import { STATUS_LABEL, percent, rowView, summaryText, totals } from '../../../data/leaderboard.ts'
import type { Status } from '../../../data/leaderboard.ts'
import { data as facts } from '../../../data/site-facts.data.ts'
import { url } from '../url.ts'
import '../styles/bench.css'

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
const { baseline } = bench
const commitUrl = (sha: string): string => `https://github.com/ClawBio/ClawBio/commit/${sha}`
</script>

<template>
  <div class="cb-bench">
    <nav>
      <a class="nav-logo" :href="url('/')"><span>🦖</span> ClawBio</a>
      <ul class="nav-links">
        <li><a :href="url('/#skills')">Skills</a></li>
        <li><a :href="url('/benchmarks.html')" class="u-c-accent-fw-600">Benchmarks</a></li>
        <li><a :href="url('/#marketplace')" class="u-c-accent-fw-600">Marketplace</a></li>
        <li><a :href="url('/docs/')" class="u-c-accent2-fw-600">Docs</a></li>
        <li><a href="https://github.com/ClawBio/ClawBio" target="_blank">GitHub</a></li>
      </ul>
    </nav>

    <main id="content">
      <section class="hero">
        <div class="hero-badge">Public Scientific Correctness Leaderboard</div>
        <h1>We benchmark our skills.<br /><em>We publish the failures.</em><br />We fix them.</h1>
        <p>
          Every ClawBio skill is tested by an independent benchmark suite that checks scientific correctness, edge case
          behaviour, and reporting honesty. The full scorecard, the bench commit, and every open remediation task are
          public. Numbers below are regenerated from
          <a href="https://github.com/biostochastics/clawbio_bench" target="_blank" class="u-c-accent2"
            >clawbio_bench</a
          >
          against the latest ClawBio commit, not from a static report.
        </p>
      </section>

      <section>
        <div class="section-inner">
          <div class="meta-grid">
            <div class="meta-card">
              <div class="meta-label">Last Run</div>
              <div class="meta-value">{{ bench.date }}</div>
            </div>
            <div class="meta-card">
              <div class="meta-label">Bench</div>
              <div class="meta-value">
                <a href="https://github.com/biostochastics/clawbio_bench" target="_blank"
                  >clawbio_bench v{{ bench.suite }}</a
                >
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

          <div class="table-wrap">
            <table class="leaderboard">
              <thead>
                <tr>
                  <th>Skill</th>
                  <th>Pass / Total</th>
                  <th>Rate</th>
                  <th>Worst Findings</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="{ row, view } in rows" :key="row.skill">
                  <td>
                    <a
                      class="skill-link"
                      :href="`https://github.com/ClawBio/ClawBio/tree/main/skills/${row.folder}`"
                      target="_blank"
                      >{{ row.skill }}</a
                    >
                  </td>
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

          <p class="u-mt-1p5rem-c-text-muted-plus1">
            Status legend: <span class="pill-status status-clear">Clear</span> at or above 75%,
            <span class="pill-status status-watch">Watch</span> active remediation,
            <span class="pill-status status-p1">P1</span> medium priority fix,
            <span class="pill-status status-p0">Infra</span> harness setup error (under investigation, not a science
            regression). Bench source and harness implementations:
            <a href="https://github.com/biostochastics/clawbio_bench" target="_blank" class="u-c-accent2"
              >biostochastics/clawbio_bench</a
            >.
          </p>
        </div>
      </section>

      <section class="u-bg-bg2-bt-1px-solid-border-plus1">
        <div class="section-inner">
          <div class="section-label">Why this exists</div>
          <h2 class="section-title">Most bio-skill repositories never publish a number.</h2>
          <p class="section-sub">
            "59 skills, 1,401 tests" is a claim any project can make. Scientific correctness, edge case stability, and
            reporting honesty are different measurements, and they are the ones that decide whether a skill should run
            on a clinician's data.
          </p>

          <div class="principles-grid">
            <div class="principle-card">
              <h3>Independent</h3>
              <p>
                Benchmark is in a separate repository, written and run by a third party. ClawBio cannot quietly tune the
                rubric.
              </p>
            </div>
            <div class="principle-card">
              <h3>Three dimensions</h3>
              <p>
                Safety: does the skill reject unsafe input. Correctness: does it produce the right number. Honesty: does
                the report match what the code actually computed.
              </p>
            </div>
            <div class="principle-card">
              <h3>Public failure surface</h3>
              <p>
                Every failing test maps to a tagged finding (<code>fst_mislabeled</code>, <code>heim_unbounded</code>,
                <code>pathology_flagged</code>). Every finding maps to a remediation task with an assignee.
              </p>
            </div>
            <div class="principle-card">
              <h3>Block on regression</h3>
              <p>
                The pr-audit skill runs the bench on touched skills before merge. New regressions block the PR. Resolved
                findings get highlighted as progress.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section class="cta-section">
        <div class="section-inner">
          <h2 class="section-title">Submit your bio skill. We will benchmark it.</h2>
          <p class="section-sub u-ml-auto-mr-auto">
            Skill authors get an independent third-party correctness audit, a public scoreboard slot, and a remediation
            task list they can work against. No private benchmarks, no marketing-grade pass rates.
          </p>
          <div class="cta-row">
            <a
              class="btn btn-primary"
              href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md"
              target="_blank"
              >Submit a Skill</a
            >
            <a class="btn btn-secondary" href="https://github.com/biostochastics/clawbio_bench" target="_blank"
              >Run the Bench Yourself</a
            >
            <a
              class="btn btn-secondary"
              href="https://github.com/ClawBio/ClawBio/blob/main/REMEDIATION-PLAN.md"
              target="_blank"
              >Full Remediation Plan</a
            >
          </div>
        </div>
      </section>
    </main>

    <footer>
      <p>
        Last benchmark run: {{ bench.date }} against commit
        <a :href="commitUrl(bench.commit)" target="_blank"
          ><code>{{ bench.commit }}</code></a
        >. Original audit baseline {{ baseline.date }} at commit
        <a :href="commitUrl(baseline.commit)" target="_blank"
          ><code>{{ baseline.commit }}</code></a
        >: {{ baseline.pass }} / {{ baseline.total }} ({{ percent(baseline.pass, baseline.total) }}%).
      </p>
      <p class="u-mt-0p5rem">
        ClawBio is open source under the
        <a href="https://github.com/ClawBio/ClawBio/blob/main/LICENSE" target="_blank" class="u-underline"
          >MIT License</a
        >.
      </p>
    </footer>
  </div>
</template>
