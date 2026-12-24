// The top bar: what fits in it, its line, and the bar under it (site/client/top-bar.ts).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { topBar } from '../../site/client/top-bar.ts'
import { forget, get, media, resizer, size } from './page.ts'

const hidden = (selector: string): unknown[] =>
  [...document.querySelectorAll<HTMLElement>(selector)].map((el) => el.hidden)

describe('the bar', () => {
  let resize = resizer()

  beforeEach(() => {
    resize = resizer()
    vi.stubGlobal('scrollY', 0)
    Object.defineProperty(document, 'fonts', { value: new EventTarget(), configurable: true })
    document.body.innerHTML = `<div class="VPNavBar"><nav class="VPNavBarMenu"><div class="list"><ul><li>A</li><li>B</li></ul>
      <div class="VPNavBarAppearance"></div></div></nav><div class="VPNavBarExtra" hidden>
      <p class="VPMenuLink">A</p><p class="VPMenuLink">B</p><div class="group"><i class="VPSwitch"></i></div></div></div>
      <div class="VPLocalNav empty fixed" hidden><div class="VPLocalNavOutlineDropdown"><button></button></div></div>`
    // Each part is 50 wide.
    Object.defineProperty(get('.list'), 'offsetWidth', {
      get: () => document.querySelectorAll('.VPNavBarMenu :is(li, .VPNavBarAppearance):not([hidden])').length * 50,
    })
  })

  afterEach(forget)

  it.each([
    ['everything', 150, [false, false, false], [true, true, true], true],
    ['all but the switch', 120, [false, false, true], [true, true, false], false],
    ['the first section', 60, [false, true, true], [true, false, false], false],
    ['nothing', 10, [true, true, true], [false, false, false], false],
  ])('has %s, and the rest in its menu', (_, room, own, copies, noMenu) => {
    size('.VPNavBarMenu', room)
    topBar()
    resize()

    expect(hidden('.VPNavBarMenu li, .VPNavBarAppearance')).toStrictEqual(own)
    expect(hidden('.VPMenuLink, .group')).toStrictEqual(copies)
    expect(get('.VPNavBarExtra').hidden).toBe(noMenu)
  })

  it('has a line under it, and the way back to the top, once the page has scrolled', () => {
    Object.defineProperty(get('.VPNavBar'), 'offsetHeight', { value: 64 })
    topBar()

    expect(get('.VPNavBar').classList.contains('top')).toBe(true)

    vi.stubGlobal('scrollY', 20)
    dispatchEvent(new Event('scroll'))

    expect(get('.VPNavBar').classList.contains('top')).toBe(false)
    expect(get('.VPLocalNav').hidden).toBe(true)

    vi.stubGlobal('scrollY', 64)
    dispatchEvent(new Event('scroll'))

    expect(get('.VPLocalNav').hidden).toBe(false)
  })

  it.each([
    ['smooth', false],
    ['auto', true],
  ])('goes back to the top: %s', (behavior, isStill) => {
    media(isStill)
    const to = vi.fn<() => void>()
    vi.stubGlobal('scrollTo', to)
    document.querySelector('.VPNavBar')?.remove()
    topBar()
    get('.VPLocalNav button').click()

    expect(to).toHaveBeenCalledExactlyOnceWith({ top: 0, behavior })
  })
})
