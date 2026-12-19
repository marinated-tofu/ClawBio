---
title: Benchmarks
---

<script setup>
import lb from '../.vitepress/generated/leaderboard.json'
</script>

# Benchmarks

ClawBio skills are scored by an independent benchmark suite on scientific
correctness, safety and reporting honesty. Every failure is published. The table
below is generated from the [live leaderboard](https://clawbio.ai/benchmarks.html).

<table>
  <caption class="sr-only">Benchmark results per skill</caption>
  <thead>
    <tr><th scope="col">Skill</th><th scope="col">Pass / total</th><th scope="col">Rate</th><th scope="col">Worst findings</th><th scope="col">Status</th></tr>
  </thead>
  <tbody>
    <tr v-for="r in lb.rows" :key="r.skill">
      <th scope="row">{{ r.skill }}</th><td>{{ r.pass }}</td><td>{{ r.rate }}</td><td>{{ r.findings }}</td><td>{{ r.status }}</td>
    </tr>
  </tbody>
</table>

- [How to benchmark a skill](/guide/how-to/benchmarking)
- [Atlas benchmark preflight](./atlas-preflight)
