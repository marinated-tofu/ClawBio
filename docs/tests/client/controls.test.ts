import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { appearance } from '../../src/scripts/appearance.ts'
import { codeText } from '../../src/scripts/code.ts'
import { outline } from '../../src/scripts/outline.ts'
import { tabs } from '../../src/scripts/tabs.ts'
import { beforePaint } from '../../src/scripts/before-paint.ts'
import { forget, get, load, press, resizer, signal } from './page.ts'

const block = (lines: string, language = 'bash'): string =>
  `<div class="language-${language}"><button class="copy"></button><pre><code>${lines}</code></pre></div>`
const group = (id: string): string => `<div class="plugin-tabs"><div role="tablist">
  ${['A', 'B', 'C'].map((name, i) => `<button role="tab" id="${id}${name}" aria-controls="${id}${name}-panel" aria-selected="${String(i === 0)}">${name}</button>`).join('')}</div>
  ${['A', 'B', 'C'].map((name, i) => `<div role="tabpanel" id="${id}${name}-panel" ${i === 0 ? '' : 'hidden'}></div>`).join('')}</div>`
const open = (): string[] => [...document.querySelectorAll('[aria-selected=true]')].map((tab) => tab.id)

describe('the first paint', () => {
  afterEach(forget)

  it.each([
    [null, 'Win32', 'js dark'],
    ['light', 'MacIntel', 'js mac'],
  ])('has the colours that the reader chose (%s) and the keys of their %s', (theme, platform, classes) => {
    localStorage.setItem('theme', String(theme))
    vi.stubGlobal('navigator', { platform })
    beforePaint()

    expect(document.documentElement.className).toBe(classes)
  })

  it('is dark where the browser keeps nothing', () => {
    vi.stubGlobal('localStorage', null)
    beforePaint()

    expect(document.documentElement.classList.contains('dark')).toBe(true)
  })
})

describe('the theme switch', () => {
  afterEach(forget)

  it('changes the colours, says which are on, and remembers', () => {
    document.documentElement.className = 'dark'
    document.body.innerHTML = '<button class="VPSwitchAppearance"></button><button class="VPSwitchAppearance"></button>'
    appearance(signal())

    expect(get('button').getAttribute('aria-checked')).toBe('true')

    get('button').click()

    expect(document.documentElement.classList.contains('dark')).toBe(false)
    expect(localStorage.getItem('theme')).toBe('light')
    expect([...document.querySelectorAll('button')].map((b) => b.getAttribute('aria-checked'))).toStrictEqual([
      'false',
      'false',
    ])
    expect(document.head.querySelector('style')).toBeNull()

    get('button').click()

    expect(localStorage.getItem('theme')).toBe('dark')
  })
})

describe('a browser that stores nothing', () => {
  afterEach(forget)

  it('still changes the colours and the tabs', () => {
    vi.stubGlobal('localStorage', null)
    document.body.innerHTML = `<button class="VPSwitchAppearance"></button>${group('x')}`
    appearance(signal())
    tabs(signal())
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
    await load(block('ls'))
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

    await load(`<div class="vp-code-group"><div class="tabs"><input type="radio"><input type="radio" id="two"></div>
      <div class="blocks"><div class="active">1</div><div id="b">2</div></div></div>`)
    get('#two').dispatchEvent(new Event('change', { bubbles: true }))

    expect([...document.querySelectorAll('.blocks > .active')].map((el) => el.id)).toStrictEqual(['b'])
  })
})

describe('tabs', () => {
  beforeEach(() => {
    document.body.innerHTML = group('x') + group('z')
  })

  afterEach(forget)

  it('show the panel of the chosen one, where they were on the screen', () => {
    const scroll = vi.fn<() => void>()
    vi.stubGlobal('scrollBy', scroll)
    tabs(signal())
    get('#xB').click()

    expect(open()).toStrictEqual(['xB', 'zA'])
    expect([get('#xA-panel').hidden, get('#xB-panel').hidden]).toStrictEqual([true, false])
    expect([get('#xA').tabIndex, get('#xB').tabIndex]).toStrictEqual([-1, 0])
    expect(scroll).toHaveBeenCalledExactlyOnceWith({ top: 0, behavior: 'instant' })
  })

  it('move with the arrows, Home and End', () => {
    tabs(signal())
    get('#zA').focus()
    press('ArrowLeft', {}, get('#zA'))

    expect(open()).toContain('zC')
    expect(document.activeElement).toBe(get('#zC'))

    press('Home', {}, get('#zC'))
    press('x', {}, get('#zA'))

    expect(open()).toStrictEqual(['xA', 'zA'])

    press('End', {}, get('#zA'))

    expect(open()).toContain('zC')

    press('ArrowRight', {}, get('#zC'))

    expect(open()).toContain('zA')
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
    outline(signal())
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

describe('what scrolls sideways', () => {
  afterEach(forget)

  it('takes the focus only while there is something to scroll, also in a part that comes alive later', async () => {
    expect.hasAssertions()

    const watched: Element[] = []
    const ended = vi.fn<() => void>()
    const resize = resizer(watched, ended)
    await load('<div class="vp-doc"><pre style="overflow: auto"><code></code></pre><astro-island></astro-island></div>')
    resize()

    expect(get('pre').hasAttribute('tabindex')).toBe(false)

    Object.defineProperty(get('pre'), 'scrollWidth', { value: 900 })
    get('astro-island').innerHTML = '<table data-scroller></table>'
    get('astro-island').dispatchEvent(new Event('astro:hydrate'))
    resize()

    expect(get('pre').getAttribute('tabindex')).toBe('0')
    expect(get('table').hasAttribute('tabindex')).toBe(false)
    expect(watched).toContain(get('table'))
    expect(watched.filter((el) => el === get('pre'))).toHaveLength(1)

    document.dispatchEvent(Object.assign(new Event('astro:before-swap'), { newDocument: document }))

    expect(ended).toHaveBeenCalledWith()
  })
})

describe('the parts of a page in bands', () => {
  const revealOnScroll = vi.fn<(root: ParentNode) => void>()

  beforeEach(() => {
    vi.doMock(import('../../src/scripts/scroll-reveal.ts'), () => ({ revealOnScroll }))
  })

  afterEach(forget)

  it('rise in as it scrolls', async () => {
    expect.hasAssertions()

    await load('<section class="cb-section"></section>')
    await vi.waitFor(() => {
      expect(revealOnScroll).toHaveBeenCalledExactlyOnceWith(document, expect.any(AbortSignal))
    })
    vi.doUnmock('../../src/scripts/scroll-reveal.ts')
  })
})
