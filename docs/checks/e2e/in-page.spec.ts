import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { DOCS, ROOT, settle, tab } from './helpers.ts'

const KEPT = ['html', 'header.top', '#search']
const SIDEBAR = '#section-pages'

/** Opens a page and marks what must outlive every click: a full load would lose the marks. */
async function open(page: Page, path: string): Promise<{ errors: string[]; loads: string[] }> {
  const errors: string[] = []
  const loads: string[] = []
  await page.goto(path)
  await settle(page)
  page.on('pageerror', ({ message }) => errors.push(message))
  page.on('console', (message) => {
    if (message.type() === 'error') {
      errors.push(message.text())
    }
  })
  page.on('request', (request) => {
    if (request.isNavigationRequest()) {
      loads.push(request.url())
    }
  })
  await page.evaluate(
    (parts) => {
      for (const el of document.querySelectorAll(parts)) {
        Object.assign(el, { kept: true })
      }
    },
    [...KEPT, SIDEBAR].join(', '),
  )
  return { errors, loads }
}
const isKept = async (page: Page, part: string): Promise<boolean> => {
  const kept = await page.locator(part).evaluate((el) => 'kept' in el)
  return kept
}
async function follow(page: Page, link: string, to: string): Promise<void> {
  await page.locator(link).first().click()
  await page.waitForURL(`**${to}`)
  await settle(page)
}
const inSidebar = async (page: Page, to: string): Promise<void> => {
  await follow(page, `${SIDEBAR} a[href="${to}"]`, to)
}
const inHeader = async (page: Page, to: string): Promise<void> => {
  await follow(page, `.top nav a[href="${to}"]`, to)
}

test.describe('a click on a link', () => {
  test('changes the content alone, click after click', async ({ page }) => {
    const { errors, loads } = await open(page, `${DOCS}usage`)
    for (const [to, heading] of [
      [`${DOCS}architecture`, 'ClawBio Architecture'],
      [DOCS, 'Start here'],
      [`${DOCS}usage`, 'Using ClawBio'],
      [`${DOCS}architecture`, 'ClawBio Architecture'],
    ] as const) {
      await inSidebar(page, to)

      await expect(page.locator('h1')).toContainText(heading)
      await expect(page.locator(`${SIDEBAR} [aria-current=page]`)).toHaveAttribute('href', to)
      await expect(page.locator('.top nav .here')).toHaveText('Docs')
    }
    for (const part of [...KEPT, SIDEBAR]) {
      expect(await isKept(page, part), part).toBe(true)
    }

    expect(loads).toStrictEqual([])
    expect(errors).toStrictEqual([])
  })

  test('goes from section to section and to the home page without a load', async ({ page }) => {
    const { errors, loads } = await open(page, ROOT)
    for (const [to, name] of [
      [`${DOCS}skills/`, 'Skills'],
      [`${ROOT}events/`, 'Events'],
      [`${DOCS}community/`, 'Community'],
      [DOCS, 'Docs'],
    ] as const) {
      await inHeader(page, to)

      await expect(page.locator('.top nav .here')).toHaveText(name)
    }
    await follow(page, '.top .logo', ROOT)

    await expect(page.locator('.top nav .here')).toHaveCount(0)
    await expect(page.locator(SIDEBAR)).toHaveCount(0)
    await expect(page.locator('.hero .typed')).not.toBeEmpty()
    expect(await Promise.all(KEPT.map((part) => isKept(page, part)))).toStrictEqual([true, true, true])
    expect(loads).toStrictEqual([])
    expect(errors).toStrictEqual([])
  })

  test('says the name of the new page, and leaves the focus where the reader is', async ({ page }) => {
    await open(page, `${DOCS}usage`)
    const link = page.locator(`${SIDEBAR} a[href="${DOCS}architecture"]`)
    await link.focus()
    await page.keyboard.press('Enter')
    await page.waitForURL(`**${DOCS}architecture`)

    await expect(page.locator('.astro-route-announcer')).toContainText('ClawBio Architecture | ClawBio')
    await expect(link).toBeFocused()

    // A link that goes away with its page: the reader starts at the top, as after a full load.
    await page.locator('nav[aria-label=Pager] a').last().focus()
    await page.keyboard.press('Enter')

    await expect(page.locator('h1')).not.toContainText('ClawBio Architecture')

    const { label } = await tab(page)

    expect(label).toContain('Skip to content')
  })

  test('keeps the theme that the reader chose', async ({ page }) => {
    await open(page, `${DOCS}usage`)
    const isDark = (): Promise<boolean> => page.evaluate(() => document.documentElement.matches('.js.dark'))
    const before = await isDark()
    await page.locator('.top .theme').click()
    for (const to of [`${DOCS}architecture`, `${DOCS}usage`]) {
      await inSidebar(page, to)

      expect(await isDark()).toBe(!before)
      await expect(page.locator('.top .theme')).toHaveAttribute('aria-checked', String(!before))
      await expect(page.locator('#menu .theme')).toHaveAttribute('aria-checked', String(!before))
    }
    await page.locator('.top .theme').click()

    expect(await isDark()).toBe(before)
  })
})

test.describe('back and forward', () => {
  test('bring the page, its marks and its place on the screen back', async ({ page }) => {
    const { errors, loads } = await open(page, `${DOCS}usage`)
    await page.evaluate(() => {
      scrollTo({ top: 900, behavior: 'instant' })
    })
    await inSidebar(page, `${DOCS}architecture`)

    expect(await page.evaluate(() => scrollY)).toBe(0)

    await inSidebar(page, DOCS)
    await page.goBack()

    await expect(page.locator('h1')).toContainText('ClawBio Architecture')

    await page.goBack()

    await expect(page.locator('h1')).toContainText('Using ClawBio')
    await expect(page.locator(`${SIDEBAR} [aria-current=page]`)).toHaveAttribute('href', `${DOCS}usage`)
    await expect.poll(() => page.evaluate(() => scrollY)).toBe(900)

    await page.goForward()

    await expect(page.locator('h1')).toContainText('ClawBio Architecture')
    await expect(page.locator(`${SIDEBAR} [aria-current=page]`)).toHaveAttribute('href', `${DOCS}architecture`)
    expect(loads).toStrictEqual([])
    expect(errors).toStrictEqual([])
  })

  test('go through the headings of a page', async ({ page }) => {
    await open(page, `${DOCS}usage`)
    const link = page.locator('.outline li a').nth(2)
    await link.click()

    await expect(link).toHaveClass(/active/u)

    await inSidebar(page, `${DOCS}architecture`)
    const other = page.locator('.outline li a').nth(1)
    await other.click()

    await expect(other).toHaveClass(/active/u)

    await page.goBack()
    await page.goBack()

    await expect(page).toHaveURL(/usage#/u)
    await expect(page.locator('.outline li a').nth(2)).toHaveClass(/active/u)
  })

  test('close a menu that is open, and leave the next page whole', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 800 })
    await open(page, `${DOCS}usage`)
    const menu = page.locator('.page-bar .menu')
    for (const to of [`${DOCS}architecture`, DOCS]) {
      await menu.click()
      await follow(page, `#sections a[href="${to}"]`, to)

      await expect(page.locator('dialog[open]')).toHaveCount(0)
    }
    await menu.click()
    await page.goBack()

    await expect(page.locator('h1')).toContainText('ClawBio Architecture')
    await expect(page.locator('dialog[open]')).toHaveCount(0)

    await menu.click()

    await expect(page.locator(`#sections ${SIDEBAR} [aria-current=page]`)).toHaveAttribute(
      'href',
      `${DOCS}architecture`,
    )
  })
})

test.describe('after some clicks', () => {
  test('the search still finds pages, and opens them', async ({ page }) => {
    const { loads } = await open(page, `${DOCS}usage`)
    await inSidebar(page, `${DOCS}architecture`)
    for (const [text, to] of [
      ['pharmgx reporter', 'skills/pharmgx-reporter'],
      ['reference genome', 'reference-genome'],
    ] as const) {
      await page.keyboard.press('Control+k')
      await page.locator('#search-words').fill(text)
      await page.locator(`#search a.hit[href*="${to}"]`).first().click()
      await page.waitForURL(`**/${to}*`)

      await expect(page.locator('#search')).toBeHidden()
      await expect(page.locator('main h1')).toBeVisible()
    }
    await page.keyboard.press('Control+k')

    await expect(page.locator('#search')).toBeVisible()

    await page.goBack()

    await expect(page.locator('#search')).toBeHidden()
    expect(loads).toStrictEqual([])
  })

  test('the filter of the skill list does not reach the graph of a skill', async ({ page }) => {
    await open(page, `${DOCS}skills/`)
    await page.locator('.data-list input').first().fill('pharmgx')
    await page.waitForTimeout(300)
    await follow(page, 'main a[href$="/skills/pharmgx-reporter"]', '/skills/pharmgx-reporter')
    const graph = page.locator('aside svg, .aside svg, .outline ~ * svg').first()

    await expect(graph).toBeVisible()
    await expect(page.locator('.frame svg .off')).toHaveCount(0)
  })

  test('the slides move one at a time', async ({ page }) => {
    const deck = `${ROOT}workshop-slides/`
    await open(page, deck)
    await page.keyboard.press('ArrowRight')
    await inHeader(page, DOCS)
    await page.goBack()

    await expect(page.locator('.cb-deck .counter')).toHaveText(/^1 \//u)

    await page.keyboard.press('ArrowRight')

    await expect(page.locator('.cb-deck .counter')).toHaveText(/^2 \//u)
  })
})
