// The buttons that show and hide a part of the page (site/client/menus.ts, dom.ts).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { outlineMenu, phoneMenu, sidebarDrawer, sidebarSections } from '../../site/client/menus.ts'
import { forget, get, media, onDocument, press } from './page.ts'
import type { Media } from './page.ts'

const PAGE = `
  <div class="VPNavBar"><button class="VPNavBarHamburger" aria-expanded="false"></button></div>
  <div id="VPNavScreen" hidden></div><section class="VPBackdrop" hidden><button></button></section>
  <aside class="VPSidebar"><nav id="VPSidebarNav" tabindex="-1">
    <section class="VPSidebarItem collapsible"><div class="item"><p>Docs</p>
      <div class="caret" aria-expanded="true"></div></div></section>
    <section class="VPSidebarItem collapsible linked"><div class="item"><a href="#x">Guide</a>
      <div class="caret" aria-expanded="true"></div></div></section>
    <section class="VPSidebarItem"><div class="item"><p>Plain</p></div></section>
  </nav></aside>
  <div class="VPLocalNav"><button class="menu" aria-expanded="false"></button>
    <div class="VPLocalNavOutlineDropdown"><button aria-expanded="false"></button>
      <div class="items" hidden><a href="#a">A</a></div></div></div>
  <main class="VPContent"></main>`

const start = async (...parts: (() => void)[]): Promise<void> => {
  await onDocument(() => {
    for (const part of parts) {
      part()
    }
  })
}

describe('menus', () => {
  let query: Media

  beforeEach(() => {
    query = media(false)
    document.body.innerHTML = PAGE
  })

  afterEach(forget)

  it('opens the phone menu, which leaves nothing behind it to reach, and closes it with Escape', async () => {
    expect.hasAssertions()

    await start(phoneMenu)
    const button = get('.VPNavBarHamburger')
    button.click()

    expect(get('#VPNavScreen').hidden).toBe(false)
    expect(button.getAttribute('aria-expanded')).toBe('true')
    expect(button.getAttribute('aria-controls')).toBe('VPNavScreen')
    expect(get('.VPContent').inert).toBe(true)
    expect(document.body.style.overflow).toBe('hidden')

    press('a')
    press('Escape')

    expect(get('#VPNavScreen').hidden).toBe(true)
    expect(button.hasAttribute('aria-controls')).toBe(false)
    expect(get('.VPContent').inert).toBe(false)
    expect(document.activeElement).toBe(button)
  })

  it('closes the phone menu when the window gets wide', async () => {
    expect.hasAssertions()

    await start(phoneMenu)
    query.change(true)
    get('.VPNavBarHamburger').click()
    query.change(false)

    expect(get('#VPNavScreen').hidden).toBe(false)

    query.change(true)

    expect(get('#VPNavScreen').hidden).toBe(true)
  })

  it('opens the sidebar as a drawer, with the focus in it, and closes it beside it or with Escape', async () => {
    expect.hasAssertions()

    await start(sidebarDrawer)
    const button = get('.VPLocalNav .menu')
    button.click()

    expect(get('.VPSidebar').classList.contains('open')).toBe(true)
    expect(document.activeElement).toBe(get('#VPSidebarNav'))
    expect(get('.VPContent').inert).toBe(true)

    get('.VPBackdrop button').click()

    expect(get('.VPSidebar').classList.contains('open')).toBe(false)
    expect(get('.VPContent').inert).toBe(false)

    button.click()
    press('Escape')
    press('Escape')

    expect(button.getAttribute('aria-expanded')).toBe('false')
    expect(document.activeElement).toBe(button)
  })

  it('opens and closes a section of the sidebar, but not at a link', async () => {
    expect.hasAssertions()

    await start(sidebarSections)
    const section = get('.VPSidebarItem')
    get('.VPSidebarItem p').click()

    expect(section.classList.contains('collapsed')).toBe(true)
    expect(get('.caret').getAttribute('aria-expanded')).toBe('false')

    get('.caret').click()

    expect(section.classList.contains('collapsed')).toBe(false)

    get('.linked a').click()
    get('#VPSidebarNav').click()

    expect(get('.linked').classList.contains('collapsed')).toBe(false)
  })

  it('opens the list of headings, and closes it at a choice, outside it and with Escape', async () => {
    expect.hasAssertions()

    await start(outlineMenu)
    const button = get('.VPLocalNavOutlineDropdown button')
    const list = get('.items')
    for (const close of [
      () => {
        get('.items a').click()
      },
      () => {
        get('.VPContent').click()
      },
      () => {
        press('Escape')
      },
    ]) {
      button.click()

      expect(list.hidden).toBe(false)

      close()

      expect(list.hidden).toBe(true)
    }

    press('Escape')

    expect(get('.VPLocalNavOutlineDropdown').style.getPropertyValue('--vp-vh')).toMatch(/px$/u)
  })

  it('goes to the top of a page without headings', async () => {
    expect.hasAssertions()

    get('.items').remove()
    const to = vi.fn<() => void>()
    vi.stubGlobal('scrollTo', to)
    await start(outlineMenu)
    get('.VPLocalNavOutlineDropdown button').click()

    expect(to).toHaveBeenCalledWith({ top: 0, left: 0, behavior: 'smooth' })
  })

  it('needs none of them on a page', async () => {
    expect.hasAssertions()

    document.body.innerHTML = ''

    await expect(start(phoneMenu, sidebarDrawer, sidebarSections, outlineMenu)).resolves.toBeUndefined()
  })
})
