import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { forget, get, load, press } from './page.ts'

const PAGEFIND = '/preview/pagefind/pagefind.js'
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

const PAGE = `<button class="VPNavBarSearchButton"></button>
  <dialog class="VPLocalSearchBox"><input id="q"><button class="close">Close</button><output class="status"></output>
  <div class="search-results" id="list"></div></dialog>`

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
const open = async (how: () => unknown): Promise<void> => {
  how()
  await vi.waitFor(() => {
    expect(dialog().open).toBe(true)
  })
}

describe('the search box', () => {
  beforeEach(() => {
    vi.spyOn(HTMLElement.prototype, 'offsetWidth', 'get').mockReturnValue(1)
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
    [
      'its button',
      (): void => {
        get('.VPNavBarSearchButton').click()
      },
    ],
    [
      'Ctrl K',
      (): void => {
        press('k', { ctrlKey: true })
      },
    ],
    [
      'Command K',
      (): void => {
        press('K', { metaKey: true })
      },
    ],
  ])('opens at %s, again and again', async (_, way) => {
    expect.hasAssertions()

    await load(PAGE)
    await open(way)

    dialog().close()
    await open(way)

    expect(dialog().open).toBe(true)
  })

  it('stays closed at a key alone: one key by itself must not do anything (WCAG 2.1.4)', async () => {
    expect.hasAssertions()

    await load(PAGE)
    press('k')
    press('/')
    press('x')
    await vi.dynamicImportSettled()

    expect(dialog().open).toBe(false)
  })

  it('lists what it finds, moves with the arrows and opens the chosen result', async () => {
    expect.hasAssertions()

    await load(PAGE)
    await open(() => press('k', { ctrlKey: true }))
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
    await load(PAGE)
    await open(() => press('k', { ctrlKey: true }))
    await type('x')

    expect(get('.status').textContent).toBe(text)
  })

  it('names a section alone on a page without a name', async () => {
    expect.hasAssertions()

    const data = vi.fn<() => Promise<object>>().mockResolvedValue({ meta: {}, sub_results: [section('B', '/a')] })
    find.mockResolvedValue({ results: [{ data }] })
    await load(PAGE)
    await open(() => press('k', { ctrlKey: true }))
    await type('b')

    expect(get('.title').textContent).toBe('B')
  })

  it('keeps Tab in the box', async () => {
    expect.hasAssertions()

    await load(PAGE)
    await open(() => press('k', { ctrlKey: true }))
    input().focus()
    press('Tab', {}, input())

    expect(document.activeElement).toBe(get('.close'))

    press('Tab', {}, get('.close'))

    expect(document.activeElement).toBe(input())
  })

  it('closes with its button and beside it', async () => {
    expect.hasAssertions()

    await load(PAGE)
    await open(() => press('k', { ctrlKey: true }))
    get('.status').click()

    expect(dialog().open).toBe(true)

    get('.close').click()

    expect(dialog().open).toBe(false)

    await open(() => press('k', { ctrlKey: true }))
    press('k', { ctrlKey: true })
    dialog().click()

    expect(dialog().open).toBe(false)
  })

  it('has the words of the last search, and nothing for no words', async () => {
    expect.hasAssertions()

    sessionStorage.setItem('clawbio:search', 'last')
    await load(PAGE)
    await open(() => press('k', { ctrlKey: true }))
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

    await load(PAGE)
    await open(() => press('k', { ctrlKey: true }))
    find.mockResolvedValue(null)
    await type('two')

    expect(get('.status').textContent).toBe('')
  })

  it('says when the index does not load', async () => {
    expect.hasAssertions()

    vi.doMock(PAGEFIND, () => ({ default: 1 }))
    await load(PAGE)
    await open(() => press('k', { ctrlKey: true }))
    await type('two')

    expect(get('.status').textContent).toMatch(/^The search did not load/u)
  })

  it('says when it is not there', async () => {
    expect.hasAssertions()

    await load('<button class="VPNavBarSearchButton"></button>')
    get('.VPNavBarSearchButton').click()
    await vi.waitFor(() => {
      expect(get('#cb-status').textContent).toMatch(/^The search did not load/u)
    })
  })
})
