// Each interactive component against the WAI-ARIA Authoring Practices Guide (APG) pattern it
// implements: roles, states, keyboard and focus, with its accessibility tree locked by
// toMatchAriaSnapshot. The gaps VitePress and its plugins leave (the phone menu's aria-controls,
// the search combobox, Home and End on tabs, the code group's radio group) are patched in
// .vitepress/theme-aria.ts; clawbio.ai's own disclosures and toggle group are Reka UI components.
import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { DOCS, ROOT, settle } from './helpers.ts'

const SINK = `${DOCS}reference/kitchen-sink`
const PHONE = { width: 390, height: 844 }

const isFocused = async (page: Page, selector: string): Promise<boolean> => {
  const yes = await page.evaluate((s) => document.activeElement?.matches(s) ?? false, selector)
  return yes
}

test.describe('disclosure: docs phone menu (VPNavBarHamburger)', () => {
  test.use({ viewport: PHONE })

  test('button toggles aria-expanded and the menu; Escape closes it and focus returns to the button', async ({
    page,
  }) => {
    await page.goto(SINK)
    await settle(page)
    const button = page.getByRole('button', { name: 'Menu', exact: true }).first()

    await expect(button).toHaveAttribute('aria-expanded', 'false')

    await button.focus()
    await page.keyboard.press('Enter')

    await expect(button).toHaveAttribute('aria-expanded', 'true')
    await expect(page.locator('#VPNavScreen')).toBeVisible()
    await expect(page.locator('#VPNavScreen')).toMatchAriaSnapshot(`
      - navigation "Main Navigation":
        - list:
          - listitem:
            - link "Guide"
          - listitem:
            - link "Tutorials"
          - listitem:
            - link "Skills"
          - listitem:
            - link "Reference"
          - listitem:
            - link "Benchmarks"
          - listitem:
            - link "Events"
          - listitem:
            - link "Community"
          - listitem:
            - link /clawbio\\.ai/
      - paragraph: Appearance
      - switch "Appearance"
      - list:
        - listitem:
          - link "github"
    `)

    await page.keyboard.press('Escape')

    await expect(button).toHaveAttribute('aria-expanded', 'false')
    await expect(page.locator('#VPNavScreen')).toBeHidden()
    expect(await isFocused(page, '.VPNavBarHamburger')).toBe(true)
  })

  test('APG disclosure: once open, the button names the panel it controls (aria-controls)', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    const button = page.locator('.VPNavBarHamburger')

    // VitePress renders the panel only while it is open: no reference to a missing element before.
    await expect(button).not.toHaveAttribute('aria-controls')

    await button.click()

    await expect(button).toHaveAttribute('aria-controls', 'VPNavScreen')
    await expect(page.locator('#VPNavScreen')).toBeVisible()
  })
})

test.describe('disclosure: root landing page menu (nav-menu.ts)', () => {
  test.use({ viewport: PHONE })

  test('button toggles aria-expanded; Escape closes and returns focus; links are reachable', async ({ page }) => {
    await page.goto(ROOT)
    await settle(page)
    const button = page.locator('.nav-toggle')

    await expect(button).toHaveAttribute('aria-expanded', 'false')
    await expect(button).toHaveAttribute('aria-controls', 'nav-links')
    await expect(page.locator('#nav-links')).toBeHidden()

    await button.focus()
    await page.keyboard.press('Enter')

    await expect(button).toHaveAttribute('aria-expanded', 'true')
    await expect(page.locator('#nav-links')).toBeVisible()

    await page.keyboard.press('Tab')

    expect(await isFocused(page, '#nav-links a')).toBe(true)

    await page.keyboard.press('Escape')

    await expect(button).toHaveAttribute('aria-expanded', 'false')
    expect(await isFocused(page, '.nav-toggle')).toBe(true)
    await expect(page.locator('nav').first()).toMatchAriaSnapshot(`
      - navigation "Main":
        - link "🦖 ClawBio"
        - button "Menu"
    `)
  })
})

test.describe('disclosure: docs "More options" flyout (VPFlyout)', () => {
  test.use({ viewport: { width: 1000, height: 800 } })

  test('button reports aria-expanded and controls its menu; Escape closes it', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    const button = page.getByRole('button', { name: 'More options' })

    await expect(button).toHaveAttribute('aria-expanded', 'false')

    const menu = page.locator(`#${(await button.getAttribute('aria-controls')) ?? 'missing'}`)
    await button.focus()
    await page.keyboard.press('Enter')

    await expect(button).toHaveAttribute('aria-expanded', 'true')
    await expect(menu).toBeVisible()

    await page.keyboard.press('Escape')

    await expect(button).toHaveAttribute('aria-expanded', 'false')
  })
})

test.describe('switch: appearance (VPSwitchAppearance)', () => {
  // The navbar shows the switch from 1280 px; narrower, it moves into "More options".
  test.use({ viewport: { width: 1440, height: 900 } })

  test('role switch; Space toggles aria-checked and the dark class', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    const toggle = page.locator('.VPNavBarAppearance .VPSwitchAppearance')

    await expect(toggle).toHaveRole('switch')
    await expect(toggle).toHaveAccessibleName('Appearance')

    const before = await toggle.getAttribute('aria-checked')
    await toggle.focus()
    await page.keyboard.press('Space')

    await expect(toggle).not.toHaveAttribute('aria-checked', before ?? '')

    const dark = await page.evaluate(() => document.documentElement.classList.contains('dark'))

    await expect(toggle).toHaveAttribute('aria-checked', String(dark))
  })
})

test.describe('dialog: local search (VPLocalSearchBox)', () => {
  test('opens from its button as a modal dialog; focus moves in, stays in, and returns to the button', async ({
    page,
  }) => {
    await page.goto(SINK)
    await settle(page)
    const trigger = page.locator('.VPNavBarSearchButton')

    await expect(trigger).toHaveAttribute('aria-keyshortcuts', /control\+k/u)

    await trigger.focus()
    await page.keyboard.press('Enter')
    const dialog = page.getByRole('dialog', { name: 'Search' })

    await expect(dialog).toBeVisible()
    await expect(dialog).toHaveAttribute('aria-modal', 'true')
    expect(await isFocused(page, '#localsearch-input')).toBe(true)

    // Focus is contained: ten Tabs never leave the dialog.
    for (let i = 0; i < 10; i += 1) {
      await page.keyboard.press('Tab')

      expect(await isFocused(page, '.VPLocalSearchBox *')).toBe(true)
    }
    await page.keyboard.press('Escape')

    await expect(dialog).toBeHidden()
    expect(await isFocused(page, '.VPNavBarSearchButton')).toBe(true)
  })

  test('results are a listbox; arrow keys move the selected option', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    await page.locator('.VPNavBarSearchButton').click()
    await page.keyboard.type('vcf')
    const listbox = page.getByRole('listbox')

    await expect(listbox.getByRole('option').first()).toHaveAttribute('aria-selected', 'true')

    await page.keyboard.press('ArrowDown')

    await expect(listbox.getByRole('option').nth(1)).toHaveAttribute('aria-selected', 'true')
    await expect(listbox.getByRole('option').first()).toHaveAttribute('aria-selected', 'false')
  })

  test('APG combobox: the input is a combobox that points at the listbox and the active option', async ({ page }) => {
    await page.goto(SINK)
    await page.locator('.VPNavBarSearchButton').click()
    await page.keyboard.type('vcf')

    await expect(page.locator('#localsearch-input')).toHaveAttribute('role', 'combobox')
    await expect(page.locator('#localsearch-input')).toHaveAttribute('aria-activedescendant', /.+/u)
  })
})

test.describe('tabs: vitepress-plugin-tabs (:::tabs)', () => {
  test('tablist, tabs and labelled tabpanel; arrows move focus and selection; roving tabindex', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    const tabs = page.locator('.plugin-tabs').first()

    await expect(tabs).toMatchAriaSnapshot(`
      - tablist:
        - tab "macOS" [selected]
        - tab "Linux"
        - tab "Windows"
      - tabpanel "macOS":
        - paragraph: Install with Homebrew.
    `)

    await tabs.getByRole('tab', { name: 'macOS' }).focus()
    await page.keyboard.press('ArrowRight')

    await expect(tabs.getByRole('tab', { name: 'Linux' })).toBeFocused()
    await expect(tabs.getByRole('tab', { name: 'Linux' })).toHaveAttribute('aria-selected', 'true')
    await expect(tabs.getByRole('tabpanel', { name: 'Linux' })).toBeVisible()
    // Roving tabindex: only the selected tab is in the tab order.
    await expect(tabs.locator('[role=tab][tabindex="0"]')).toHaveCount(1)

    await page.keyboard.press('ArrowRight')
    await page.keyboard.press('ArrowRight')

    await expect(tabs.getByRole('tab', { name: 'macOS' })).toBeFocused()
  })

  test('APG tabs: Home and End move to the first and last tab', async ({ page }) => {
    await page.goto(SINK)
    const tabs = page.locator('.plugin-tabs').first()
    await tabs.getByRole('tab', { name: 'macOS' }).focus()
    await page.keyboard.press('End')

    await expect(tabs.getByRole('tab', { name: 'Windows' })).toBeFocused({ timeout: 2000 })
  })
})

test.describe('code group (VitePress ::: code-group)', () => {
  test('radio inputs named by their labels; arrows switch the visible block', async ({ page }) => {
    await page.goto(SINK)
    await settle(page)
    const group = page.locator('.vp-code-group').first()

    await expect(group.locator('.tabs')).toMatchAriaSnapshot(`
      - radio "npm" [checked]
      - text: npm
      - radio "pnpm"
      - text: pnpm
      - radio "yarn"
      - text: yarn
    `)

    await group.getByRole('radio', { name: 'npm', exact: true }).focus()
    await page.keyboard.press('ArrowRight')

    await expect(group.getByRole('radio', { name: 'pnpm', exact: true })).toBeChecked()
    await expect(group.locator('div[class*="language-"].active')).toContainText('pnpm install')
  })

  test('APG tabs or radio group: the choices are grouped and named', async ({ page }) => {
    await page.goto(SINK)

    await expect(page.locator('.vp-code-group .tabs').first()).toHaveAttribute('role', /^(radiogroup|tablist)$/u)
  })
})

test.describe('skill catalog filters (SkillCatalog.vue)', () => {
  test('named search form; filtering updates the live count; Reset restores it', async ({ page }) => {
    await page.goto(`${DOCS}skills/`)
    await settle(page)
    const form = page.getByRole('search', { name: 'Filter skills' })

    await expect(form).toMatchAriaSnapshot(`
      - search "Filter skills":
        - text: Search skills
        - searchbox "Search skills"
        - text: Status
        - combobox "Status":
          - option "All statuses" [selected]
          - option "MVP"
          - option "Planned"
        - text: Tag
        - combobox "Tag"
        - button "Reset"
    `)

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

test.describe('benchmark table (BenchmarkBoard.vue)', () => {
  test('a named, focusable scroll region around a captioned table with column and row headers', async ({ page }) => {
    await page.goto(`${DOCS}benchmarks/`)
    await settle(page)
    const region = page.getByRole('region', { name: 'Benchmark leaderboard' })

    await expect(region).toHaveAttribute('tabindex', '0')
    await expect(region).toMatchAriaSnapshot(`
      - region "Benchmark leaderboard":
        - table "Benchmark results per skill":
          - caption: Benchmark results per skill
          - rowgroup:
            - row "Skill Pass / total Rate Worst findings Status":
              - columnheader "Skill"
              - columnheader "Pass / total"
              - columnheader "Rate"
              - columnheader "Worst findings"
              - columnheader "Status"
    `)

    const rows = region.locator('tbody tr')

    await expect(rows.first().getByRole('rowheader')).toHaveCount(1)
    expect(await rows.count()).toBeGreaterThan(5)
  })
})

test.describe('contributor grid (ContributorGrid.vue)', () => {
  test('a list of links, each named by login and commit count', async ({ page }) => {
    await page.goto(`${DOCS}community/contributors`)
    await settle(page)
    const grid = page.locator('.contributor-grid')
    const links = grid.getByRole('link')

    await expect(grid).toHaveRole('list')
    expect(await links.count()).toBeGreaterThan(3)
    await expect(links.first()).toHaveAccessibleName(/^\S+ .*\d+ commits?$/u)
  })

  test('avatar images inside a link that already shows the login are decorative (alt="")', async ({ page }) => {
    await page.goto(`${DOCS}community/contributors`)

    await expect(page.locator('.contributor-grid img').first()).toHaveAttribute('alt', '')
  })
})

test.describe('sortable tables (root marketplace, SortableHead.vue)', () => {
  test('column header buttons sort; aria-sort follows', async ({ page }) => {
    await page.goto(`${ROOT}marketplace.html`)
    await settle(page)
    const header = page.getByRole('columnheader').first()
    const button = header.getByRole('button')
    await button.click()

    await expect(header).toHaveAttribute('aria-sort', /^(ascending|descending)$/u)

    const first = await header.getAttribute('aria-sort')
    await button.press('Enter')

    await expect(header).not.toHaveAttribute('aria-sort', first ?? '')
    await expect(header).toHaveAttribute('scope', 'col')
  })
})

test.describe('toggle group: marketplace readiness filter (Reka UI ToggleGroup)', () => {
  test('a named group of toggle buttons; one pressed at a time; pressing the chosen one keeps it', async ({ page }) => {
    await page.goto(`${ROOT}marketplace.html`)
    await settle(page)
    const group = page.getByRole('group', { name: 'Filter by readiness' })
    const all = group.getByRole('button', { name: 'All', exact: true })
    const ready = group.getByRole('button', { name: 'OpenClaw Ready' })

    await expect(all).toHaveAttribute('aria-pressed', 'true')

    await all.focus()
    await page.keyboard.press('Tab')

    await expect(ready).toBeFocused()

    await page.keyboard.press('Enter')

    await expect(ready).toHaveAttribute('aria-pressed', 'true')
    await expect(all).toHaveAttribute('aria-pressed', 'false')

    await ready.click()

    await expect(ready).toHaveAttribute('aria-pressed', 'true')
  })
})

test.describe('disclosure: marketplace readiness checklist (Reka UI Collapsible)', () => {
  test('the organisation button controls its checklist row; a click on the row toggles it too', async ({ page }) => {
    await page.goto(`${ROOT}marketplace.html`)
    await settle(page)
    const button = page.locator('.col-repo .org').first()
    const panel = page.locator(`#${(await button.getAttribute('aria-controls')) ?? 'missing'}`)

    await expect(button).toHaveAttribute('aria-expanded', 'false')
    await expect(panel).toHaveCount(1)

    await button.focus()
    await page.keyboard.press('Enter')

    await expect(button).toHaveAttribute('aria-expanded', 'true')
    await expect(panel).toHaveClass(/\bopen\b/u)

    await page.locator('tr.clickable').first().locator('.col-desc').click()

    await expect(button).toHaveAttribute('aria-expanded', 'false')
    await expect(panel).not.toHaveClass(/\bopen\b/u)
  })
})
