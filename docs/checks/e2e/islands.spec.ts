import { expect, test } from '@playwright/test'
import { DOCS, ROOT, settle } from './helpers.ts'

/** Pages with every component that Astro wraps in an element of its own, an "island". */
const PAGES = [
  ROOT,
  `${ROOT}events/`,
  `${ROOT}benchmarks/`,
  `${ROOT}workshop-slides/`,
  DOCS,
  `${DOCS}community/`,
  `${DOCS}community/contributors`,
  `${DOCS}skills/`,
  `${DOCS}skills/pharmgx-reporter`,
]

/** Takes the islands out of the page and names each style that this changes. */
function unwrap(): string[] {
  const elements = [...document.querySelectorAll('body *')].filter(
    (el) => el.matches(':has(> astro-island) *') && !/^(?:ASTRO-|SCRIPT|STYLE|TEMPLATE)/u.test(el.tagName),
  )
  // The browser gives these in pixels, which can differ by a rounding.
  const names = [...getComputedStyle(document.body)].filter((name) => !/^(?:--|grid-template|.*-origin$)/u.test(name))
  const styles = (): string[][] =>
    elements.flatMap((el) =>
      ['', '::before', '::after'].map((part) => {
        const style = getComputedStyle(el, part)
        return names.map((name) => style.getPropertyValue(name))
      }),
    )
  const before = styles()
  for (const wrapper of document.querySelectorAll('astro-island, astro-slot, astro-static-slot')) {
    wrapper.replaceWith(
      ...[...wrapper.childNodes].filter((node) => !/^(?:SCRIPT|STYLE|TEMPLATE)$/u.test(node.nodeName)),
    )
  }
  const after = styles()
  return before.flatMap((values, i) =>
    names.flatMap((name, k) =>
      values[k] === after[i]?.[k]
        ? []
        : [
            `${elements[Math.floor(i / 3)]?.outerHTML.slice(0, 80) ?? ''} ${name}: ${String(values[k])}, not ${String(after[i]?.[k])}`,
          ],
    ),
  )
}

for (const width of [390, 1280]) {
  test.describe(`components at ${String(width)} px`, () => {
    test.use({ viewport: { width, height: 844 }, contextOptions: { reducedMotion: 'reduce' } })

    for (const path of PAGES) {
      test(`${path} looks as if Astro put nothing around them`, async ({ page }) => {
        await page.goto(path)
        await settle(page)

        expect(await page.evaluate(unwrap)).toStrictEqual([])
      })
    }
  })
}

test('the text of a story goes out of sight behind its picture on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(ROOT)
  const colours = await page
    .locator('.cb-section .stage')
    .evaluateAll((stages) =>
      stages.map((stage) =>
        [stage, stage.closest('.cb-section') ?? stage].map((el) => getComputedStyle(el).backgroundColor),
      ),
    )

  expect(colours).toHaveLength(2)

  for (const [picture, section] of colours) {
    expect(picture).toBe(section)
  }
})
