// The controls that src/scripts/page.ts works on every page, on small copies of what the build writes.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { forget, get, load, press, resizer } from './page.ts'
import { beforePaint } from '../../src/scripts/before-paint.ts'

const block = (code: string, language: string): string =>
  `<div class="code-block" data-lang="${language}"><button class="copy"><i></i></button><pre>${code}</pre></div>`
const TABS = `<div class="tabs"><div role="tablist">${['A', 'B', 'C']
  .map(
    (name, i) =>
      `<button role="tab" id="${name}" aria-controls="p${name}" aria-selected="${String(i === 0)}"></button>`,
  )
  .join('')}</div>${['A', 'B', 'C'].map((name) => `<div role="tabpanel" id="p${name}"></div>`).join('')}</div>`
const said = (): string => get('#said').textContent
const isDark = (): boolean => document.documentElement.classList.contains('dark')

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

    expect(isDark()).toBe(true)
  })
})

describe('the theme switch', () => {
  afterEach(forget)

  it('changes the colours, says which are on, and remembers', async () => {
    expect.hasAssertions()

    document.documentElement.className = 'dark'
    await load('<button class="theme"></button><button class="theme"></button>')

    expect(get('.theme').getAttribute('aria-checked')).toBe('true')

    get('.theme').click()

    expect(isDark()).toBe(false)
    expect(localStorage.getItem('theme')).toBe('light')
    expect([...document.querySelectorAll('.theme')].map((b) => b.getAttribute('aria-checked'))).toStrictEqual([
      'false',
      'false',
    ])
    expect(document.head.querySelector('style')).toBeNull()

    get('.theme').click()

    expect(localStorage.getItem('theme')).toBe('dark')
  })

  it('works in a browser that stores nothing', async () => {
    expect.hasAssertions()

    vi.stubGlobal('localStorage', null)
    await load('<button class="theme"></button>')
    get('.theme').click()

    expect(isDark()).toBe(true)
  })
})

describe('a dialog', () => {
  afterEach(forget)

  const PAGE = `<button data-opens="sections"></button><aside><nav id="section-pages"><a href="#a">A</a></nav></aside>
    <dialog id="sections"><p></p><button data-closes></button></dialog>`

  it('borrows the list of pages from beside the text, and gives it back', async () => {
    expect.hasAssertions()

    await load(PAGE)
    get('[data-opens]').click()

    expect(get('dialog').hasAttribute('open')).toBe(true)
    expect(document.querySelector('dialog #section-pages')).not.toBeNull()

    get('dialog p').click()

    expect(get('dialog').hasAttribute('open')).toBe(true)

    get('dialog a').click()

    expect(get('dialog').hasAttribute('open')).toBe(false)
    expect(document.querySelector('aside #section-pages')).not.toBeNull()
  })

  it.each(['[data-closes]', 'dialog'])('closes at a click on %s', async (where) => {
    expect.hasAssertions()

    await load(PAGE)
    get('[data-opens]').click()
    get(where).click()

    expect(get('dialog').hasAttribute('open')).toBe(false)
  })
})

describe('a code block', () => {
  afterEach(forget)

  it.each([
    ['bash', '$ npm i\n> two', 'npm i\ntwo'],
    ['text', '$ stays', '$ stays'],
  ])('in %s copies what a reader wants of it', async (language, code, copied) => {
    expect.hasAssertions()

    vi.useFakeTimers()
    const writeText = vi.fn<(text: string) => Promise<void>>().mockResolvedValue()
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    await load(block(code.replace('>', '&gt;'), language))
    get('.copy').click()
    await vi.advanceTimersByTimeAsync(10)

    expect(writeText).toHaveBeenCalledExactlyOnceWith(copied)
    expect([get('.copy').className, said()]).toStrictEqual(['copy copied', 'Copied'])

    await vi.advanceTimersByTimeAsync(2000)

    expect([get('.copy').className, said()]).toStrictEqual(['copy', ''])
  })

  it('says when the browser refuses', async () => {
    expect.hasAssertions()

    vi.stubGlobal('navigator', { clipboard: { writeText: () => Promise.reject(new Error('no')) } })
    await load(block('ls', 'bash'))
    get('.copy').click()
    await vi.waitFor(() => {
      expect(said()).toBe('The browser did not allow the copy')
    })
  })

  it('copies code of no named language as it is', async () => {
    expect.hasAssertions()

    const writeText = vi.fn<(text: string) => Promise<void>>(() => Promise.resolve())
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    await load('<div class="code-block"><button class="copy"></button><pre>$ ls</pre></div>')
    get('.copy').click()
    await vi.waitFor(() => {
      expect(said()).toBe('Copied')
    })

    expect(writeText).toHaveBeenCalledExactlyOnceWith('$ ls')
  })
})

describe('tabs', () => {
  afterEach(forget)

  it('show the panel of the chosen one', async () => {
    expect.hasAssertions()

    await load(TABS)
    get('#B').click()

    expect(open()).toStrictEqual(['B'])
    expect([get('#pA').hidden, get('#pB').hidden]).toStrictEqual([true, false])
    expect([get('#A').tabIndex, get('#B').tabIndex]).toStrictEqual([-1, 0])
  })

  it.each([
    ['A', 'ArrowLeft', 'C'],
    ['C', 'ArrowRight', 'A'],
    ['B', 'Home', 'A'],
    ['A', 'End', 'C'],
    ['A', 'x', 'A'],
  ])('go from %s with %s to %s', async (from, key, to) => {
    expect.hasAssertions()

    await load(TABS)
    get(`#${from}`).click()
    press(key, {}, get(`#${from}`))

    expect(open()).toStrictEqual([to])
    expect(document.activeElement?.id).toBe(to)
  })
})

describe('the list of headings in a narrow window', () => {
  afterEach(forget)

  it.each([
    ['a choice in it', (): unknown => get('.list a').dispatchEvent(new MouseEvent('click', { bubbles: true }))],
    ['a click beside it', (): unknown => get('main').dispatchEvent(new MouseEvent('click', { bubbles: true }))],
    ['Escape', (): unknown => press('Escape')],
  ])('closes at %s', async (_, close) => {
    expect.hasAssertions()

    await load(
      '<div class="page-bar"><details open><summary></summary><div class="list"><p></p><a href="#a">A</a></div></details></div><main></main>',
    )
    get('.list p').click()

    expect(get('details').hasAttribute('open')).toBe(true)

    close()

    expect(get('details').hasAttribute('open')).toBe(false)
  })
})

describe('what scrolls sideways', () => {
  afterEach(forget)

  it('takes the focus only while there is something to scroll, also in a part that comes alive later', async () => {
    expect.hasAssertions()

    const watched: Element[] = []
    const resize = resizer(watched)
    await load('<div class="prose"><pre style="overflow: auto"><code></code></pre><astro-island></astro-island></div>')
    resize()

    expect(get('pre').hasAttribute('tabindex')).toBe(false)

    Object.defineProperty(get('pre'), 'scrollWidth', { value: 900 })
    get('astro-island').innerHTML = '<table></table>'
    get('astro-island').dispatchEvent(new Event('astro:hydrate'))
    resize()

    expect(get('pre').getAttribute('tabindex')).toBe('0')
    expect(get('table').hasAttribute('tabindex')).toBe(false)
    // The page's own code is watched once: itself and what is in it.
    expect(watched.filter((el) => el === get('pre'))).toHaveLength(1)
  })
})

describe('the parts of a page in bands', () => {
  const revealOnScroll = vi.fn<(root: Document) => void>()

  beforeEach(() => {
    vi.doMock('../../src/scripts/scroll-reveal.ts', () => ({ revealOnScroll }))
  })

  afterEach(forget)

  it('rise in as it scrolls', async () => {
    expect.hasAssertions()

    await load('<section class="cb-section"></section>')
    await vi.waitFor(() => {
      expect(revealOnScroll).toHaveBeenCalledExactlyOnceWith(document)
    })
    vi.doUnmock('../../src/scripts/scroll-reveal.ts')
  })
})

describe('"On this page"', () => {
  afterEach(forget)

  let below = 500
  /** Where a heading is: the second one is further down. */
  function place(this: Element): DOMRect {
    return new DOMRect(0, this.id === 'c' ? below : 0)
  }
  const scroll = (y: number, distance: number): string | undefined => {
    below = distance
    vi.stubGlobal('scrollY', y)
    dispatchEvent(new Event('scroll'))
    return document.querySelector('.outline .active')?.textContent
  }

  it('marks the heading that the reader is at, and follows it', async () => {
    expect.hasAssertions()

    vi.stubGlobal('scrollY', 0)
    vi.stubGlobal('innerHeight', 100)
    Object.defineProperty(document.documentElement, 'scrollHeight', { value: 1000, configurable: true })
    HTMLElement.prototype.checkVisibility = () => true
    vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(place)
    const follow = vi.spyOn(Element.prototype, 'scrollIntoView')
    await load(`<nav class="outline"><p></p><i class="marker"></i><ul>
      <li><a href="#a">A</a></li><li><a href="#gone">B</a></li><li><a href="#c">C</a></li></ul></nav>
      <h2 id="a"></h2><h2 id="c" style="scroll-margin-top: 0px"></h2>`)

    expect(scroll(5, 500)).toBe('A')
    expect(get('.marker').style.opacity).toBe('1')
    expect(follow).toHaveBeenCalledExactlyOnceWith({ block: 'nearest' })
    expect(scroll(50, 4)).toBe('C')
    expect(scroll(5, 500)).toBe('A')
    expect(scroll(900, 500)).toBe('C')
    expect(scroll(0, 500)).toBeUndefined()
    expect(get('.marker').style.opacity).toBe('0')
  })
})
