# ClawBio docs site

This folder holds the source of [clawbio.ai](https://clawbio.ai), the website of ClawBio. ClawBio is an open-source
library of bioinformatics "skills": instructions and Python code that let an AI agent run a genomics analysis on your
own computer. The [README of the repository](../README.md) introduces the project itself. This one is for people who
want to change the website: fix a sentence, add a page, or work on its design or code.

The website has the home page, the documentation (under `/docs/`), a page for every skill, and pages for events,
benchmarks and the community. Most of it is written in Markdown. [Astro](https://astro.build), a website builder, turns
the Markdown into plain HTML pages.

## See the site on your computer

You need [Git](https://git-scm.com) and [Node.js](https://nodejs.org) 22.18 or newer, which includes the `npm` command.
In a terminal:

```sh
git clone https://github.com/ClawBio/ClawBio.git
cd ClawBio/docs
npm ci          # downloads the tools that the site uses
npm run dev     # starts the site on your computer
```

Open <http://localhost:4321>. When you save a file, the page in the browser changes with it. Stop the server with
<kbd>Ctrl</kbd>+<kbd>C</kbd>. The search box only finds pages in a finished build (see "Build the whole site").

All commands on this page run in the `docs` folder.

`npm ci` also sets up a Git hook: when you commit, it checks the format and the code of the site files you changed.

## Change or add a page

Find the file behind the address of the page:

| Address on clawbio.ai                                       | File to edit                                                                                 |
| ----------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `/docs/usage` (and other pages under `/docs/`)              | `docs/usage.md`: the path is the same as the address. Some files end in `.mdx`               |
| `/` (the home page), `/benchmarks/`, `/events/`             | `docs/home/index.mdx`, `docs/home/benchmarks/index.mdx`, `docs/home/events/index.mdx`        |
| `/docs/skills/<name>`                                       | `skills/<name>/SKILL.md`, and the guide in `docs/src/parts/skills/<name>.md` if it has one   |
| `/docs/contributing/`, the security and governance pages    | `CONTRIBUTING.md`, `SECURITY.md`, `GOVERNANCE.md` and `MAINTAINERS.md`, next to `docs/`      |
| `/docs/assets/…`, `/docs/presentations/…`                   | the file in `docs/public/docs/`, which is published as it is                                 |

An `.mdx` file is Markdown that can also hold components, such as a chart, or a number that is read when the site is
built, such as the count of skills.

**To add a page**, create a Markdown file here that starts with a heading, for example `my-page.md`:

```md
---
description: One sentence for search engines, of 20 to 200 characters.
---

# My page

The text of the page.
```

Then add its address, `/docs/my-page`, to the menu in `src/nav.ts`. The tests fail if a page is in no menu, and the
build stops if the menu names a page that does not exist. The part between the `---` marks is optional. `src/front-matter.ts` lists what
can be in it.

**To move or remove a page**, add its old address to `redirects/docs.json`, so that old links still work.

**To link to another page**, write the path of its file, as you would for GitHub: `architecture.md` or
`../skills/gwas-prs/SKILL.md`. The build turns it into the address of the page, or into a link to GitHub if the site has
no page for that file.

**To show a short silent video**, write it as an image, `![What it shows](/docs/assets/clip.mp4)`, and put a still
picture with the same name, ending in `.webp`, beside it.

**To change the invitation link of the Slack chat**, edit the `/join/slack/` line in `redirects/content.json`.

A few Markdown files here are notes for the people who work on the site, and are not published, like this one. `PAGES`
in `src/site.ts` lists them.

## Check your change

The browser tests need a copy of Chromium. Download it once:

```sh
npx playwright install chromium
```

| Command               | What it does                                                                                            |
| --------------------- | ------------------------------------------------------------------------------------------------------- |
| `npm run format`      | Puts your files in the standard format                                                                  |
| `npm run verify`      | Checks the format, spelling, code and types, and runs the unit tests. Run it before each pull request   |
| `npm run build:quick` | Builds the whole site, without the browser tests                                                        |
| `npm run preview`     | Serves the site that you built, at <http://127.0.0.1:4173>                                              |
| `npm run build`       | Builds the site, then runs the accessibility and browser tests on it                                    |
| `npm run check-all`   | Runs every check there is, on a new build                                                               |

[SITE-RULES.md](SITE-RULES.md) lists the rules of the site and the check behind each one. GitHub runs the checks again
on every pull request.

## Where things are

| Folder or file              | What is in it                                                                              |
| --------------------------- | ------------------------------------------------------------------------------------------ |
| `*.md`, `*.mdx` and folders | The documentation: `tutorials/`, `reference/`, `community/`, `deployment/` and others      |
| `home/`                     | The pages outside `/docs/`: the home page, benchmarks, events, releases and slides         |
| `public/`                   | Images, videos and other files that are published as they are                              |
| `redirects/`                | Old addresses, and where each one leads now                                                |
| `src/nav.ts`                | The menus                                                                                  |
| `src/components/`           | The building blocks of the pages                                                           |
| `src/theme/`                | The look of the site: VitePress' default theme, and the changes made to it                 |
| `src/layouts/`              | The frame around every page: its head, the search box and the parts added to the theme     |
| `src/styles/`               | The styles on top of the theme. `tokens.css` holds every colour, size and space            |
| `src/scripts/`              | The code that runs the menus, the search and the tabs in the browser                       |
| `src/data/`                 | The code that reads the skills, the GitHub numbers and the events                          |
| `tests/`, `checks/`         | Unit tests, and the checks that run on the built site                                      |

## Work on the design

A part of a page that never changes is an Astro component (`.astro`), which becomes plain HTML. A part that reacts to
the reader, such as a list with filters, is a [Vue](https://vuejs.org) component (`.vue`). Its code is loaded only on
the pages that use it.

The site is dark by default and has a light theme. The page
[Branding and design](contributing/design-guidelines.mdx) shows the colours, the spacing and the components.

### The theme

The top bar, the sidebar, the phone menus, the list of headings beside a page and the style of the text are those of the
default theme of [VitePress](https://vitepress.dev). VitePress is another website builder, which made this site before
Astro did. Astro takes the theme's own Vue components and styles from the `vitepress` package, so there is no copy of
them here. The theme is under the MIT licence of the VitePress project. The site publishes that licence as
`/vitepress-license.txt`.

- `src/theme/frame.ts` draws the theme's layout around a page. This happens in the build: none of the theme's
  JavaScript goes to the browser. The scripts in `src/scripts/` open and close its menus.
- `src/theme/site.ts` holds the theme's settings: the menus, the footer and the links in the top bar.
- `src/theme/vitepress.ts` lists what is changed in the theme's components, mostly for screen readers and the keyboard.
  Each change names an exact piece of their source. If a new version of VitePress changes that piece, the build stops
  and says which one, so that somebody can look at it.
- `src/styles/site.css` holds the site's own styles, which come after the theme's.

`npm run test:visual` compares pages with saved pictures, on a phone and on two sizes of computer screen. The pictures
are in `checks/visual/__screenshots__/`, and most were taken from the site as it was before the move to Astro. The top
of `checks/visual/pages.spec.ts` names the pages that have changed since, and why. When you change how a page looks on
purpose, add `-- --update-snapshots` to the command to save new pictures, and look at them before you commit.

### Colours, sizes and spaces

Each colour, size and space has a name, called a design token, such as `--cb-accent` for the green of the links. They
are all in `src/styles/tokens.css`, the only file where a colour may be written as a value. Everywhere else, use the
name: `color: var(--cb-accent)`.

The file has three parts: the palette (each colour once), the scales (spaces, font sizes, corners, animation times) and
the roles (what a colour is for, such as the background or a warning, in each theme). `npm run verify` stops at a value
that is written by hand, at a name that does not exist, and at one that is never used.

### Accessibility

Everyone should be able to use the site, with a screen reader, with only a keyboard, or with colour blindness. It
follows WCAG, the international standard for this, at level AA, and at the stricter level AAA wherever the test tools
have a rule for it. The tests look at every page in both themes, on a phone and on a desktop:

- `npm run test:a11y` checks every page with axe, a tool that finds accessibility mistakes.
- `npm run test:a11y-visual` does the same with IBM's tool, and draws each mistake on a picture of the page.
- `npm run test:contrast` measures whether text and focus outlines stand out enough from their background.
- `npm run test:cvd` checks the colours as people with colour blindness see them.

They read the site that you built last, so run `npm run build:quick` first. There is no list of exceptions: every
finding has to be fixed. To test only some pages, set `A11Y_ONLY` to a part of their address, for example
`A11Y_ONLY=usage npm run test:a11y`.

## Build the whole site

`npm run build` writes the finished site to the folder `.output/`. In order, it:

1. builds every page with Astro, and with them the site map for search engines, `llms.txt` (a list of the pages for AI
   tools) and a small page at each old address that sends the reader to the new one;
2. builds the search with [Pagefind](https://pagefind.app);
3. writes the redirects for docs.clawbio.ai to `redirects-dist/` (see "The old documentation site");
4. runs the accessibility and browser tests, and fails if one of them fails.

You can change the build with these environment variables:

| Variable                | What it does                                                                                                  |
| ----------------------- | ------------------------------------------------------------------------------------------------------------- |
| `SITE_BASE=/folder/`    | Builds a site that is served from a folder instead of from the top of a domain                                |
| `SITE_LIVE_NUMBERS=0`   | Uses the numbers saved in `src/data/github-stats.json` (stars, forks) and does not ask GitHub for new ones    |
| `LUMA_API_KEY=<key>`    | Reads the events from the ClawBio calendar on [Luma](https://luma.com/clawbio), an events website             |

Without `LUMA_API_KEY`, the Events page shows the events saved in `src/data/luma-events.json`. A key needs a paid Luma
Plus plan, and is made in the settings of the calendar, under Developer. To use it on clawbio.ai, save it in the GitHub
repository as a secret with the name `LUMA_API_KEY`.

## How the site goes online

GitHub Actions, which runs jobs for a repository on GitHub's computers, does this by itself. The jobs are in
`.github/workflows/`, at the top of the repository:

- `pages.yml` builds the site and publishes it on clawbio.ai with GitHub Pages, after each change to the `main` branch
  and once a day. If a test fails, the site that is online stays as it is.
- `docs.yml` runs the checks on each pull request.

To show a change to others before it is merged, publish it from your own copy (fork) of the repository. Build with the
name of your fork as the folder, `SITE_BASE=/ClawBio/ npm run build:quick`, put the contents of `.output/` on a branch
called `gh-pages`, and choose that branch in the fork's Settings, under Pages.

### The old documentation site

The documentation used to be a separate site, docs.clawbio.ai, in the repository
[ClawBio/docs](https://github.com/ClawBio/docs). This site replaces it. The build makes a page for each old address that
sends the reader to the same page on clawbio.ai. A maintainer of both repositories turns this on once:

1. Check that this site is online at [clawbio.ai/docs/](https://clawbio.ai/docs/). In the settings of ClawBio/ClawBio,
   under Pages, the source must be "GitHub Actions".
2. Copy `cutover/docs-repo-deploy.yml` from this folder over `.github/workflows/deploy.yml` in ClawBio/docs. From then
   on, that repository publishes only the redirects.
3. Archive ClawBio/docs, if nothing else needs it.
