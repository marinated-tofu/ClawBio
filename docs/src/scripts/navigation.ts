import { rememberSidebar, restoreSidebar } from './sidebar.ts'

const KEPT = '[data-astro-transition-persist]'
const nameOf = (part: HTMLElement): string | undefined => part.dataset['astroTransitionPersist']

const MARKS = ['active', 'is-active', 'has-active', 'home', 'has-sidebar', 'has-local-nav']
const MARKED = 'a, .VPSidebarItem, .VPNavBar, .VPNavBarTitle'

/** The header and the sidebar stay when the page changes: only the marks on them and on their links are those of the new page. */
export function moveMarks(from: ParentNode, to: ParentNode): void {
  const parts = new Map(Array.from(from.querySelectorAll<HTMLElement>(KEPT), (part) => [nameOf(part), part]))
  for (const part of to.querySelectorAll<HTMLElement>(KEPT)) {
    const marked = parts.get(nameOf(part))?.querySelectorAll(MARKED)
    for (const [i, item] of marked ? [...part.querySelectorAll(MARKED)].entries() : []) {
      for (const mark of MARKS) {
        item.classList.toggle(mark, marked?.[i]?.classList.contains(mark) === true)
      }
      const current = marked?.[i]?.getAttribute('aria-current')
      item[current ? 'setAttribute' : 'removeAttribute']('aria-current', current ?? '')
    }
  }
}

/** Runs `setUp` on this page, and on each page that Astro's router puts in its place. */
export function onEachPage(setUp: (signal: AbortSignal) => void): void {
  let page = new AbortController()
  setUp(page.signal)
  document.addEventListener('astro:before-swap', ({ newDocument }) => {
    page.abort()
    page = new AbortController()
    rememberSidebar()
    document.querySelector<HTMLDialogElement>('.VPLocalSearchBox')?.close()
    // The theme, which a script in the head gives only to the first page.
    newDocument.documentElement.className = document.documentElement.className
    moveMarks(newDocument, document)
  })
  document.addEventListener('astro:after-swap', () => {
    restoreSidebar()
    setUp(page.signal)
  })
}
