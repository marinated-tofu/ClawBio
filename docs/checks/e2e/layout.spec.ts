import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { DOCS, ROOT, overflows, settle } from './helpers.ts'

const SINK = `${DOCS}reference/kitchen-sink`
const EVERY_WIDTH = [SINK, DOCS, ROOT]
const STEPPED = [
  `${DOCS}skills/`,
  `${DOCS}benchmarks/`,
  `${DOCS}tutorials/setup`,
  `${ROOT}benchmarks/`,
  `${ROOT}events/`,
]
const REFLOW = [...EVERY_WIDTH, ...STEPPED, `${DOCS}community/contributors`, `${ROOT}definitions/`]

async function sweep(page: Page, step: number): Promise<number[]> {
  const bad: number[] = []
  for (let width = 320; width <= 1440; width += step) {
    await page.setViewportSize({ width, height: 800 })
    if (await overflows(page)) {
      bad.push(width)
    }
  }
  return bad
}

test.describe('no sideways scroll from 320 to 1440 px', () => {
  test.describe.configure({ timeout: 180_000 })

  for (const path of EVERY_WIDTH) {
    test(`${path} at every width`, async ({ page }) => {
      await page.goto(path)
      await settle(page)

      expect(await sweep(page, 1)).toStrictEqual([])
    })
  }
  for (const path of STEPPED) {
    test(`${path} every 16 px`, async ({ page }) => {
      await page.goto(path)
      await settle(page)

      expect(await sweep(page, 16)).toStrictEqual([])
    })
  }
})

test.describe('reflow at 200% and 400% zoom', () => {
  for (const path of REFLOW) {
    test(path, async ({ page }) => {
      await page.goto(path)
      await settle(page)
      await page.setViewportSize({ width: 320, height: 640 })

      expect(await overflows(page), '400% zoom (320 CSS px)').toBe(false)

      await page.setViewportSize({ width: 640, height: 800 })

      expect(await overflows(page), '200% zoom (640 CSS px)').toBe(false)
    })
  }
})

test.describe('reduced motion', () => {
  test.use({ reducedMotion: 'reduce' })

  for (const path of [DOCS, SINK, ROOT, `${ROOT}benchmarks/`, `${ROOT}events/`]) {
    test(`${path}: no animation runs and scrolling is not smooth`, async ({ page }) => {
      await page.goto(path)
      await settle(page)
      await page.waitForTimeout(600)
      const running = await page.evaluate(() =>
        document
          .getAnimations()
          .filter((a) => a.playState === 'running')
          .map((a) => {
            const target = a.effect instanceof KeyframeEffect ? a.effect.target : null
            return `${a.constructor.name} on ${target?.className.toString() ?? '?'}`
          }),
      )
      const smooth = await page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior)

      expect(running).toStrictEqual([])
      expect(smooth).not.toBe('smooth')
    })
  }
})

test.describe('forced colors (high contrast)', () => {
  test.use({ forcedColors: 'active' })

  for (const path of [DOCS, SINK, ROOT, `${DOCS}skills/`]) {
    test(`${path}: focus ring still shows; screenshot for review`, async ({ page }, testInfo) => {
      await page.goto(path)
      await settle(page)
      await page.keyboard.press('Tab')
      await page.keyboard.press('Tab')
      const ring = await page.evaluate(() => {
        const el = document.activeElement
        if (!el || el === document.body) {
          return 'no focus'
        }
        const s = getComputedStyle(el)
        return s.outlineStyle === 'none' || s.outlineWidth === '0px' ? 'none' : 'outline'
      })

      expect(ring).toBe('outline')

      await testInfo.attach(`forced-colors ${path}`, {
        body: await page.screenshot({ fullPage: false }),
        contentType: 'image/png',
      })
    })
  }
})

test.describe('bars at the top', () => {
  for (const zoom of [100, 110, 150]) {
    test(`meet without a gap at ${String(zoom)}% zoom`, async ({ browser }) => {
      const page = await browser.newPage({ viewport: { width: 1100, height: 700 }, deviceScaleFactor: zoom / 100 })
      await page.goto(`${DOCS}usage`)
      await page.evaluate(() => {
        scrollTo({ top: 600, behavior: 'instant' })
      })
      const edges = await page.evaluate(() => [
        document.querySelector('.VPNavBar')?.getBoundingClientRect().bottom,
        document.querySelector('.VPLocalNav')?.getBoundingClientRect().top,
        document.querySelector('.VPSidebar')?.getBoundingClientRect().top,
      ])
      await page.close()

      expect(edges[0]).toBeGreaterThan(0)
      expect(edges[1]).toBe(edges[0])
      // The sidebar goes on behind the top bar.
      expect(edges[2]).toBeLessThanOrEqual(edges[0] ?? 0)
    })
  }
})

test.describe('cards four in a row', () => {
  for (const path of [DOCS, `${DOCS}tutorials/`]) {
    test(`${path} breaks a long word only where the page marks it`, async ({ page }) => {
      await page.goto(path)
      await settle(page)
      for (const width of [960, 1024, 1280, 1440]) {
        await page.setViewportSize({ width, height: 800 })
        const cut = await page.locator('.VPFeatures .grid-4 bdi').evaluateAll((texts) =>
          texts.flatMap((text) => {
            const node = text.firstChild
            const range = document.createRange()
            return [...(node?.textContent ?? '').matchAll(/[\p{L}\p{N}]+/gu)]
              .filter((word) => {
                // From its second letter: the first one's box includes the hyphen on the line before.
                range.setStart(node ?? text, word.index + 1)
                range.setEnd(node ?? text, word.index + word[0].length)
                return new Set(Array.from(range.getClientRects(), (line) => line.top)).size > 1
              })
              .map((word) => word[0])
          }),
        )

        expect(cut, `${String(width)} px`).toStrictEqual([])
      }
    })
  }
})
