// The search box over a stand-in for Pagefind's index, and the ways to open it (site/client/search.ts, main.ts).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { countText, hitsOf } from '../../site/client/search.ts'
import { forget, frames, get, media, onDocument, press } from './page.ts'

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
  <dialog class="VPLocalSearchBox"><form><input id="q"><button class="close">Esc</button></form><output></output></dialog>`

const input = (): HTMLInputElement => document.querySelector('input') ?? document.createElement('input')
const dialog = (): HTMLDialogElement => document.querySelector('dialog') ?? document.createElement('dialog')

describe('a result', () => {
  it('names the page and the section, and has the clean address', () => {
    expect(
      hitsOf({
        url: '/a.html',
        meta: { title: 'A' },
        sub_results: [section('A', '/a.html'), section('B', '/a.html#b')],
      }),
    ).toStrictEqual([
      { url: '/a', title: 'A', excerpt: '<mark>A</mark>' },
      { url: '/a#b', title: 'A › B', excerpt: '<mark>B</mark>' },
    ])
    expect(hitsOf({ url: '/a', meta: {}, sub_results: [section('B', '/a')] })[0]?.title).toBe('B')
  })

  it('is counted in words', () => {
    expect([countText('x', 0), countText('x', 1), countText('x', 2)]).toStrictEqual([
      'No results for “x”',
      '1 page found',
      '2 pages found',
    ])
  })
})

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
    media(true)
    frames()
    find.mockReset().mockResolvedValue({ results: [result('One'), result('Two')] })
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
  ])('opens at %s, with the focus in it', async (_, way) => {
    expect.hasAssertions()

    await start()
    await open(way)

    expect(document.activeElement).toBe(input())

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
    press('ArrowDown', {}, input())
    await type('one')

    expect(document.querySelectorAll('[role=option]')).toHaveLength(4)
    expect(get('output').textContent).toBe('2 pages found')
    expect(input().getAttribute('aria-activedescendant')).toBe('localsearch-item-0')

    press('ArrowUp', {}, input())

    expect(input().getAttribute('aria-activedescendant')).toBe('localsearch-item-3')

    press('ArrowDown', {}, input())
    const click = vi.fn<(event: Event) => void>((event) => {
      event.preventDefault()
    })
    get('.hit').addEventListener('click', click)
    press('Enter', {}, input())

    expect(click).toHaveBeenCalledExactlyOnceWith(expect.any(Event))
    expect(dialog().open).toBe(false)
  })

  it('keeps Tab in the box, and closes beside it', async () => {
    expect.hasAssertions()

    await start()
    await open(() => press('/'))
    press('Tab', {}, input())

    expect(document.activeElement).toBe(get('.close'))

    press('Tab', {}, get('.close'))
    press('a', {}, input())
    get('output').click()

    expect(document.activeElement).toBe(input())
    expect(dialog().open).toBe(true)

    dialog().click()

    expect(dialog().open).toBe(false)
  })

  it('has the words of the last search, and nothing for no words', async () => {
    expect.hasAssertions()

    sessionStorage.setItem('clawbio:search', 'last')
    await start()
    await open(() => press('/'))
    await vi.waitFor(() => {
      expect(get('output').textContent).toBe('2 pages found')
    })
    await type(' ')

    expect(document.querySelectorAll('[role=option]')).toHaveLength(0)
    expect(input().hasAttribute('aria-activedescendant')).toBe(false)
    expect(get('output').textContent).toBe('')
  })

  it('leaves the list to a later search', async () => {
    expect.hasAssertions()

    await start()
    await open(() => press('/'))
    find.mockResolvedValue(null)
    await type('two')

    expect(get('output').textContent).toBe('')
  })

  it('says when the index does not load', async () => {
    expect.hasAssertions()

    vi.doMock(PAGEFIND, () => ({ default: 1 }))
    await start()
    await open(() => press('/'))
    await type('two')

    expect(get('output').textContent).toMatch(/^The search did not load/u)
  })

  it('does nothing on a page without a box', async () => {
    expect.hasAssertions()

    document.querySelector('#cb-status')?.remove()
    await start('<button class="VPNavBarSearchButton"></button>')
    get('.VPNavBarSearchButton').click()
    await vi.dynamicImportSettled()

    expect(document.querySelector('#cb-status')).toBeNull()
  })

  it('says when its own code does not load', async () => {
    expect.hasAssertions()

    vi.doMock('../../site/client/search.ts', () => ({}))
    await start()
    get('.VPNavBarSearchButton').click()
    await vi.waitFor(() => {
      expect(get('#cb-status').textContent).toMatch(/^The search did not load/u)
    })
    vi.doUnmock('../../site/client/search.ts')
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
