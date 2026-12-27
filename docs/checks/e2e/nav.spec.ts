import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { DOCS, ROOT, settle } from './helpers.ts'

const PAGES = [
  ROOT,
  DOCS,
  `${DOCS}usage`,
  `${DOCS}skills/pharmgx-reporter`,
  `${ROOT}benchmarks/`,
  `${ROOT}events/`,
  `${ROOT}marketplace/`,
  `${ROOT}workshop-slides/`,
  `${ROOT}no-such-page`,
]

const PARTS = {
  logo: '.top .logo',
  search: '.top .search',
  menu: '.top nav a',
  appearance: '.top .theme',
  github: '.top .stars',
  burger: '.top .burger',
}

async function bar(page: Page): Promise<string[]> {
  const boxes: string[] = []
  for (const [name, selector] of Object.entries(PARTS)) {
    const found = await page.locator(selector).evaluateAll((els) =>
      els
        .filter((el) => el.getClientRects().length > 0)
        .map((el) => {
          const r = el.getBoundingClientRect()
          return `${Math.round(r.x)},${Math.round(r.y)} ${Math.round(r.width)}x${Math.round(r.height)} ${el.textContent.trim()}`
        }),
    )
    boxes.push(...found.map((box) => `${name} ${box}`))
  }
  return boxes
}

for (const width of [1280, 390]) {
  test(`the top bar is the same on every kind of page at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 })
    const bars: Record<string, string[]> = {}
    for (const path of PAGES) {
      await page.goto(path)
      await settle(page)
      bars[path] = await bar(page)
    }
    const landing = bars[ROOT] ?? []

    expect(landing.length).toBeGreaterThan(2)
    expect(bars).toStrictEqual(Object.fromEntries(PAGES.map((path) => [path, landing])))
  })
}
