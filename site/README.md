# ClawBio docs site

VitePress 2 site for ClawBio, structured like the VoidZero project docs (Vite, Vitest,
Rolldown, Oxc): a custom theme extending the VitePress default theme, Tailwind CSS v4,
local search, `llms.txt` generation and reference pages generated from source.

## Commands

```sh
npm ci
npm run dev        # generate pages + dev server
npm run lint       # oxlint, eslint (vue + vuejs-accessibility), stylelint, prettier, markdownlint
npm run build      # strict build: dead links fail the build
npm run test:a11y  # axe-core (WCAG 2.2 A/AA) on built pages, light + dark
```

Set `CHROMIUM_PATH` to use a preinstalled Chromium for `test:a11y`; otherwise run
`npx playwright-core install chromium` once.

## Where content comes from

| Path                                                    | Source                                                         | Committed?    |
| ------------------------------------------------------- | -------------------------------------------------------------- | ------------- |
| `index.md`, `*/index.md`                                | hand-written                                                   | yes           |
| `skills/<name>.md`                                      | `skills/<name>/SKILL.md` + `skills/catalog.json`               | no, generated |
| `guide/concepts`, `guide/how-to`, `guide/usage.md`, ... | `docs/*.md`                                                    | no, generated |
| `community/*.md`                                        | root `CONTRIBUTING.md`, `GOVERNANCE.md`, ...                   | no, generated |
| `.vitepress/generated/*.json`                           | facts (skill counts, Python version), skill index, leaderboard | no, generated |

`.vitepress/scripts/generate-skills.mjs` runs before `dev`, `build` and `lint`. It
rewrites repo-relative links to site routes or GitHub URLs and escapes placeholder
tags such as `<output_dir>` so arbitrary `SKILL.md` content compiles. Edit the
sources, not the generated pages.

## Switching GitHub Pages to this site

Pages currently serves the repository root (`.github/workflows/pages.yml`). To serve
this site instead, change that workflow's build job to:

```yaml
- uses: actions/setup-node@v4
  with: { node-version: 22, cache: npm, cache-dependency-path: site/package-lock.json }
- run: npm ci && npm run build
  working-directory: site
- uses: actions/upload-pages-artifact@v5
  with: { path: site/.vitepress/dist }
```

Keep the `CNAME` (copy it to `site/public/CNAME`). To serve it under a sub-path
instead (for example `/docs/`), build with `DOCS_BASE=/docs/ npm run build`.
