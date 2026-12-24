// The top bar: what fits in it, its "More options" menu, its line and the skip link (site/client/top-bar.ts).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { fit, skipLink, topBar, topOfPage } from '../../site/client/top-bar.ts'
import { forget, frames, get, media, onDocument, press } from './page.ts'

const size = (selector: string, width: number): void => {
  for (const el of document.querySelectorAll(selector)) {
    Object.defineProperty(el, 'offsetWidth', { value: width, configurable: true })
    Object.defineProperty(el, 'clientWidth', { value: width, configurable: true })
  }
}

const point = (type: string, on: HTMLElement, pointerType = 'mouse'): void => {
  on.dispatchEvent(new PointerEvent(type, { pointerType, bubbles: true }))
}

describe('what fits', () => {
  const bar = { items: [100, 100, 100], appearance: 50, social: 50, more: 40 }

  it.each([
    ['everything, without the menu', 400, { items: 3, appearance: true, social: true }],
    ['all but the GitHub link', 395, { items: 3, appearance: true, social: false }],
    ['only the sections', 345, { items: 3, appearance: false, social: false }],
    ['the first sections', 245, { items: 2, appearance: false, social: false }],
    ['nothing', 60, { items: 0, appearance: false, social: false }],
  ])('%s', (_, room, result) => {
    expect(fit({ ...bar, room })).toStrictEqual(result)
  })
})

describe('the bar', () => {
  let sizes: { resize: () => void }

  beforeEach(() => {
    sizes = frames()
    document.body.innerHTML = `<div class="VPNavBar"><div class="content-body"><div class="search"></div>
      <nav class="VPNavBarMenu"><ul><li>A</li><li>B</li></ul></nav><div class="VPNavBarAppearance"></div>
      <div class="VPNavBarSocialLinks"></div><div class="VPNavBarExtra" hidden><button aria-expanded="false"></button>
      <div class="group"><p class="VPMenuLink">A</p><p class="VPMenuLink">B</p></div><div class="group"></div><div class="group"></div></div></div></div>
      <a class="VPSkipLink" href="#VPContent"></a><main id="VPContent"></main>`
    size('.VPNavBarMenu li, .VPNavBarAppearance, .VPNavBarSocialLinks, .search', 50)
    size('.content-body', 400)
  })

  afterEach(forget)

  it('moves what it has no room for into its menu', async () => {
    expect.hasAssertions()

    media(true)
    await onDocument(topBar)
    sizes.resize()

    expect(get('.VPNavBarExtra').hidden).toBe(true)

    size('.content-body', 210)
    sizes.resize()

    expect(get('.VPNavBarExtra').hidden).toBe(false)
    expect([...document.querySelectorAll('li')].map((li) => li.className)).toStrictEqual(['', 'collapsed'])
    expect([...document.querySelectorAll<HTMLElement>('.VPMenuLink')].map((p) => p.hidden)).toStrictEqual([true, false])
    expect(get('.VPNavBarSocialLinks').classList.contains('collapsed')).toBe(true)
  })

  it('leaves everything in place on a phone', async () => {
    expect.hasAssertions()

    media(false)
    await onDocument(topBar)
    size('.content-body', 10)
    sizes.resize()

    expect(get('.VPNavBarExtra').hidden).toBe(true)
  })

  it('opens the menu at a click or under the mouse, and closes it outside or with Escape', async () => {
    expect.hasAssertions()

    media(true)
    await onDocument(topBar)
    const button = get('.VPNavBarExtra button')
    const isOpen = (): boolean => button.getAttribute('aria-expanded') === 'true'
    button.click()

    expect(isOpen()).toBe(true)

    button.click()

    expect(isOpen()).toBe(false)

    point('pointerenter', button, 'touch')

    expect(isOpen()).toBe(false)

    point('pointerenter', button)
    button.click()

    expect(isOpen()).toBe(true)

    point('pointerleave', get('.VPNavBarExtra'), 'touch')
    point('pointerdown', get('.VPMenuLink'))

    expect(isOpen()).toBe(true)

    point('pointerleave', get('.VPNavBarExtra'))

    expect(isOpen()).toBe(false)

    button.click()
    button.focus()
    press('Escape')
    press('Escape')

    expect(document.activeElement).toBe(button)
    expect(isOpen()).toBe(false)

    button.click()
    get('.VPSkipLink').focus()
    press('Escape')

    expect(isOpen()).toBe(false)
  })

  it('has a line under it once the page has scrolled', () => {
    vi.stubGlobal('scrollY', 0)
    topOfPage()

    expect(get('.VPNavBar').classList.contains('top')).toBe(true)

    vi.stubGlobal('scrollY', 20)
    dispatchEvent(new Event('scroll'))

    expect(get('.VPNavBar').classList.contains('top')).toBe(false)
  })

  it('shows a bar with only "Return to top" once the page has scrolled past the top bar', () => {
    document.body.insertAdjacentHTML('beforeend', '<div class="VPLocalNav empty fixed" hidden></div>')
    Object.defineProperty(get('.VPNavBar'), 'offsetHeight', { value: 64 })
    vi.stubGlobal('scrollY', 63)
    topOfPage()

    expect(get('.VPLocalNav').hidden).toBe(true)

    vi.stubGlobal('scrollY', 64)
    dispatchEvent(new Event('scroll'))

    expect(get('.VPLocalNav').hidden).toBe(false)
  })

  it('moves the focus with the skip link', () => {
    skipLink()
    get('.VPSkipLink').click()

    expect(document.activeElement).toBe(get('#VPContent'))

    get('#VPContent').blur()

    expect(get('#VPContent').hasAttribute('tabindex')).toBe(false)

    get('#VPContent').remove()
    get('.VPSkipLink').click()
    get('.VPNavBar').remove()

    expect(() => {
      topBar()
    }).not.toThrow()
  })
})
