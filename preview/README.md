# ClawBio site preview

One page to browse the redesigned ClawBio site: the new home page, the docs, the skills catalog, the design system, the Figma pages, the logo, the landing header options, the case study and the earlier studies.

## See it

```bash
python3 -m http.server -d preview
```

Then open http://localhost:8000. There is nothing to build.

## Put it on the live site

```bash
sh preview/tools/publish-pages.sh
```

This adds the home page, docs and skills to the `gh-pages` branch as `preview/`. The "All designs" menu, the Figma pictures and the study links stay out of the live site. It opens at https://marinated-tofu.github.io/ClawBio/preview/. Everything else on the site stays as it is. Put `FRONT=1` before the command to make the first page of the site open the preview too. If the docs are published again and replace that branch, run it once more.

## Change it

| To change | Edit |
| --- | --- |
| Which sections appear | `views.js` |
| The navigation bar and search on every page | `nav/`. Run `node tools/search-index.js` after changing docs pages or skills |
| The home page | `home/` |
| The contributor herd and commit race | `home/people.js`, `home/people.css`. Run `tools/people.sh` to refresh the commit counts |
| The skills catalog | `skills/` |
| The docs and the design system pages | `design-system/` |
| The Benchmarks, Events and Community pages | Made from the `gh-pages` branch by `tools/docs-from-site.js` |
| The logo files | `logo/` |
| The Figma pictures and page list | `figma/img/`, `figma/frames.json` |
| The frame around everything | `index.html`, `preview.css`, `preview.js` |

The landing header options, case study and studies are claude.ai artifacts. They show live inside claude.ai and as links anywhere else.

`tools/pack.js` joins the many small files into fewer, for hosts with a file limit.
