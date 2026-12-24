// The theme switch, the code blocks' controls, the tabs, the outline and the small helpers.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { appearance } from '../../site/client/appearance.ts'
import { codeGroups, codeText, copyButtons } from '../../site/client/code.ts'
import { announce, lockScroll } from '../../site/client/dom.ts'
import { current, outline } from '../../site/client/outline.ts'
import { placeOf, tabs } from '../../site/client/tabs.ts'
import { forget, frames, get, media, onDocument, press } from './page.ts'

const block = (lines: string, language = 'bash'): string =>
  `<div class="language-${language}"><button class="copy"></button><pre><code>${lines}</code></pre></div>`
const group = (id: string, key: string): string => `<div class="plugin-tabs" ${key}><div role="tablist">
  ${['A', 'B', 'C'].map((name, i) => `<button role="tab" id="${id}${name}" aria-controls="${id}${name}-panel" aria-selected="${String(i === 0)}">${name}</button>`).join('')}</div>
  ${['A', 'B', 'C'].map((name, i) => `<div role="tabpanel" id="${id}${name}-panel" ${i === 0 ? '' : 'hidden'}></div>`).join('')}</div>`
const open = (): string[] => [...document.querySelectorAll('[aria-selected=true]')].map((tab) => tab.id)

describe('the theme switch', () => {
  afterEach(forget)

  it('changes the colours, says which are on, and remembers', () => {
    document.documentElement.className = 'dark'
    document.body.innerHTML = '<button class="VPSwitchAppearance"></button><button class="VPSwitchAppearance"></button>'
    appearance()

    expect(get('button').getAttribute('aria-checked')).toBe('true')

    get('button').click()

    expect(document.documentElement.classList.contains('dark')).toBe(false)
    expect(localStorage.getItem('vitepress-theme-appearance')).toBe('light')
    expect([...document.querySelectorAll('button')].map((b) => b.getAttribute('aria-checked'))).toStrictEqual([
      'false',
      'false',
    ])
    expect(document.head.querySelector('style')).toBeNull()

    get('button').click()

    expect(localStorage.getItem('vitepress-theme-appearance')).toBe('dark')
  })
})

describe('a browser that stores nothing', () => {
  afterEach(forget)

  it('still changes the colours and the tabs', () => {
    vi.stubGlobal('localStorage', null)
    document.body.innerHTML = `<button class="VPSwitchAppearance"></button>${group('x', 'data-key="agent"')}`
    appearance()
    tabs()
    get('.VPSwitchAppearance').click()
    get('#xB').click()

    expect(document.documentElement.classList.contains('dark')).toBe(true)
    expect(document.head.querySelector('style')).toBeNull()
    expect(open()).toStrictEqual(['xB'])
  })
})

describe('code blocks', () => {
  afterEach(forget)

  it('copy the lines that a reader wants', () => {
    document.body.innerHTML = `${block('<span>$ npm i</span>\n\n<span class="diff remove">old</span>\n> two')}${block('$ stays', 'text')}<div class="empty"></div>`

    expect(codeText(get('.language-bash'))).toBe('npm i\ntwo')
    expect(codeText(get('.language-text'))).toBe('$ stays')
    expect(codeText(get('.empty'))).toBe('')
  })

  it('say that they were copied, or that the browser refused', async () => {
    expect.hasAssertions()

    vi.useFakeTimers()
    const writeText = vi.fn<(text: string) => Promise<void>>().mockResolvedValue()
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    document.body.innerHTML = `${block('ls')}<p>x</p>`
    await onDocument(copyButtons)
    get('p').click()
    get('.copy').click()
    await vi.advanceTimersByTimeAsync(10)

    expect(writeText).toHaveBeenCalledExactlyOnceWith('ls')
    expect(get('.copy').classList.contains('copied')).toBe(true)
    expect(get('#cb-status').textContent).toBe('Copied')

    await vi.advanceTimersByTimeAsync(2000)

    expect(get('.copy').classList.contains('copied')).toBe(false)
    expect(get('#cb-status').textContent).toBe('')

    writeText.mockRejectedValue(new Error('no'))
    get('.copy').click()
    await vi.advanceTimersByTimeAsync(10)

    expect(get('#cb-status').textContent).toBe('The browser did not allow the copy')
  })

  it('show the chosen version of a group', async () => {
    expect.hasAssertions()

    document.body.innerHTML = `<input id="other"><div class="vp-code-group"><div class="tabs"><input type="radio"><input type="radio" id="two"></div>
      <div class="blocks"><div class="active">1</div><div id="b">2</div></div></div>`
    await onDocument(codeGroups)
    get('#other').dispatchEvent(new Event('change', { bubbles: true }))
    get('#two').dispatchEvent(new Event('change', { bubbles: true }))

    expect([...document.querySelectorAll('.blocks > .active')].map((el) => el.id)).toStrictEqual(['b'])
  })
})

describe('tabs', () => {
  beforeEach(() => {
    document.body.innerHTML = group('x', 'data-key="agent"') + group('y', 'data-key="agent"') + group('z', '')
  })

  afterEach(forget)

  it('with one key open together, and stay chosen on the next page', () => {
    vi.stubGlobal('scrollBy', vi.fn<() => void>())
    tabs()
    get('#xB').click()

    expect(open()).toStrictEqual(['xB', 'yB', 'zA'])
    expect(get('#xB-panel').hidden).toBe(false)
    expect(get('#xA').tabIndex).toBe(-1)

    get('#xA').click()
    get('#xC').click()
    document.body.innerHTML = group('n', 'data-key="agent"')
    tabs()

    expect(open()).toStrictEqual(['nC'])
  })

  it('move with the arrows, Home and End', () => {
    tabs()
    get('#zA').focus()
    press('ArrowLeft', {}, get('#zA'))

    expect(open()).toContain('zC')
    expect(document.activeElement).toBe(get('#zC'))

    press('Home', {}, get('#zC'))
    press('x', {}, get('#zA'))
    get('.plugin-tabs [role=tablist]').click()

    expect(open()).toStrictEqual(['xA', 'yA', 'zA'])
    expect([placeOf('End', 0, 3), placeOf('ArrowRight', 2, 3), placeOf('Tab', 0, 3)]).toStrictEqual([2, 0, undefined])
  })

  it('open the first one when what the browser remembers is of no use', () => {
    localStorage.setItem('vitepress:tabsSharedState', 'not JSON')
    tabs()
    localStorage.setItem('vitepress:tabsSharedState', '{"agent":"Gone","other":1}')
    tabs()

    expect(open()).toStrictEqual(['xA', 'yA', 'zA'])
  })
})

describe('the list of headings', () => {
  afterEach(forget)

  it('names the heading that the reader is at', () => {
    const places = [
      { id: 'a', top: 100 },
      { id: 'b', top: 500 },
    ]

    expect([current(places, 0, false), current(places, 50, false)]).toStrictEqual([undefined, undefined])
    expect([current(places, 120, false), current(places, 120, true)]).toStrictEqual(['a', 'b'])
  })

  it('marks it, and follows it', () => {
    frames()
    const query = media(true)
    document.body.innerHTML = `<div class="VPDocAsideOutline"><div class="outline-marker"></div><div class="outline-title"></div>
      <a class="outline-link" href="#a">A</a><a class="outline-link" href="#gone">B</a></div><h2 id="a">A</h2>`
    const seen = vi.spyOn(Element.prototype, 'scrollIntoView')
    outline()
    vi.stubGlobal('scrollY', 5)
    dispatchEvent(new Event('scroll'))

    expect(get('.outline-link').classList.contains('active')).toBe(true)
    expect(get('.outline-marker').style.opacity).toBe('1')
    expect(seen).toHaveBeenCalledExactlyOnceWith({ block: 'nearest', behavior: 'auto' })

    vi.stubGlobal('scrollY', 0)
    dispatchEvent(new Event('scroll'))

    expect(document.querySelector('.outline-link.active')).toBeNull()

    query.change(false)
    dispatchEvent(new Event('scroll'))

    expect(get('.outline-marker').style.opacity).toBe('0')
  })

  it('is not on every page', () => {
    document.body.innerHTML = '<div class="VPDocAsideOutline"><div class="outline-marker"></div></div>'

    expect(() => {
      outline()
    }).not.toThrow()
  })
})

describe('helpers', () => {
  afterEach(forget)

  it('keep the room of the scrollbar while the page is locked', () => {
    vi.stubGlobal('innerWidth', 5000)
    lockScroll(true)

    expect(document.documentElement.style.scrollbarGutter).toBe('stable')

    lockScroll(false)

    expect(document.documentElement.style.scrollbarGutter).toBe('')
  })

  it('say things in one status region', () => {
    document.body.innerHTML = ''
    announce('One')
    announce('Two')

    expect([...document.querySelectorAll('[role=status]')].map((el) => el.textContent)).toStrictEqual(['Two'])
  })
})
