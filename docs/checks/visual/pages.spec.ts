import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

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

/**
 * The pictures were taken from the site as it was on 25 December 2026, with VitePress, so that moving it to
 * Astro could not change how it looks. These pages have changed since, on purpose: theirs are of this site.
 */
const CHANGED: Readonly<Record<string, string>> = {
  home: 'the cards under "Explore" are three in a row where four broke their words',
  skill: 'the counts and the guide of PharmGx Reporter are corrected',
  sidebar: 'the design system is one page, "Branding and design"',
  'root-landing': 'the homepage has fewer sections, and the test results on its first screen',
  'root-events': 'no empty band above the footer, and the first photo is a smaller file',
}

/** The parts that show only once they are opened, each on a page that has it. */
const opened = {
  menu: [`${base}usage`, '.VPNavBarHamburger'],
  'root-menu': [rootBase, '.VPNavBarHamburger'],
  sidebar: [`${base}usage`, '.VPLocalNav .menu'],
  outline: [`${base}usage`, '.VPLocalNavOutlineDropdown button'],
  search: [`${base}usage`, '.VPNavBarSearchButton'],
} as const

async function open(page: Page, name: string, path: string): Promise<void> {
  if (name in CHANGED) {
    test.info().annotations.push({ type: 'changed since 25 December 2026', description: CHANGED[name] ?? '' })
  }
  await page.goto(path, { waitUntil: 'networkidle' })
  await page.evaluate(async () => {
    await document.fonts.ready
  })
}

/** Two of the six show whole pages: with all of them the pictures would weigh 40 MB. */
const isFull = (project: string): boolean => /^(?:phone|desktop)-dark$/u.test(project)

const all = [
  ...Object.entries({ ...pages, ...rootPages }).map(([name, path]) => [name, path, false] as const),
  ...Object.entries(decks).map(([name, path]) => [name, path, true] as const),
]
for (const [name, path, isDeck] of all) {
  test(name, async ({ page }, testInfo) => {
    test.skip(isDeck && testInfo.project.use.colorScheme !== 'dark', 'the slide decks are dark only')

    await open(page, name, path)

    await expect(page).toHaveScreenshot(`${name}.png`, { fullPage: !isDeck && isFull(testInfo.project.name) })
  })
}
for (const [name, [path, button]] of Object.entries(opened)) {
  test(`${name}, open`, async ({ page, isMobile }) => {
    test.skip(!isMobile && name !== 'search', 'a wider window has no such button')

    await open(page, name, path)
    await page.locator(button).click()

    await expect(page).toHaveScreenshot(`open-${name}.png`, { fullPage: false })
  })
}
