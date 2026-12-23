# ClawBio docs site

The ClawBio documentation: a VitePress 2 site, written in TypeScript, served at
[clawbio.ai/docs/](https://clawbio.ai/docs/). It replaces docs.clawbio.ai (ClawBio/docs,
MkDocs Material). The site is this folder: a Markdown file's path is its address.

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

`npm run build` (`scripts/build.mts`) is the only build. It writes `docs/.output/`, the whole
deployable site, in this order:

```text
generate      .vitepress/scripts/generate.mts   one page per skill, from skills/*/SKILL.md
vitepress     every page: the root pages (home/) and the docs, then the redirects  -> .vitepress/dist
agent-files   robots.txt, agent-skills index    -> .vitepress/dist
redirects     docs.clawbio.ai redirect bundle   -> redirects-dist/
stage         the build, with the repository's img/ and CNAME  -> .output/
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
redirect such as `/join/slack/`; rotate the Slack invite there), and a unit test fails on a
root page the list leaves out. `pages.yml` uploads `.output/` to
GitHub Pages, and `docs.yml` runs every check on the same build.

## Where content comes from

| Page                                                             | Source                                                                                  |
| ---------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `/docs/<path>`                                                   | `docs/<path>.md`                                                                        |
| `/<path>/` (the landing page, benchmarks, events, releases)      | `docs/home/<path>/index.md`                                                             |
| `/docs/skills/<name>`                                            | `skills/<name>/SKILL.md`, its catalogue entry and `.vitepress/parts/skills/<name>.md`   |
| `/docs/contributing/`, the security, governance and maintainers' | the file of that name at the top of the repository, included with `<!--@include: -->`   |
| `/docs/presentations/`, `/docs/assets/` and other files          | `docs/public/`, served as they are                                                      |

To add a page, add a Markdown file here and a line to `.vitepress/nav.ts`: a unit test fails on a page
that is in no section, and on a line with no page. The Markdown here that is not on the site is listed
in `UNBUILT` (`.vitepress/one-site.ts`). A page that moves or goes gets a line in `redirects/docs.json`.

Links are written as they work on GitHub (`architecture.md`, `../skills/gwas-prs/SKILL.md`): one to a
file with a page here goes to that page, any other to the file on GitHub.

Only the skill pages are written by a script, `.vitepress/scripts/generate.mts`, before `dev` and
`build`. It also writes `facts.json`: `{{ facts.pythonMin }}` and `{{ facts.skillCount }}` can be used
in any page, code blocks included, and an unknown key fails the build.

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

- **clawbio.ai** (`.github/workflows/pages.yml`): every push to main, and daily. It runs
  `npm run build` with `DOCS_BASE=/docs/` and live GitHub numbers, and deploys `docs/.output` with
  GitHub Pages ("GitHub Actions" source). `docs.yml` runs the site's checks on pull requests. The
  redirect bundle is uploaded as the `docs-clawbio-ai-redirects` artifact.
- **Previews on a fork**: `DOCS_BASE=/<repo>/docs/ SITE_PREVIEW=1 npm run build`, then push
  `.output/` to the fork's gh-pages.

### Cutover

docs.clawbio.ai becomes a redirect to clawbio.ai/docs/: one `index.html` per old MkDocs URL
(meta refresh, `rel=canonical`, `location.replace`), a `404.html` that sends any other path to
the same path under clawbio.ai/docs/, `CNAME` (`docs.clawbio.ai`) and `.nojekyll`.

1. Merge this pull request.
2. In ClawBio/ClawBio, Settings -> Pages -> Source: **GitHub Actions** (if not already).
3. Copy `docs/cutover/docs-repo-deploy.yml` over `ClawBio/docs/.github/workflows/deploy.yml`
   (replaces `mkdocs gh-deploy`). It checks out ClawBio/ClawBio, runs
   `node scripts/build.mts --only redirects` and publishes the bundle to ClawBio/docs's gh-pages.
4. Optionally archive ClawBio/docs.
