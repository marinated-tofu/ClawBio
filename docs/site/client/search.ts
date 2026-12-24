// The search (site/components/SearchDialog.astro) over Pagefind's index, which the build writes from
// the pages (scripts/site/finish.ts). Loaded the first time it is opened. The box is a WAI-ARIA combobox
// with a list: the focus stays in it, and the arrow keys move the chosen result.
import { keep, lockScroll, recall, start } from './dom.ts'

/** What this file uses of Pagefind (https://pagefind.app/docs/api/). */
interface Section {
  readonly title: string
  readonly url: string
  /** HTML-escaped text with <mark> around the words found. */
  readonly excerpt: string
}
interface PageResult {
  readonly url: string
  readonly meta: { readonly title?: string }
  readonly sub_results: readonly Section[]
}
interface Pagefind {
  readonly options: (options: { baseUrl: string; excerptLength: number }) => Promise<void>
  readonly debouncedSearch: (
    text: string,
  ) => Promise<{ readonly results: readonly { readonly data: () => Promise<PageResult> }[] } | null>
}

/** One line of the list. */
interface Hit {
  readonly url: string
  readonly title: string
  readonly excerpt: string
}

const BASE = import.meta.env.BASE_URL
const PAGES = 8
const SECTIONS = 2
const EXCERPT_WORDS = 24
const LAST = 'clawbio:search'

/** A page's best sections; the page itself has no section name. */
export const hitsOf = ({ meta, sub_results: sections }: PageResult): Hit[] =>
  sections.slice(0, SECTIONS).map(({ title, url, excerpt }) => ({
    url: url.replace(/\.html(?=$|#)/u, ''),
    title: title === meta.title || meta.title === undefined ? title : `${meta.title} › ${title}`,
    excerpt,
  }))

export const countText = (text: string, pages: number): string =>
  pages === 0 ? `No results for “${text}”` : `${String(pages)} ${pages === 1 ? 'page' : 'pages'} found`

function option({ url, title, excerpt }: Hit, i: number): HTMLElement {
  const item = document.createElement('li')
  item.id = `localsearch-item-${String(i)}`
  item.setAttribute('role', 'option')
  const link = document.createElement('a')
  link.className = 'hit'
  link.href = url
  link.tabIndex = -1
  const name = document.createElement('p')
  name.className = 'title'
  name.textContent = title
  const text = document.createElement('p')
  text.className = 'excerpt'
  text.innerHTML = excerpt
  link.append(name, text)
  item.append(link)
  return item
}

const isPagefind = (module: unknown): module is Pagefind =>
  typeof module === 'object' && module !== null && 'debouncedSearch' in module

async function load(): Promise<Pagefind> {
  // Written by the build, so that it is not a module of this one.
  const file = `${BASE}pagefind/pagefind.js`
  const pagefind: unknown = await import(
    /* @vite-ignore */
    file
  )
  if (!isPagefind(pagefind)) {
    throw new TypeError('This is not Pagefind')
  }
  await pagefind.options({ baseUrl: BASE, excerptLength: EXCERPT_WORDS })
  return pagefind
}

class SearchBox {
  private readonly dialog: HTMLDialogElement
  private readonly input: HTMLInputElement
  private readonly list: HTMLElement
  private readonly status: HTMLElement
  private readonly pagefind = load()
  private chosen = -1

  public constructor(dialog: HTMLDialogElement, input: HTMLInputElement, list: HTMLElement, status: HTMLElement) {
    this.dialog = dialog
    this.input = input
    this.list = list
    this.status = status
    input.value = recall('sessionStorage', LAST) ?? ''
    input.addEventListener('input', () => {
      start(() => this.search())
    })
    dialog.addEventListener('keydown', (event) => {
      this.onKey(event)
    })
    dialog.addEventListener('click', ({ target }) => {
      if (target === dialog || (target instanceof Element && target.closest('a'))) {
        dialog.close()
      }
    })
    dialog.addEventListener('close', () => {
      lockScroll(false)
    })
  }

  public open(): void {
    if (!this.dialog.open) {
      this.dialog.showModal()
      lockScroll(true)
    }
    this.input.focus()
    this.input.select()
  }

  public async search(): Promise<void> {
    const text = this.input.value.trim()
    keep('sessionStorage', LAST, text)
    if (text === '') {
      this.show([], '')
    }
    try {
      const pagefind = await this.pagefind
      if (text === '') {
        return
      }
      const found = await pagefind.debouncedSearch(text)
      const pages = await Promise.all((found?.results ?? []).slice(0, PAGES).map((page) => page.data()))
      // Null: a later search has taken over; so has one that came while the results loaded.
      if (found !== null && text === this.input.value.trim()) {
        this.show(
          pages.flatMap((page) => hitsOf(page)),
          countText(text, found.results.length),
        )
      }
    } catch {
      this.show([], 'The search did not load. Reload the page to try again.')
    }
  }

  private show(hits: readonly Hit[], status: string): void {
    this.list.replaceChildren(...hits.map((hit, i) => option(hit, i)))
    this.status.textContent = status
    this.input.setAttribute('aria-expanded', String(hits.length > 0))
    this.choose(hits.length > 0 ? 0 : -1)
  }

  private choose(to: number): void {
    const options = [...this.list.children]
    this.chosen = options.length === 0 ? -1 : (to + options.length) % options.length
    for (const [i, item] of options.entries()) {
      item.setAttribute('aria-selected', String(i === this.chosen))
    }
    const item = options[this.chosen]
    if (item) {
      this.input.setAttribute('aria-activedescendant', item.id)
      item.scrollIntoView({ block: 'nearest' })
    } else {
      this.input.removeAttribute('aria-activedescendant')
    }
  }

  private onKey(event: KeyboardEvent): void {
    const moves: Record<string, number> = { ArrowDown: 1, ArrowUp: -1 }
    const move = moves[event.key]
    if (move !== undefined) {
      event.preventDefault()
      this.choose(this.chosen + move)
    } else if (event.key === 'Enter' && event.target === this.input && !event.isComposing) {
      event.preventDefault()
      this.list.children[this.chosen]?.querySelector('a')?.click()
    } else if (event.key === 'Tab') {
      this.keepFocus(event)
    }
  }

  /** Tab goes round between the box's two controls: without this it would leave for the browser's own. */
  private keepFocus(event: KeyboardEvent): void {
    event.preventDefault()
    const close = this.dialog.querySelector<HTMLElement>('.close')
    ;(document.activeElement === this.input ? close : this.input)?.focus()
  }
}

let box: SearchBox | undefined

/** The list of results, which only this script fills. */
function resultList(): HTMLElement {
  const list = document.createElement('ul')
  list.id = 'localsearch-list'
  list.className = 'search-results'
  list.setAttribute('role', 'listbox')
  list.setAttribute('aria-label', 'Search results')
  return list
}

export async function openSearch(): Promise<void> {
  if (box === undefined) {
    const dialog = document.querySelector<HTMLDialogElement>('.VPLocalSearchBox')
    const input = dialog?.querySelector('input')
    const status = dialog?.querySelector('output')
    if (!dialog || !input || !status) {
      return
    }
    const list = resultList()
    dialog.append(list)
    // With the list it becomes a combobox; without scripts it is a plain search box.
    const role = { role: 'combobox', 'aria-autocomplete': 'list', 'aria-controls': list.id, 'aria-expanded': 'false' }
    for (const [name, value] of Object.entries(role)) {
      input.setAttribute(name, value)
    }
    box = new SearchBox(dialog, input, list, status)
  }
  box.open()
  // The words of the last search are still there.
  await box.search()
}
