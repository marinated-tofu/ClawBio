---
description: 'Before: the old clawbio.ai pages and the old MkDocs docs.clawbio.ai (baseline.md, measured 19 Dec 2026).'
---

# Docs site: test results, before and after

Before: the old clawbio.ai pages and the old MkDocs docs.clawbio.ai (`baseline.md`, measured 19 Dec 2026).
After: the new VitePress site on branch `voidzero-docs`, built with base `/docs/`.
Both were measured on this machine from a local static server with no compression.
Requests to other hosts were blocked, so only same-origin failures count.

## Before and after

| Measure                                                   | clawbio.ai (before)            | docs.clawbio.ai (before) | New docs (after)                                                               |
| --------------------------------------------------------- | ------------------------------ | ------------------------ | ------------------------------------------------------------------------------ |
| Pages                                                     | 8                              | 122                      | 594 built (479 VitePress pages + HTML decks)                                   |
| Markdown files rendered (of 478 in the repo)              | 0                              | 0                        | 489 of 489 found (0 excluded)                                                  |
| axe WCAG 2.2 A/AA violations, 390 + 1440 px, light + dark | 262 nodes                      | 2,032 nodes              | **0** (96 pages × 4 views)                                                     |
| Lighthouse Performance, phone                             | 94–100                         | 97                       | 97–99 (4 pages, same tool)                                                     |
| Lighthouse Accessibility                                  | 88–100                         | 89–93                    | **100**                                                                        |
| Lighthouse Best Practices                                 | 96–100                         | 100                      | **100**                                                                        |
| Lighthouse SEO                                            | 90–100                         | 100                      | **100**                                                                        |
| LCP                                                       | 779–2,997 ms                   | ~2,100 ms                | 756–1,530 ms                                                                   |
| CLS                                                       | 0–0.004                        | 0                        | 0–0.054                                                                        |
| TBT                                                       | 0–88 ms                        | 38–75 ms                 | 119–165 ms                                                                     |
| Page weight (Lighthouse total bytes, uncompressed)        | 27–378 KB                      | ~975 KB                  | 427–701 KB                                                                     |
| Console errors                                            | 0                              | 4 (on 3 pages)           | **0** (594 pages)                                                              |
| Page (JS) errors                                          | 0                              | 1                        | **0**                                                                          |
| Same-origin 4xx/5xx                                       | 0                              | 1                        | **0**                                                                          |
| Dead internal links                                       | 0 / 9                          | 0 / 136                  | **0**: all 562 sitemap URLs return 200. The build fails on any dead page link. |
| Sideways scroll at 375 px                                 | 2 pages                        | 5 pages                  | **0** (a11y scan at 390 px; DevTools at 375/768/1440 px)                       |
| Python version stated                                     | not stated                     | 3.11+ (wrong)            | `{{ facts.pythonMin }}` from pyproject.toml (3.12)                             |
| Skill count                                               | 111 / 100+ / 95 / 59 / 39 / 28 | 24+ / 48 / 112           | one value, read from catalog.json at build time                                |

The four Lighthouse pages are home, skills, pharmgx-reporter and tutorials/conversational-genome, the same pages as the baseline's `lh.sh`.
They were measured with the same `lighthouse` package and flags.

On GitHub's runner (CI, gzip as on Pages), all 14 audited pages score Performance 98–100 (run 50540206056, commit 6f8e283).
On that run TBT is 25–166 ms and LCP is 662–1,497 ms.
TBT is higher on this machine because its CPU is slower and Lighthouse slows the CPU by 4×.

The baseline's `measure.js` crawl did not finish on the new site: after 65 minutes it had not covered all 594 pages × 4 views, so it was stopped.
The new-site rows above for axe, the sweep, links and overflow come from the gates below.
Those gates use the same axe tags and the same views.

## Gates applied

Each gate fails the `Docs site` workflow when it fails.
`pages.yml` deploys only a commit whose Docs site run passed.

### Browser and output audits (`site/checks/`)

| Gate                                                                      | Command                 | Result                                                                                                                                                                               |
| ------------------------------------------------------------------------- | ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Accessibility (axe-core 4.14, WCAG 2.0/2.1/2.2 A+AA + experimental rules) | `npm run test:a11y`     | 83 hand-written pages, 12 skill pages and the 404 page at 390/1440 px in light and dark: 384 scans, 0 violations, 0 sideways scroll                                                  |
| Console, page-error and HTTP sweep                                        | `npm run test:sweep`    | 594 pages, 0 with errors                                                                                                                                                             |
| Visual regression (Playwright)                                            | `npm run test:visual`   | 4 pages × phone/desktop × light/dark = 16 screenshots; baselines are written on CI's Chromium                                                                                        |
| Chrome DevTools for agents + Lighthouse                                   | `npm run test:devtools` | 14 pages, CI: Accessibility 100, Best Practices 100, SEO 100, Performance 98–100, LCP ≤ 1,497 ms, CLS ≤ 0.054, TBT ≤ 166 ms, no sideways scroll at 375/768/1440 px, 0 console errors |
| Bundle budgets (gzip -9 + brotli q11)                                     | `npm run test:size`     | 0 over budget. Theme 19.7 KB gz, framework 43.7 KB, CSS 21.3 KB, home initial load 101.8 KB gz / 89.8 KB br                                                                          |
| HTTP smoke                                                                | `npm run test:http`     | 15 routes (incl. 404, robots.txt, llms.txt, llms-full.txt, sitemap.xml, agent-skills index); 562/562 sitemap URLs 200; 111/111 SKILL.md digests match                                |
| Output guard (secrets, private IPs, internal hosts, local paths)          | `npm run guard`         | 2,429 files, 14 rules, 0 hits, 6 documented exceptions (localhost tutorials, example paths)                                                                                          |
| OWASP ZAP baseline                                                        | CI job `zap-baseline`   | 57 pass, 0 fail; the 14 accepted warnings are listed in `.zap/rules.tsv`, each with its reason                                                                                       |

### Static gates (from static-gates.md)

| Gate                                                              | Command                       | Result                          |
| ----------------------------------------------------------------- | ----------------------------- | ------------------------------- |
| Prettier                                                          | `npm run format:check`        | clean                           |
| oxlint (type-aware)                                               | `npm run lint:oxlint`         | 0 warnings, 0 errors            |
| ESLint (vue, vuejs-accessibility, typescript-eslint type-checked) | `npm run lint:eslint`         | 0 problems                      |
| Design tokens                                                     | `npm run lint:design`         | 0 problems                      |
| Stylelint                                                         | `npm run lint:style`          | 0 problems                      |
| markdownlint                                                      | `npm run lint:md`             | 0 issues                        |
| Typecheck                                                         | `npm run typecheck` (vue-tsc) | 0 errors                        |
| Vitest with coverage floors                                       | `npm run test`                | all pass                        |
| fallow (dead code, complexity vs baseline)                        | `npm run fallow`              | pass (CI `static-fallow` green) |
| Modern Web Guidance legacy scan                                   | `npm run test:web-guidance`   | 0 new findings                  |
| npm audit (production deps)                                       | `npm run audit:deps`          | 0                               |
