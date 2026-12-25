# ClawBio docs site

The ClawBio documentation: an Astro site, written in TypeScript, served at
[clawbio.ai/docs/](https://clawbio.ai/docs/). It replaces docs.clawbio.ai (ClawBio/docs,
MkDocs Material). The site is this folder: a Markdown file's path is its address.

## Commands

```sh
npm ci
npm run dev              # dev server (http://localhost:4321/docs/)
npm run build            # the whole site, accessibility tests included: see "One build" below
npm run build:quick      # the same without the accessibility tests (under a minute)
npm run verify           # the static gates in parallel: format, lint, design tokens, typecheck, tests
npm run check-all        # every gate: the static ones, the build, then the browser and output gates
```

## One build

`npm run build` writes `docs/.output/`, the whole deployable site:

1. `astro build`: every page (`src/pages/`), the root pages (`home/`) and the docs; the sitemap, `llms.txt` and the
   agent skills index; and a page at each old address that sends its reader on (`redirects/`).
2. `pagefind`: the search index.
3. `scripts/redirects.mts`: the docs.clawbio.ai redirect bundle, in `redirects-dist/`.
4. Every axe rule (WCAG 2.2, AAA included) and the end-to-end tests, in light and in dark. A failure stops the build.

`SITE_BASE=/<folder>/` builds a site that is served from a folder. `SITE_LIVE_NUMBERS=0` makes the root pages use the
committed GitHub numbers (`src/data/github-stats.json`) instead of the GitHub API, for reproducible audits.
`LUMA_API_KEY` makes the Events page read its events from the ClawBio calendar on Luma. Without it the
page uses the sample in `src/data/luma-events.json`, which has the format of Luma's answer. To turn
it on for the deployed site, create a key in Luma (the calendar's Settings, Developer; it needs Luma Plus)
and save it as the repository secret `LUMA_API_KEY`; `pages.yml` passes it to the build, every day and on
each push to main.
The Slack invite is the `/join/slack/` line of `redirects/content.json`: rotate it there.

## Where content comes from

| Page                                                             | Source                                                                                  |
| ---------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `/docs/<path>`                                                   | `docs/<path>.md` or `.mdx`                                                              |
| `/<path>/` (the landing page, benchmarks, events, releases)      | `docs/home/<path>/index.mdx`                                                            |
| `/docs/skills/<name>`                                            | `skills/<name>/SKILL.md`, its catalogue entry and `src/parts/skills/<name>.md`          |
| `/docs/contributing/`, the security, governance and maintainers' | the file of that name at the top of the repository, imported by the page here           |
| `/docs/presentations/`, `/docs/assets/` and other files          | `docs/public/`, served as they are                                                      |

To add a page, add a Markdown file here and a line to `src/nav.ts`: the unit tests fail on a page that is in no
section, and the build stops at a line with no page. Its front matter is checked against `src/front-matter.ts`. The Markdown here
that is not on the site is left out by `PAGES` in `src/site.ts`. A page that moves or goes gets a line in
`redirects/docs.json`.

Links are written as they work on GitHub (`architecture.md`, `../skills/gwas-prs/SKILL.md`): one to a
file with a page here goes to that page, any other to the file on GitHub (`src/markdown/links.ts`).

A page with a component, or with a number that changes (the skills, the stars), is an `.mdx` file that imports it.

## Look

Astro's own parts: a layout (`src/layouts/`), components (`src/components/`) and plain CSS (`src/styles/`). What does
not react to the reader is an `.astro` component, in the page as HTML. What does is a Vue component, whose code loads
only on the pages, and at the moment, that need it; `src/scripts/` works the menus, the search and the tabs. Dark is
the default; light is black on white with one green.

The design system's own pages are in `design-system/`: the colours, the spacing and the corners they
show are read from `tokens.css` at build time (`src/data/design-tokens.ts`),
and a page that names a token `tokens.css` does not have fails the build.

A short silent clip is written as an image, `![What it shows](/docs/assets/clip.mp4)`, with a `.webp` poster of the
same name beside it.

### Design tokens

`src/styles/tokens.css` holds every raw value, in three layers: a palette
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
  `src/styles/tokens.css` is the only file with raw colours.

### Accessibility

The site is held to WCAG 2.2 AA, and to every AAA rule the checkers have, in light and in dark, on a phone
and on a desktop. `npm run build` stops when a page or an end-to-end test fails.

- `npm run test:a11y` runs every rule axe has on every page, and `npm run test:a11y-visual` does the same with
  IBM's checker and draws each finding on a picture of the page.
- `npm run test:contrast` measures the text and the focus rings of the painted pages, and `npm run test:cvd`
  the colour roles (7:1 for text, as in AAA), also as seen with colour blindness.

None has a list of exceptions: a suggestion fails like a violation, and what a checker asks a person to look at
is tested on that very element (`checks/a11y-verify.ts`). While fixing one page, set
`A11Y_ONLY=<regular expression>`.

## Deployment

- **clawbio.ai** (`.github/workflows/pages.yml`): every push to main, and daily. It runs
  `npm run build` with live GitHub numbers, and deploys `docs/.output` with
  GitHub Pages ("GitHub Actions" source). `docs.yml` runs the site's checks on pull requests. The
  redirect bundle is uploaded as the `docs-clawbio-ai-redirects` artifact.
- **Previews on a fork**: `SITE_BASE=/<repo>/ npm run build:quick`, then push
  `.output/` to the fork's gh-pages.

### Cutover

docs.clawbio.ai becomes a redirect to clawbio.ai/docs/: one `index.html` per old MkDocs URL
(meta refresh, `rel=canonical`, `location.replace`), a `404.html` that sends any other path to
the same path under clawbio.ai/docs/, `CNAME` (`docs.clawbio.ai`) and `.nojekyll`.

1. Merge this pull request.
2. In ClawBio/ClawBio, Settings -> Pages -> Source: **GitHub Actions** (if not already).
3. Copy `docs/cutover/docs-repo-deploy.yml` over `ClawBio/docs/.github/workflows/deploy.yml`
   (replaces `mkdocs gh-deploy`). It checks out ClawBio/ClawBio, runs
   `node scripts/redirects.mts` and publishes the bundle to ClawBio/docs's gh-pages.
4. Optionally archive ClawBio/docs.
