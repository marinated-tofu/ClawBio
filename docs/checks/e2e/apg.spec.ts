// Each interactive component against the WAI-ARIA Authoring Practices Guide (APG) pattern it
// implements: roles, states, keyboard and focus, with its accessibility tree locked by toMatchAriaSnapshot.
import { expect, test } from '@playwright/test'
import { DOCS, ROOT, settle } from './helpers.ts'

const SINK = `${DOCS}reference/kitchen-sink`
const PHONE = { width: 390, height: 844 }

test.describe('dialog: the phone menu', () => {
  test.use({ viewport: PHONE })

  for (const path of [SINK, ROOT]) {
    test(`${path}: opens from its button; Escape closes it and the focus returns to the button`, async ({ page }) => {
      await page.goto(path)
      await settle(page)
      const button = page.locator('.top').getByRole('button', { name: 'Menu' })
      const menu = page.getByRole('dialog', { name: 'Menu' })
      await button.focus()
      await page.keyboard.press('Enter')

      await expect(menu).toMatchAriaSnapshot(`
        - dialog "Menu":
          - button "Close the menu"
          - navigation "All sections":
            - list:
              - listitem:
                - link "Docs"
              - listitem:
                - link "Skills"
              - listitem:
                - link "Events"
              - listitem:
                - link "Community"
          - paragraph:
            - text: Dark mode
            - switch "Dark mode"
          - link /GitHub/
      `)

      await page.keyboard.press('Escape')

      await expect(menu).toBeHidden()
      await expect(button).toBeFocused()
    })
  }
})

test.describe('dialog: the pages of a section, on a phone', () => {
  test.use({ viewport: PHONE })

  test('has the sidebar while it is open; Escape puts it back and returns the focus', async ({ page }) => {
    await page.goto(`${DOCS}usage`)
    await settle(page)
    const button = page.locator('.page-bar').getByRole('button', { name: 'Menu' })
    const dialog = page.getByRole('dialog', { name: 'Docs pages' })
    await button.focus()
    await page.keyboard.press('Enter')

    await expect(dialog.getByRole('link', { name: 'Using ClawBio' })).toHaveAttribute('aria-current', 'page')

    await page.keyboard.press('Escape')

    await expect(dialog).toBeHidden()
    await expect(button).toBeFocused()
    await expect(page.locator('.sidebar > #section-pages')).toHaveCount(1)
  })
})

test.describe('disclosure: "On this page", on a phone', () => {
  test.use({ viewport: PHONE })

  test('opens with the keyboard; Escape and a link in it close it', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    const summary = page.locator('.page-bar summary')
    const link = page.locator('.page-bar').getByRole('link', { name: 'Tables' })
    await summary.focus()
    await page.keyboard.press('Enter')

    await expect(link).toBeVisible()

    await page.keyboard.press('Escape')

    await expect(link).toBeHidden()

    await summary.click()
    await link.click()

    await expect(link).toBeHidden()
    await expect(page.getByRole('heading', { name: 'Tables' })).toBeInViewport()
  })
})

test.describe('switch: dark mode', () => {
  test('role switch; Space toggles aria-checked and the dark class', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    const toggle = page.locator('.top .theme')
    const isDark = async (): Promise<boolean> => {
      const dark = await page.evaluate(() => document.documentElement.classList.contains('dark'))
      return dark
    }

    await expect(toggle).toHaveRole('switch')
    await expect(toggle).toHaveAccessibleName('Dark mode')

    const chosen = await isDark()

    await expect(toggle).toHaveAttribute('aria-checked', String(chosen))

    await toggle.focus()
    await page.keyboard.press('Space')

    await expect(toggle).toHaveAttribute('aria-checked', String(!chosen))
    expect(await isDark()).toBe(!chosen)

    await page.reload()

    expect(await isDark(), 'after a reload').toBe(!chosen)
  })
})

test.describe('dialog: search', () => {
  test('opens from its button as a modal dialog; focus moves in, stays in, and returns to the button', async ({
    page,
  }) => {
    await page.goto(SINK)
    await settle(page)
    const trigger = page.locator('.top .search')

    await expect(trigger).toHaveAttribute('aria-keyshortcuts', /Control\+K/u)

    await trigger.focus()
    await page.keyboard.press('Enter')
    const dialog = page.getByRole('dialog', { name: 'Search' })

    await expect(dialog).toBeVisible()
    await expect(page.locator('#search-words')).toBeFocused()
    await expect(page.locator('dialog:modal')).toHaveCount(1)

    // Ten Tabs never reach the page behind it (the browser's own bar may take one).
    for (let i = 0; i < 10; i += 1) {
      await page.keyboard.press('Tab')

      await expect(page.locator(':focus:not(body, dialog *)')).toHaveCount(0)
    }
    await page.keyboard.press('Escape')

    await expect(dialog).toBeHidden()
    await expect(trigger).toBeFocused()
  })

  test('APG combobox: the arrow keys move the active option of a listbox', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    await page.keyboard.press('Control+k')
    const input = page.locator('#search-words')

    await expect(input).toBeFocused()

    await page.keyboard.type('vcf')
    const options = page.getByRole('listbox', { name: 'Search results' }).getByRole('option')

    await expect(input).toHaveRole('combobox')
    await expect(input).toHaveAttribute('aria-expanded', 'true')
    await expect(options.first()).toHaveAttribute('aria-selected', 'true')

    await page.keyboard.press('ArrowDown')

    await expect(options.nth(1)).toHaveAttribute('aria-selected', 'true')
    await expect(options.first()).not.toHaveAttribute('aria-selected', 'true')
    await expect(input).toHaveAttribute('aria-activedescendant', (await options.nth(1).getAttribute('id')) ?? '')

    const address = (await options.nth(1).getAttribute('href')) ?? ''
    await page.keyboard.press('Enter')
    await page.waitForURL((url) => url.href.endsWith(address))
  })
})

test.describe('tabs (:::tabs)', () => {
  test('tablist, tabs and labelled tabpanel; arrows, Home and End move the focus and the choice', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    const tabs = page.locator('.tabs:not(.code)')
    const tab = (name: string): ReturnType<typeof tabs.getByRole> => tabs.getByRole('tab', { name })

    await expect(tabs).toMatchAriaSnapshot(`
      - tablist:
        - tab "macOS" [selected]
        - tab "Linux"
        - tab "Windows"
      - tabpanel "macOS":
        - paragraph: Install with Homebrew.
    `)

    await tab('macOS').focus()
    await page.keyboard.press('ArrowRight')

    await expect(tab('Linux')).toBeFocused()
    await expect(tab('Linux')).toHaveAttribute('aria-selected', 'true')
    await expect(tabs.getByRole('tabpanel', { name: 'Linux' })).toBeVisible()
    // Roving tabindex: only the selected tab is in the tab order.
    await expect(tabs.locator('[role=tab][tabindex="0"]')).toHaveCount(1)

    await page.keyboard.press('End')

    await expect(tab('Windows')).toBeFocused()

    await page.keyboard.press('ArrowRight')

    await expect(tab('macOS')).toBeFocused()

    await page.keyboard.press('ArrowLeft')
    await page.keyboard.press('Home')

    await expect(tab('macOS')).toBeFocused()
    await expect(tabs.getByRole('tabpanel', { name: 'macOS' })).toBeVisible()
  })

  test('the versions of a block of code are tabs too, and its button copies the one that shows', async ({
    page,
    context,
  }) => {
    await context.grantPermissions(['clipboard-read', 'clipboard-write'])
    await page.goto(SINK)
    await settle(page)
    const group = page.locator('.tabs.code')
    await group.getByRole('tab', { name: 'pnpm' }).click()
    await group.getByRole('button', { name: 'Copy code' }).click()

    await expect(page.locator('#said')).toHaveText('Copied')
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe('pnpm install')
  })
})

test.describe('skill catalog filters (DataList.vue)', () => {
  test('named search form; filtering updates the live count; Reset restores it', async ({ page }) => {
    await page.goto(`${DOCS}skills/`)
    await settle(page)
    const form = page.getByRole('search', { name: 'Filter skills' })

    await expect(form).toMatchAriaSnapshot(`
      - search "Filter skills":
        - text: Search skills
        - searchbox "Search skills"
        - group "Filter skills":
          - text: Filter skills Status
          - combobox "Status"
          - text: Tag
          - combobox "Tag"
        - button "Reset"
    `)
    // Playwright's snapshot leaves out what is in an <optgroup>
    await expect(form.getByRole('combobox', { name: 'Status' }).locator('option')).toHaveText([
      'All statuses',
      'Core',
      'Extended',
    ])

    const count = page.getByRole('status')
    const all = await count.textContent()
    await form.getByRole('searchbox', { name: 'Search skills' }).fill('vcf')

    await expect(count).not.toHaveText(all ?? '')
    await expect(count).toHaveText(/^\d+ of \d+ skills$/u)

    await form.getByRole('combobox', { name: 'Status' }).selectOption('mvp')
    await form.getByRole('button', { name: 'Reset' }).click()

    await expect(count).toHaveText(all ?? '')
    await expect(form.getByRole('searchbox', { name: 'Search skills' })).toHaveValue('')
  })
})

test.describe('benchmark table (the benchmarks page, /benchmarks/; DataList.vue)', () => {
  test('a captioned table with sortable column headers and row headers', async ({ page }) => {
    // /docs/benchmarks/ redirects here: the leaderboard is the root benchmarks page's.
    await page.goto(`${ROOT}benchmarks/`)
    await settle(page)
    const table = page.getByRole('table', { name: 'Benchmark results per skill' })

    await expect(table).toMatchAriaSnapshot(`
      - table "Benchmark results per skill":
        - caption: Benchmark results per skill
        - rowgroup:
          - row "Skill Pass / Total Rate Worst Findings Status":
            - columnheader "Skill":
              - button "Skill"
            - columnheader "Pass / Total":
              - button "Pass / Total"
            - columnheader "Rate":
              - button "Rate"
            - columnheader "Worst Findings":
              - button "Worst Findings"
            - columnheader "Status":
              - button "Status"
    `)

    const rate = table.getByRole('columnheader', { name: 'Rate' })
    await rate.getByRole('button').click()

    await expect(rate).toHaveAttribute('aria-sort', 'ascending')

    await rate.getByRole('button').click()

    await expect(rate).toHaveAttribute('aria-sort', 'descending')

    const rows = table.locator('tbody tr')

    await expect(rows.first().getByRole('rowheader')).toHaveCount(1)
    expect(await rows.count()).toBeGreaterThan(5)
  })
})

test.describe('contributors (Features.astro)', () => {
  test('one card per contributor, each with its GitHub link', async ({ page }) => {
    await page.goto(`${DOCS}community/contributors`)
    await settle(page)
    const members = page.locator('.features > li')

    expect(await members.count()).toBeGreaterThan(3)
    await expect(members.first().getByRole('link')).toHaveAttribute('href', /^https:\/\/github\.com\//u)
  })
})
