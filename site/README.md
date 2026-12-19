# ClawBio docs site

The ClawBio documentation: a VitePress 2 site, written in TypeScript, served at
[clawbio.ai/docs/](https://clawbio.ai/docs/). It replaces docs.clawbio.ai (ClawBio/docs,
MkDocs Material) and renders every Markdown file in this repository.

## Commands

```sh
npm ci
npm run dev              # generate pages + dev server (http://localhost:5173/docs/)
npm run build            # generate + strict build (dead links, coverage and URL checks fail it)
npm run typecheck        # vue-tsc --noEmit, strict tsconfig
npm run build:redirects  # docs.clawbio.ai redirect bundle in redirects-dist/
DOCS_BASE=/ npm run build  # build for a root deploy instead of /docs/
```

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
| `.vitepress/generated/*.json`                                                                                           | facts (pyproject.toml, catalog.json), skill index, sidebars, leaderboard (benchmarks.html)              | no, generated |
| `public/`                                                                                                               | decks, slides, images and data from docs.clawbio.ai, served as files                                    | yes           |

`{{ facts.pythonMin }}`, `{{ facts.skillCount }}` and the other keys of
`generated/facts.json` can be used in any page, code blocks included; they are filled at
build time and an unknown key fails the build.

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
  `#3fb950`, blue `#58a6ff`) from the inline CSS of `index.html`, `skills.html` and
  `benchmarks.html`, and docs.clawbio.ai's `stylesheets/clawbio.css`. `styles.css` maps it onto
  VitePress: system font stack, 60px blurred nav, footer links and credit line, `.btn`-style
  buttons, hero, tutorial and section cards, difficulty badges, admonitions and tables. The
  catalog follows `skills.html`; the benchmarks page follows `benchmarks.html`. Dark is the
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

`.github/workflows/pages.yml` builds this site with base `/docs/` after `scripts/build_site.py`
and stages the Pages artifact as the repository root (unchanged clawbio.ai pages, minus the
`docs/` and `site/` sources) plus `site/.vitepress/dist` at `docs/`.

### docs.clawbio.ai cutover

docs.clawbio.ai becomes a redirect to clawbio.ai/docs/. `npm run build:redirects` (also
uploaded by pages.yml as the `docs-clawbio-ai-redirects` artifact) writes:

- one `index.html` per old MkDocs URL (meta refresh, `rel=canonical`, `location.replace`) to the matching page;
- `404.html`, which sends any other path (images, decks, data files) to the same path under clawbio.ai/docs/;
- `CNAME` (`docs.clawbio.ai`) and `.nojekyll`.

At cutover, replace ClawBio/docs's `deploy.yml` (`mkdocs gh-deploy --force`) with a job that
checks out ClawBio/ClawBio, runs `npm ci && npm run build:redirects` in `site/`, and publishes
`site/redirects-dist` to the gh-pages branch; then archive ClawBio/docs. Until then nothing
changes for docs.clawbio.ai. Follow-up: point the "Docs" links of the root pages
(`index.html`, `skills.html`, `benchmarks.html`) at `/docs/`.
