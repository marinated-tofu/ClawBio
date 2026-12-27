import { expect, test } from '@playwright/test'

const rootBase = (process.env['SITE_BASE'] ?? '/').replace(/\/?$/u, '/')
const base = `${rootBase}docs/`
const pages = {
  home: base,
  catalog: `${base}skills/`,
  skill: `${base}skills/pharmgx-reporter`,
  guide: `${base}usage`,
  'related-projects': `${base}community/related-projects`,
}
const rootPages = {
  'root-landing': rootBase,
  'root-benchmarks': `${rootBase}benchmarks/`,
  'root-events': `${rootBase}events/`,
  'root-definitions': `${rootBase}definitions/`,
  'root-release-v0.7.0': `${rootBase}releases/v0.7.0/`,
}
const decks = {
  'root-workshop-slides': `${rootBase}workshop-slides/`,
  'root-workshop-gwas-slides': `${rootBase}workshop-gwas-slides/`,
}

const FONTS = `*:not(pre, code, pre *, code *) { font-family: 'DejaVu Sans', 'Noto Color Emoji', sans-serif !important; }
  pre, code, pre *, code * { font-family: 'DejaVu Sans Mono', monospace !important; }`

test.beforeEach(async ({ context, baseURL }, testInfo) => {
  const scheme = testInfo.project.use.colorScheme ?? 'light'
  await context.addInitScript((s) => {
    localStorage.setItem('theme', s)
  }, scheme)
  await context.addInitScript((css) => {
    const sheet = new CSSStyleSheet()
    sheet.replaceSync(css)
    document.adoptedStyleSheets = [sheet]
  }, FONTS)
  await context.route(
    (u) => u.origin !== new URL(baseURL ?? '').origin,
    async (r) => {
      await r.abort()
    },
  )
})

const all = [
  ...Object.entries(pages).map(([name, path]) => [name, path, false] as const),
  ...Object.entries(rootPages).map(([name, path]) => [name, path, false] as const),
  ...Object.entries(decks).map(([name, path]) => [name, path, true] as const),
]
for (const [name, path, darkOnly] of all) {
  test(name, async ({ page }, testInfo) => {
    test.skip(darkOnly && testInfo.project.use.colorScheme !== 'dark', 'the slide decks are dark only')

    await page.goto(path, { waitUntil: 'load' })
    await page.evaluate(async () => {
      await document.fonts.ready
    })

    await expect(page).toHaveScreenshot(`${name}.png`, { fullPage: false })
  })
}
