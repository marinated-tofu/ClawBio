import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { menus } from '../../src/scripts/menus.ts'
import { forget, get, press, signal } from './page.ts'

const PAGE = `
  <header class="VPNav"><div class="VPNavBar"><button class="VPNavBarHamburger" aria-expanded="false"></button></div>
    <div id="VPNavScreen" hidden></div></header><section class="VPBackdrop" hidden><button></button></section>
  <aside class="VPSidebar"><nav id="VPSidebarNav" tabindex="-1">
    <section class="VPSidebarItem collapsible"><div class="item"><p>Docs</p>
      <div class="caret" aria-expanded="true"></div></div></section>
    <section class="VPSidebarItem collapsible linked"><div class="item"><a href="#x">Guide</a>
      <div class="caret" aria-expanded="true"></div></div></section>
  </nav></aside>
  <div class="VPLocalNav"><button class="menu" aria-expanded="false"></button>
    <div class="VPLocalNavOutlineDropdown"><button aria-expanded="false"></button>
      <div class="items" hidden><a href="#a">A</a></div></div></div>
  <main class="VPContent"><button id="other"></button></main>`

describe('menus', () => {
  beforeEach(() => {
    document.body.innerHTML = PAGE
    menus(signal())
  })

  afterEach(forget)

  it('opens the phone menu, which leaves nothing behind it to reach, and closes it with Escape', () => {
    const button = get('.VPNavBarHamburger')
    button.click()

    expect(get('#VPNavScreen').hidden).toBe(false)
    expect(button.getAttribute('aria-expanded')).toBe('true')
    expect(get('.VPNavBar').classList.contains('screen-open')).toBe(true)
    expect([get('.VPContent').inert, get('.VPNav').inert]).toStrictEqual([true, false])

    button.focus()
    press('a')
    press('Escape')
    press('Escape')

    expect(get('#VPNavScreen').hidden).toBe(true)
    expect(get('.VPContent').inert).toBe(false)
    expect(document.activeElement).toBe(button)
  })

  it('closes a menu when the window gets too wide for its button', () => {
    const button = get('.VPNavBarHamburger')
    button.click()
    Object.defineProperty(button, 'offsetParent', { value: document.body, configurable: true })
    dispatchEvent(new Event('resize'))

    expect(get('#VPNavScreen').hidden).toBe(false)

    Object.defineProperty(button, 'offsetParent', { value: null })
    dispatchEvent(new Event('resize'))

    expect(get('#VPNavScreen').hidden).toBe(true)
  })

  it('opens the sidebar as a drawer, with the focus in it, and closes it beside it', () => {
    const button = get('.VPLocalNav .menu')
    button.click()

    expect(get('.VPSidebar').classList.contains('open')).toBe(true)
    expect(document.activeElement).toBe(get('#VPSidebarNav'))
    expect(get('.VPContent').inert).toBe(true)

    get('.VPBackdrop button').focus()

    expect(get('.VPSidebar').classList.contains('open')).toBe(true)

    get('.VPBackdrop button').click()

    expect(get('.VPSidebar').classList.contains('open')).toBe(false)
    expect(button.getAttribute('aria-expanded')).toBe('false')
  })

  it('closes them when the page changes, because the top bar stays', () => {
    get('.VPNavBarHamburger').click()
    forget()

    expect(get('#VPNavScreen').hidden).toBe(true)
    expect(get('.VPContent').inert).toBe(false)
  })

  it('opens and closes a section of the sidebar, but not at a link', () => {
    const section = get('.VPSidebarItem')
    get('.VPSidebarItem p').click()

    expect(section.classList.contains('collapsed')).toBe(true)
    expect(get('.caret').getAttribute('aria-expanded')).toBe('false')

    get('.caret').click()

    expect(section.classList.contains('collapsed')).toBe(false)

    get('.linked a').click()

    expect(get('.linked').classList.contains('collapsed')).toBe(false)
  })

  it.each([
    [
      'at a choice',
      (): void => {
        get('.items a').click()
      },
    ],
    [
      'outside it',
      (): void => {
        get('.VPContent').click()
      },
    ],
    [
      'when the focus leaves it',
      (): void => {
        get('#other').dispatchEvent(new FocusEvent('focusin', { bubbles: true }))
      },
    ],
  ])('closes the list of headings %s', (_, close) => {
    get('.VPLocalNavOutlineDropdown button').click()
    get('.items').click()

    expect(get('.items').hidden).toBe(false)

    close()

    expect(get('.items').hidden).toBe(true)
  })
})
