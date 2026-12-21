# ClawBio site preview

One page to browse the redesigned ClawBio site: the new home page, the docs site, the skills catalog, the design system, the Figma pages, the logo, the landing header options, the case study and the earlier studies.

## See it

```bash
preview/tools/build.sh
python3 -m http.server -d preview/dist
```

Then open http://localhost:8000. The build needs Node, npm and git. It takes the docs site from the `gh-pages` branch, so the docs are always the last published build.

## Change it

| To change | Edit |
| --- | --- |
| Which sections appear | `views.js` |
| The home page | `home/` |
| The skills catalog | `skills/` |
| The design system docs | `design-system/` |
| The logo files | `logo/` |
| The Figma pictures and page list | `figma/img/`, `figma/frames.json` |
| The frame around everything | `index.html`, `preview.css`, `preview.js` |

The landing header options, case study and studies are claude.ai artifacts. They show live inside claude.ai and as links anywhere else.

`tools/pack.js` joins the many small files into fewer, for hosts with a file limit.
