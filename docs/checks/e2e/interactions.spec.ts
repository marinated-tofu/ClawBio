import { expect, test } from '@playwright/test'
import { DOCS, ROOT, settle } from './helpers.ts'

const COMMUNITY = `${DOCS}community/`

test.describe('install line (InstallBar)', () => {
  test.use({ permissions: ['clipboard-read', 'clipboard-write'] })

  test('copies the command of the chosen way, and says so', async ({ page }) => {
    await page.goto(ROOT)
    await settle(page)
    const bar = page.locator('.install').first()
    const read = async (): Promise<string> => {
      const text = await page.evaluate(() => navigator.clipboard.readText())
      return text
    }
    await bar.getByRole('button', { name: 'Copy' }).focus()
    await page.keyboard.press('Enter')

    await expect(bar.getByRole('status')).toHaveText('Copied')
    expect(await read()).toBe('pip install clawbio')

    await bar.getByRole('button', { name: 'AI agent' }).click()
    await bar.getByRole('button', { name: 'Copy' }).click()

    await expect(bar.getByRole('status')).toHaveText('Copied')
    expect(await read()).toContain('AGENTS.md')
  })

  test('copies the setup prompt from the box on the first screen, not the question typed in it', async ({ page }) => {
    await page.goto(ROOT)
    await settle(page)
    const box = page.locator('.hero .ask')
    await box.getByRole('button', { name: 'Copy setup prompt' }).focus()
    await page.keyboard.press('Enter')

    await expect(box.getByRole('status')).toHaveText('Copied')
    expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/^Download ClawBio/u)
  })
})

test.describe('pause button (HelixHero)', () => {
  test('stops everything that moves by itself, and starts it again', async ({ page }) => {
    await page.goto(ROOT)
    await settle(page)
    await page.waitForTimeout(500)
    const picture = async (): Promise<string> => {
      const { typed, helix } = await page.evaluate(() => ({
        typed: document.querySelector('.hero .typed')?.textContent ?? '',
        helix: document.querySelector<HTMLCanvasElement>('.hero canvas')?.toDataURL() ?? '',
      }))
      return typed + helix
    }
    await page.getByRole('button', { name: 'Pause animations' }).click()
    const before = await picture()
    await page.waitForTimeout(500)

    expect(await picture()).toBe(before)
    await expect(page.locator('.belt').first()).toHaveCSS('animation-play-state', 'paused')

    await page.getByRole('button', { name: 'Play animations' }).click()

    await expect.poll(picture).not.toBe(before)
    await expect(page.locator('.belt').first()).toHaveCSS('animation-play-state', 'running')
  })
})

test.describe('pause button (EventHero, ContributorHerd)', () => {
  test('stops the dinosaurs on the Events page', async ({ page }) => {
    await page.goto(`${ROOT}events/`)
    await settle(page)
    const dino = page.locator('.event-hero .herd svg').first()

    await expect(dino).toHaveCSS('animation-iteration-count', 'infinite')

    await page.getByRole('button', { name: 'Pause animations' }).click()

    await expect(dino).toHaveCSS('animation-name', 'none')
  })

  test('stops the herd on the community page', async ({ page }) => {
    await page.goto(COMMUNITY)
    await settle(page)
    await page.waitForTimeout(3000)
    await page.getByRole('button', { name: 'Pause animations' }).click()
    await page.waitForTimeout(200)
    const places = async (): Promise<string> => {
      const all = await page.locator('.walker').evaluateAll((w) => w.map((e) => e.getAttribute('style')).join('|'))
      return all
    }
    const before = await places()
    await page.waitForTimeout(3000)

    expect(await places()).toBe(before)

    await page.getByRole('button', { name: 'Play animations' }).click()

    await expect.poll(places, { timeout: 10_000 }).not.toBe(before)
  })
})

test.describe('scroll animation (scroll-reveal.ts)', () => {
  test('parts below the window rise in as the page scrolls, and none on the screen stays hidden', async ({ page }) => {
    await page.goto(ROOT)
    await settle(page)
    await page.waitForTimeout(1500)
    const waiting = async (): Promise<number> => {
      const n = await page.evaluate(() => document.getAnimations().filter((a) => a.playState === 'paused').length)
      return n
    }
    await page.evaluate(() => {
      scrollTo({ top: innerHeight, behavior: 'instant' })
    })

    await expect.poll(waiting).toBeGreaterThan(0)

    await page.locator('.same-answer').scrollIntoViewIfNeeded()

    await expect
      .poll(async () => {
        const hidden = await page.evaluate(
          () =>
            [...document.querySelectorAll('.cb-section > *, .same-answer tr')].filter((e) => {
              const { top, bottom } = e.getBoundingClientRect()
              return bottom > 0 && top < innerHeight - 60 && getComputedStyle(e).opacity !== '1'
            }).length,
        )
        return hidden
      })
      .toBe(0)
  })
})

test.describe('events map (EventTrail)', () => {
  test('stays on the screen while the page scrolls through every event, in order', async ({ page }) => {
    await page.goto(COMMUNITY)
    await settle(page)
    const trail = page.locator('.trail')
    const events = trail.locator('.stops button')
    const count = await events.count()
    const seen: number[] = []
    await trail.evaluate((el) => {
      scrollTo({ top: el.getBoundingClientRect().top + scrollY, behavior: 'instant' })
    })
    const pressed = async (): Promise<number> => {
      const at = await events.evaluateAll((all) => all.findIndex((b) => b.getAttribute('aria-pressed') === 'true'))
      return at
    }
    for (let i = 0; i < 80 && seen.at(-1) !== count - 1; i += 1) {
      const at = await pressed()
      if (at !== seen.at(-1)) {
        seen.push(at)

        await expect(trail.locator('.map')).toBeInViewport({ ratio: 0.9 })
      }
      await page.mouse.wheel(0, 120)
      await page.waitForTimeout(60)
    }

    expect(seen).toStrictEqual(Array.from({ length: count }, (_, i) => i))
  })

  test('an event chosen with the keyboard shows its card', async ({ page }) => {
    await page.goto(COMMUNITY)
    await settle(page)
    const trail = page.locator('.trail')
    const last = trail.locator('.stops button').last()
    const before = (await trail.locator('h3').textContent()) ?? ''
    await last.focus()

    await expect(async () => {
      await page.keyboard.press('Enter')

      await expect(last).toHaveAttribute('aria-pressed', 'true', { timeout: 1000 })
    }).toPass()
    await expect(trail.locator('h3')).not.toHaveText(before)
  })
})

test.describe('skill graph (SkillGraph)', () => {
  test('waits on a phone until it is on the screen, then draws itself for that screen', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 })
    await page.goto(`${DOCS}skills/`)
    await settle(page)
    await page.waitForTimeout(1000)
    const drawing = page.getByRole('img', { name: 'Graph of every skill' })

    await expect(drawing).toHaveAttribute('viewBox', '0 0 1000 400')

    await drawing.scrollIntoViewIfNeeded()

    await expect(drawing).toHaveAttribute('viewBox', '0 0 600 640')
  })
})

test.describe('DNA snacks (ContributorHerd)', () => {
  const snacks = '.pen > .snack:not([hidden])'

  for (const path of [COMMUNITY, `${COMMUNITY}contributors`]) {
    test(`${path}: a dropped snack falls and is eaten`, async ({ page }) => {
      await page.goto(path)
      await settle(page)
      const herd = page.locator('.herd')
      await herd.getByRole('button', { name: 'Drop a DNA snack' }).focus()

      await expect(async () => {
        await page.keyboard.press('Enter')

        await expect(herd.locator(snacks)).toHaveCount(1, { timeout: 500 })
      }).toPass()
      await expect(herd.locator('.bar p')).toContainText('Eaten by', { timeout: 15_000 })
      await expect(herd.locator(snacks)).toHaveCount(0)
    })

    test(`${path}: pressing fast grows the whole herd, for a while`, async ({ page }) => {
      test.setTimeout(90_000)

      await page.goto(path)
      await settle(page)
      const herd = page.locator('.herd')
      const drop = herd.getByRole('button', { name: 'Drop a DNA snack' })
      await drop.scrollIntoViewIfNeeded()
      const rexes = await herd.locator('.walker').count()
      const said = herd.locator('.bar p').filter({ hasText: 'Every rex ate a piece of a chromosome and grew' })
      for (let i = 0; i < 200 && (await said.count()) === 0; i += 1) {
        await drop.click()
      }

      await expect(said).toBeVisible()
      await expect(herd.locator('.walker.evolved')).toHaveCount(rexes, { timeout: 10_000 })
      await expect(herd.locator('.walker.evolved')).toHaveCount(0, { timeout: 20_000 })
    })
  }

  test('with reduced motion a snack is eaten where it lies', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await page.goto(COMMUNITY)
    await settle(page)
    const herd = page.locator('.herd')
    await herd.getByRole('button', { name: 'Drop a DNA snack' }).click()

    await expect(herd.locator('.bar p')).toContainText('Eaten by')
  })
})

test.describe('sidebar (sidebar.ts)', () => {
  test('stays where it was scrolled to when a link in it is followed', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 })
    await page.goto(`${DOCS}usage`)
    const sidebar = page.locator('#section-pages')
    const place = (): Promise<number> => sidebar.evaluate((list) => list.scrollTop)
    await sidebar.getByRole('link', { name: 'Packaging & distribution' }).scrollIntoViewIfNeeded()
    const before = await place()

    expect(before).toBeGreaterThan(0)

    await sidebar.getByRole('link', { name: 'Packaging & distribution' }).click()
    await page.waitForURL(`**${DOCS}releasing`)

    await expect(sidebar.locator('[aria-current]')).toBeInViewport()
    expect(await place()).toBe(before)
  })
})
