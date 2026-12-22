# ClawBio docs site

The ClawBio documentation: a VitePress 2 site, written in TypeScript, served at
[clawbio.ai/docs/](https://clawbio.ai/docs/). It replaces docs.clawbio.ai (ClawBio/docs,
MkDocs Material) and renders every Markdown file in this repository.

## Commands

```sh
npm ci
npm run dev              # generate pages + dev server (http://localhost:5173/docs/)
npm run build            # the whole site: see "One build" below (also `make site` at the root)
npm run verify           # the static gates in parallel: format, lint, design tokens, typecheck, tests
npm run check:all        # every gate: the static ones, the build, then the browser and output gates
DOCS_BASE=/ npm run build  # docs at the root instead of /docs/
```

## One build

`npm run build` (`scripts/build.mts`) is the only build. It writes `site/.output/`, the whole
deployable site, in this order:

```text
generate      .vitepress/scripts/generate.mts   catalog.json vs skill folders, leaderboard from
                                                bench_runs/leaderboard.json, every docs page, facts,
                                                sidebars, root-urls.json vs the root pages
vitepress     VitePress build at DOCS_BASE      -> .vitepress/dist (the browser and output checks read it)
home          the root pages (home/, second VitePress site; data loaders in .vitepress/data/)
                                                -> home/.vitepress/dist, plus redirects such as /join/slack/
agent-files   robots.txt, agent-skills index    -> .vitepress/dist
redirects     docs.clawbio.ai redirect bundle   -> redirects-dist/
stage         tracked root files (minus .github, docs/, site/) + root pages + dist at docs/  -> .output/
```

`--only <step>[,<step>]` runs single steps. `SITE_PREVIEW=1` leaves out CNAME and adds `.nojekyll`
(fork previews); `SITE_LIVE_NUMBERS=0` makes the root pages use the committed GitHub numbers
(`.vitepress/data/github-stats.json`) instead of the GitHub API, for reproducible audits.
`LUMA_API_KEY` makes the Events page read its events from the ClawBio calendar on Luma. Without it the
page uses the sample in `.vitepress/data/luma-events.json`, which has the format of Luma's answer. To turn
it on for the deployed site, create a key in Luma (the calendar's Settings, Developer; it needs Luma Plus)
and save it as the repository secret `LUMA_API_KEY`; `pages.yml` passes it to the build, every day and on
each push to main.
Every old URL of the root pages is listed in `.vitepress/data/root-urls.json` (a page, or a
redirect such as `/join/slack/`; rotate the Slack invite there), and `generate` fails on a
root page the list leaves out. `pages.yml` uploads `.output/` to
GitHub Pages, `preview.yml` pushes it to a fork's gh-pages, and `docs.yml` runs every check on
the same build.

## Where content comes from

Nothing in a page is copied by hand from another file. `.vitepress/scripts/generate.mts`
runs before `dev` and `build`:

| Page                                                                                                                    | Source                                                                                                  | Committed?    |
| ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------- |
| `index.md`, `tutorials/`, `hackathon/`, `deployment/`, `reference/*.md`, `contributing/`, `research/`, `presentations/` | hand-written, ported from docs.clawbio.ai                                                               | yes           |
| `guide/index.md`, `skills/index.md`, `benchmarks/index.md`, `community/index.md`                                        | hand-written                                                                                            | yes           |
| `skills/<name>.md`                                                                                                      | `skills/<name>/SKILL.md` + `skills/catalog.json` + optional `skills/<name>/docs.md`                     | no, generated |
| `skills/<name>/**`                                                                                                      | every other `.md` in the skill folder (references, demos, evals, Galaxy tools)                          | no, generated |
| `guide/**`, `community/**`, `reference/commands`, `reference/package`                                                   | `docs/*.md`, root `*.md`, `GENOMEBOOK/`, `examples/`, `commands/`, `clawbio/`, `templates/`, `.github/` | no, generated |
| `.vitepress/generated/*.json`                                                                                           | facts (pyproject.toml, catalog.json), skill index, sidebars, leaderboard (bench_runs/leaderboard.json)  | no, generated |
| `public/`                                                                                                               | decks, slides, images and data from docs.clawbio.ai, served as files                                    | yes           |

`{{ facts.pythonMin }}`, `{{ facts.skillCount }}` and the other keys of
`generated/facts.json` can be used in any page, code blocks included; they are filled at
build time and an unknown key fails the build.

Some files have no page of their own (the page inventory the owner approved on 2026-12-20).
`UNPUBLISHED` in `generate.mts` lists repository files kept off the site (agent instructions,
GitHub forms, skills' Galaxy tool cards, evals, prompts and test
notes, skill folders `generate_catalog.py` leaves out of the catalogue); links to them go to the
page that replaces them, and `redirects/docs.json` sends their old addresses there. Hand-written
pages folded into another page sit in `.vitepress/parts/` and reach that page as a fragment
(`PARTS`); retired hand-written pages sit in `.vitepress/unpublished/`. Neither folder is built.
`<!--fact:stars-->767<!--/fact-->` in a repository file reads 767 on GitHub and the build's number
on the site (`stars`, `forks`, `contributors`, `date`).

The generator fails the build when:

- a tracked `.md` file has no page (exceptions, each with a reason, go in `md-coverage-exclude.jsonc`);
- `skills/catalog.json` misses a skill folder or lists a removed one (run `python scripts/generate_catalog.py`);
- a docs.clawbio.ai URL in `.vitepress/data/legacy-urls.json` has no page.

## Look

The theme reproduces clawbio.ai and docs.clawbio.ai; it adds no design of its own.

### Design tokens

`.vitepress/theme/tokens.css` holds every raw value, in three layers: a palette
(`--cb-palette-*`, each colour once), scales (spacing on a 2px grid, font sizes, line heights,
weights, tracking, radius, motion, sizes, breakpoints) and colour roles (`--cb-bg`,
`--cb-accent`, ...) set per scheme from the palette, as tints of it (`color-mix()`), or as
aliases of other roles. Three checks keep it that way:

- Stylelint (`stylelint-declaration-strict-value`): colour, spacing, type, radius, shadow,
  z-index and motion properties must read `var()` everywhere except tokens.css.
- `npm run check:tokens` (`checks/tokens.mts`): no duplicate palette values, roles read only the
  palette or other roles, no two roles of a scheme share a value unless one aliases the other,
  every token is used, every `var(--cb-*)` is defined, and `@media` widths are the listed breakpoints.
- `npm run lint:design` (ESLint): no raw colours or inline styles in components and scripts.
  `.vitepress/theme/tokens.css` is the only file with raw colours: the clawbio.ai palette
  (GitHub dark: `#0d1117`, `#161b22`, `#21262d`, `#30363d`, `#e6edf3`, `#8b949e`, green
  `#3fb950`, blue `#58a6ff`) from the inline CSS of the former hand-written `index.html`,
  `skills.html` and `benchmarks.html`, and docs.clawbio.ai's `stylesheets/clawbio.css`. `styles.css` maps it onto
  VitePress: system font stack, 60px blurred nav, footer links and credit line, `.btn`-style
  buttons, hero, tutorial and section cards, difficulty badges, admonitions and tables. The
  catalogue follows `skills.html`; the benchmarks page follows `benchmarks.html`. Dark is the
  default, as on both sites; the toggle gives docs.clawbio.ai's light scheme.

### Accessibility adjustments

Only where the original fails WCAG 2.2 AA (text 4.5:1):

| Where                                    | Before                         | After             |
| ---------------------------------------- | ------------------------------ | ----------------- |
| Light: links and accent (Material green) | `#4caf50` on `#fff` (2.8:1)    | `#1b5e20` (7.9:1) |
| Dark: `.time-estimate`                   | `#6e7681` on `#161b22` (3.8:1) | `#8b949e` (5.6:1) |
| Dark: advanced badge                     | `#f85149` on its tint (4.35:1) | `#ff7b72` (5.8:1) |
| Dark: `.tutorial-card__step`             | `#484f58` on `#161b22` (2.1:1) | `#8b949e` (5.6:1) |
| Light: beginner badge                    | `#16a34a` on `#dcfce7` (3.0:1) | `#166534` (6.5:1) |
| Light: intermediate badge                | `#d97706` on `#fef3c7` (2.9:1) | `#92400e` (6.4:1) |
| Light: advanced badge                    | `#dc2626` on `#fee2e2` (4.0:1) | `#b91c1c` (5.3:1) |
| Light: event badge                       | `#2563eb` on `#dbeafe` (4.2:1) | `#1d4ed8` (5.5:1) |

## Deployment

- **clawbio.ai** (`.github/workflows/pages.yml`): called by `docs.yml`'s deploy job on a push to
  main once every gate passed, and daily (then only if main's head had a green "Docs site" run).
  It runs `npm run build` with `DOCS_BASE=/docs/` and live GitHub numbers, and deploys
  `site/.output` with GitHub Pages ("GitHub Actions" source). The redirect bundle is uploaded as
  the `docs-clawbio-ai-redirects` artifact.
- **Fork previews** (`.github/workflows/preview.yml`, run by hand on a branch, outside
  ClawBio/ClawBio): the same build with `DOCS_BASE=/<repo>/docs/` and `SITE_PREVIEW=1`, pushed to
  the fork's gh-pages, e.g. <https://marinated-tofu.github.io/ClawBio/>.

### Cutover

docs.clawbio.ai becomes a redirect to clawbio.ai/docs/: one `index.html` per old MkDocs URL
(meta refresh, `rel=canonical`, `location.replace`), a `404.html` that sends any other path to
the same path under clawbio.ai/docs/, `CNAME` (`docs.clawbio.ai`) and `.nojekyll`.

1. Merge this pull request.
2. In ClawBio/ClawBio, Settings -> Pages -> Source: **GitHub Actions** (if not already).
3. Copy `site/cutover/docs-repo-deploy.yml` over `ClawBio/docs/.github/workflows/deploy.yml`
   (replaces `mkdocs gh-deploy`). It checks out ClawBio/ClawBio, runs
   `node scripts/build.mts --only redirects` and publishes the bundle to ClawBio/docs's gh-pages.
4. Optionally archive ClawBio/docs.

Follow-up: point the "Docs" links of the root pages (`LandingPage.vue`, `SkillsPage.vue` and
`BenchmarksPage.vue` in `.vitepress/theme/home/`) at `/docs/`.
