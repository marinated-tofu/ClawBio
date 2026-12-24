// The search box over a stand-in for Pagefind's index, and the ways to open it (site/client/search.ts, main.ts).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { forget, get, onDocument, press, resizer } from './page.ts'

const PAGEFIND = '/pagefind/pagefind.js'
const section = (title: string, url: string): { title: string; url: string; excerpt: string } => ({
  title,
  url,
  excerpt: `<mark>${title}</mark>`,
})
const result = (name: string): { data: () => Promise<object> } => ({
  data: vi.fn<() => Promise<object>>().mockResolvedValue({
    url: `/${name}.html`,
    meta: { title: name },
    sub_results: [section(name, `/${name}.html`), section('Part', `/${name}.html#part`), section('Third', '/x.html')],
  }),
})
const find = vi.fn<(text: string) => Promise<{ results: object[] } | null>>()
const index = { options: vi.fn<() => Promise<void>>().mockResolvedValue(), debouncedSearch: find }

const PAGE = `<button class="VPNavBarSearchButton"></button><textarea></textarea>
  <dialog class="VPLocalSearchBox"><input id="q"><button class="close">Close</button><output class="status"></output>
  <div class="search-results" id="list"></div></dialog><output id="cb-status"></output>`

const input = (): HTMLInputElement => document.querySelector('input') ?? document.createElement('input')
const dialog = (): HTMLDialogElement => document.querySelector('dialog') ?? document.createElement('dialog')

const type = async (text: string): Promise<void> => {
  input().value = text
  input().dispatchEvent(new Event('input'))
  await vi.dynamicImportSettled()
  await new Promise((resolve) => {
    setTimeout(resolve, 0)
  })
}
/** Opens it the way a reader does. */
const open = async (how: () => unknown): Promise<void> => {
  how()
  await vi.waitFor(() => {
    expect(dialog().open).toBe(true)
  })
}
/** Runs the page's script on a page that has just loaded. */
const start = async (html = PAGE): Promise<void> => {
  document.body.innerHTML = html
  vi.resetModules()
  await onDocument(() => import('../../site/client/main.ts'))
}

describe('the search box', () => {
  beforeEach(() => {
    vi.spyOn(HTMLElement.prototype, 'offsetWidth', 'get').mockReturnValue(1)
    // Pagefind finds nothing for no words.
    find.mockReset().mockImplementation(async (text) => {
      const results = await Promise.resolve(text === '' ? [] : [result('One'), result('Two')])
      return { results }
    })
    vi.doMock(PAGEFIND, () => index)
  })

  afterEach(() => {
    forget()
    vi.doUnmock(PAGEFIND)
  })

  it.each([
    ['its button', (): unknown => get('.VPNavBarSearchButton').dispatchEvent(new MouseEvent('click'))],
    ['Ctrl K', (): unknown => press('k', { ctrlKey: true })],
    ['Command K', (): unknown => press('K', { metaKey: true })],
    ['/', (): unknown => press('/')],
  ])('opens at %s, again and again', async (_, way) => {
    expect.hasAssertions()

    await start()
    await open(way)

    dialog().close()
    await open(way)

    expect(dialog().open).toBe(true)
  })

  it('stays closed at other keys, and at / while writing', async () => {
    expect.hasAssertions()

    await start()
    press('k')
    press('/', {}, get('textarea'))
    press('x')
    await vi.dynamicImportSettled()

    expect(dialog().open).toBe(false)
  })

  it('lists what it finds, moves with the arrows and opens the chosen result', async () => {
    expect.hasAssertions()

    await start()
    await open(() => press('/'))
    await type('one')
    const options = [...document.querySelectorAll<HTMLAnchorElement>('[role=option]')]

    expect(options.map((option) => [option.getAttribute('href'), get('.title', option).textContent])).toStrictEqual([
      ['/One', 'One'],
      ['/One#part', 'One › Part'],
      ['/Two', 'Two'],
      ['/Two#part', 'Two › Part'],
    ])
    expect(get('.excerpt').innerHTML).toBe('<mark>One</mark>')
    expect(get('.status').textContent).toBe('2 pages found')
    expect(options.map((option) => option.getAttribute('aria-selected'))).toStrictEqual(['true', null, null, null])

    press('ArrowDown', {}, input())

    expect(input().getAttribute('aria-activedescendant')).toBe(options[1]?.id)

    const click = vi.fn<(event: Event) => void>((event) => {
      event.preventDefault()
    })
    options[1]?.addEventListener('click', click)
    press('Enter', {}, input())

    expect(click).toHaveBeenCalledExactlyOnceWith(expect.any(Event))
    expect(dialog().open).toBe(false)
  })

  it.each([
    [1, '1 page found'],
    [0, 'No results for “x”'],
  ])('counts %i', async (count, text) => {
    expect.hasAssertions()

    find.mockResolvedValue({ results: [result('One')].slice(0, count) })
    await start()
    await open(() => press('/'))
    await type('x')

    expect(get('.status').textContent).toBe(text)
  })

  it('names a section alone on a page without a name', async () => {
    expect.hasAssertions()

    const data = vi.fn<() => Promise<object>>().mockResolvedValue({ meta: {}, sub_results: [section('B', '/a')] })
    find.mockResolvedValue({ results: [{ data }] })
    await start()
    await open(() => press('/'))
    await type('b')

    expect(get('.title').textContent).toBe('B')
  })

  it('keeps Tab in the box', async () => {
    expect.hasAssertions()

    await start()
    await open(() => press('/'))
    input().focus()
    press('Tab', {}, input())

    expect(document.activeElement).toBe(get('.close'))

    press('Tab', {}, get('.close'))

    expect(document.activeElement).toBe(input())
  })

  it('closes with its button and beside it', async () => {
    expect.hasAssertions()

    await start()
    await open(() => press('/'))
    get('.status').click()

    expect(dialog().open).toBe(true)

    get('.close').click()

    expect(dialog().open).toBe(false)

    await open(() => press('/'))
    press('k', { ctrlKey: true })
    dialog().click()

    expect(dialog().open).toBe(false)
  })

  it('has the words of the last search, and nothing for no words', async () => {
    expect.hasAssertions()

    sessionStorage.setItem('clawbio:search', 'last')
    await start()
    await open(() => press('/'))
    await vi.waitFor(() => {
      expect(get('.status').textContent).toBe('2 pages found')
    })
    await type(' ')

    expect(document.querySelectorAll('[role=option]')).toHaveLength(0)
    expect(input().getAttribute('aria-expanded')).toBe('false')
    expect(get('.status').textContent).toBe('')
  })

  it('leaves the list to a later search', async () => {
    expect.hasAssertions()

    await start()
    await open(() => press('/'))
    find.mockResolvedValue(null)
    await type('two')

    expect(get('.status').textContent).toBe('')
  })

  it('says when the index does not load', async () => {
    expect.hasAssertions()

    vi.doMock(PAGEFIND, () => ({ default: 1 }))
    await start()
    await open(() => press('/'))
    await type('two')

    expect(get('.status').textContent).toMatch(/^The search did not load/u)
  })

  it('says when it is not there', async () => {
    expect.hasAssertions()

    await start('<button class="VPNavBarSearchButton"></button><output id="cb-status"></output>')
    get('.VPNavBarSearchButton').click()
    await vi.waitFor(() => {
      expect(get('#cb-status').textContent).toMatch(/^The search did not load/u)
    })
  })

  it('takes the scrollers of a live part from what it writes anew', async () => {
    expect.hasAssertions()

    const resize = resizer()
    await start('<div class="cb-deck"><astro-island></astro-island></div>')
    get('astro-island').innerHTML = '<table tabindex="0"></table>'
    get('astro-island').dispatchEvent(new Event('astro:hydrate'))
    resize()

    expect(get('table').hasAttribute('tabindex')).toBe(false)
  })

  it('comes with the parts that rise in, on a page in bands', async () => {
    expect.hasAssertions()

    const revealOnScroll = vi.fn<(root: Document) => void>()
    vi.doMock('../../.vitepress/theme/scroll-reveal.ts', () => ({ revealOnScroll }))
    await start('<section class="cb-section"></section>')
    await vi.waitFor(() => {
      expect(revealOnScroll).toHaveBeenCalledExactlyOnceWith(document)
    })
    vi.doUnmock('../../.vitepress/theme/scroll-reveal.ts')
  })
})
