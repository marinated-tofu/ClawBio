// The search (src/layouts/SearchDialog.astro) over Pagefind's index of the built pages. The box is a
// WAI-ARIA combobox: the focus stays in it, and the arrow keys move the chosen result.
import Combobox from '@github/combobox-nav'
import { start, stored } from './dom.ts'

/** What this file uses of Pagefind (https://pagefind.app/docs/api/). */
interface Pagefind {
  readonly options: (options: { baseUrl: string; excerptLength: number }) => Promise<void>
  /** Null when a later search has taken over. */
  readonly debouncedSearch: (text: string) => Promise<{ results: { data: () => Promise<PageResult> }[] } | null>
}
/** A page and its best sections; an `excerpt` is HTML-escaped text with <mark> around the words found. */
interface PageResult {
  readonly meta: { readonly title?: string }
  readonly sub_results: readonly Record<'title' | 'url' | 'excerpt', string>[]
}

/** How many pages the list has, and sections of each. */
const [PAGES, SECTIONS] = [8, 2]
const LAST = 'clawbio:search'

const isPagefind = (module: unknown): module is Pagefind =>
  typeof module === 'object' && module !== null && 'debouncedSearch' in module

async function load(): Promise<Pagefind> {
  const file = `${import.meta.env.BASE_URL}pagefind/pagefind.js`
  const pagefind: unknown = await import(
    /* @vite-ignore */
    file
  )
  if (!isPagefind(pagefind)) {
    throw new TypeError('This is not Pagefind')
  }
  await pagefind.options({ baseUrl: import.meta.env.BASE_URL, excerptLength: 24 })
  return pagefind
}

/** A page's best sections, a link each; the page itself has no section name. */
const optionsOf = ({ meta, sub_results: sections }: PageResult): HTMLElement[] =>
  sections.slice(0, SECTIONS).map(({ title, url, excerpt }) => {
    const option = document.createElement('a')
    option.role = 'option'
    option.className = 'hit'
    option.tabIndex = -1
    option.href = url.replace(/\.html(?=$|#)/u, '')
    option.innerHTML = `<div class="title"></div><div class="excerpt">${excerpt}</div>`
    option.firstElementChild?.append([...new Set([meta.title ?? title, title])].join(' › '))
    return option
  })

/** Sets up the search box; what it returns opens it, with the words of the last search. */
function searchBox(): () => void {
  const dialog = document.querySelector<HTMLDialogElement>('.VPLocalSearchBox')
  const [input, close, status, list] = ['input', '.close', 'output', '.search-results'].map((part) =>
    dialog?.querySelector<HTMLInputElement>(part),
  )
  if (!dialog || !input || !close || !status || !list) {
    throw new Error('The search box lacks a part')
  }
  const pagefind = load()
  list.role = 'listbox'
  list.ariaLabel = 'Search results'
  const box = new Combobox(input, list, { tabInsertsSuggestions: false, firstOptionSelectionMode: 'selected' })

  const show = (text: string, options: readonly HTMLElement[] = []): void => {
    box.stop()
    status.textContent = text
    list.replaceChildren(...options)
    list.hidden = options.length === 0
    if (options.length > 0) {
      box.start()
    }
  }
  const search = async (): Promise<void> => {
    const text = input.value.trim()
    stored('sessionStorage', LAST, text)
    try {
      const { debouncedSearch } = await pagefind
      const found = await debouncedSearch(text)
      const results = found?.results ?? []
      const pages = await Promise.all(results.slice(0, PAGES).map((page) => page.data()))
      if (found && text === input.value.trim()) {
        const count = `${String(results.length)} ${results.length === 1 ? 'page' : 'pages'} found`
        const none = text === '' ? '' : `No results for “${text}”`
        show(
          results.length === 0 ? none : count,
          pages.flatMap((page) => optionsOf(page)),
        )
      }
    } catch {
      show('The search did not load. Reload the page to try again.')
    }
  }
  // The focus goes round between the box and its button: it would leave for the browser's own controls.
  dialog.addEventListener('keydown', (event) => {
    if (event.key === 'Tab') {
      event.preventDefault()
      ;(document.activeElement === input ? close : input).focus()
    }
  })
  dialog.addEventListener('click', ({ target }) => {
    if (target instanceof Element && (target === dialog || target.closest('a, .close'))) {
      dialog.close()
    }
  })
  input.addEventListener('input', () => {
    start(search)
  })
  input.value = stored('sessionStorage', LAST) ?? ''
  return () => {
    if (!dialog.open) {
      dialog.showModal()
      input.select()
      start(search)
    }
  }
}

export const openSearch = searchBox()
