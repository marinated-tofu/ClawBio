// The theme switch, the code blocks' controls, the tabs, the outline and the small helpers.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { appearance } from '../../site/client/appearance.ts'
import { codeBlocks, codeText } from '../../site/client/code.ts'
import { outline } from '../../site/client/outline.ts'
import { tabs } from '../../site/client/tabs.ts'
import { forget, get, onDocument, press } from './page.ts'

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
  beforeEach(() => {
    document.body.innerHTML = ''
  })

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
    document.body.innerHTML = `${block('ls')}<output id="cb-status"></output>`
    await onDocument(codeBlocks)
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

    document.body.innerHTML = `<div class="vp-code-group"><div class="tabs"><input type="radio"><input type="radio" id="two"></div>
      <div class="blocks"><div class="active">1</div><div id="b">2</div></div></div>`
    await onDocument(codeBlocks)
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

    expect(open()).toStrictEqual(['xA', 'yA', 'zA'])

    press('End', {}, get('#zA'))

    expect(open()).toContain('zC')

    press('ArrowRight', {}, get('#zC'))

    expect(open()).toContain('zA')
  })

  it('open the first one when what the browser remembers is of no use', () => {
    localStorage.setItem('clawbio:tabs:agent', 'Gone')
    tabs()

    expect(open()).toStrictEqual(['xA', 'yA', 'zA'])
  })
})

/** The marked entry of the list; scrolls so far, with the second heading that far under the window's edge. */
const active = (): Element | null => document.querySelector('.outline-link.active')
const at = (y: number, below: number): void => {
  vi.stubGlobal('scrollY', y)
  get('#c').getBoundingClientRect = () => new DOMRect(0, below)
  dispatchEvent(new Event('scroll'))
}

describe('the list of headings', () => {
  afterEach(forget)

  it('marks the heading that the reader is at, and follows it', () => {
    document.body.innerHTML = `<div class="aside-container"><div class="VPDocAsideOutline"><div class="outline-marker"></div>
      <a class="outline-link" href="#a">A</a><a class="outline-link" href="#gone">B</a><a class="outline-link" href="#c">C</a></div></div>
      <h2 id="a">A</h2><h2 id="c">C</h2>`
    const [first, , last] = document.querySelectorAll('.outline-link')
    vi.stubGlobal('scrollY', 0)
    vi.stubGlobal('innerHeight', 100)
    Object.defineProperty(document.documentElement, 'scrollHeight', { value: 1000, configurable: true })
    HTMLElement.prototype.checkVisibility = () => true
    const seen = vi.spyOn(Element.prototype, 'scrollIntoView')
    outline()
    at(5, 500)

    expect(active()).toBe(first)
    expect(get('.outline-marker').style.opacity).toBe('1')
    expect(seen).toHaveBeenCalledExactlyOnceWith({ block: 'nearest' })

    at(50, 4)

    expect(active()).toBe(last)

    at(5, 500)
    at(900, 500)

    expect(active()).toBe(last)

    at(0, 500)

    expect(active()).toBeNull()
    expect(get('.outline-marker').style.opacity).toBe('0')
  })
})
