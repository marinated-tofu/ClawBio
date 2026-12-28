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
  logo: '.VPNavBarTitle a',
  search: '.VPNavBarSearch button',
  menu: '.VPNavBarMenu a',
  appearance: '.VPNavBarAppearance button',
  github: '.VPNavBar .cb-stars',
  burger: '.VPNavBarHamburger',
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

/** Every element of the page, without its position in it and what is only the visitor's. */
function looks(): string[] {
  return Array.from(document.querySelectorAll('#app *'), (el) =>
    [
      el.tagName,
      ...[...el.classList].filter((name) => name !== 'top').toSorted((a, b) => a.localeCompare(b)),
      el.getAttribute('aria-current') ?? '',
      getComputedStyle(el).backgroundColor,
      getComputedStyle(el, '::before').width,
    ].join(' '),
  )
}

for (const width of [1440, 390]) {
  test(`a page looks the same after a click on a link to it at ${width} px`, async ({ browser, page }) => {
    const context = await browser.newContext({ viewport: { width, height: 800 }, reducedMotion: 'reduce' })
    const direct = await context.newPage()
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await page.setViewportSize({ width, height: 800 })
    await page.goto(ROOT)
    for (const path of [DOCS, `${ROOT}events/`, `${DOCS}skills/`, ROOT, `${DOCS}usage`, `${ROOT}benchmarks/`]) {
      await settle(page)
      await page.evaluate((href) => {
        document
          .querySelector('main')
          ?.prepend(Object.assign(document.createElement('a'), { href, textContent: 'Next', id: 'link-to-next' }))
      }, path)
      await page.locator('#link-to-next').click()

      await expect(page.locator('#link-to-next')).toHaveCount(0)

      await page.mouse.move(0, 0)
      await settle(page)
      await direct.goto(path)
      await settle(direct)

      expect(await page.evaluate(looks), path).toStrictEqual(await direct.evaluate(looks))
    }
    await context.close()
  })
}
