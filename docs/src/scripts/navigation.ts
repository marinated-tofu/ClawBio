import { rememberSidebar, restoreSidebar } from './sidebar.ts'

const KEPT = '[data-astro-transition-persist]'
const nameOf = (part: HTMLElement): string | undefined => part.dataset['astroTransitionPersist']

/** The header and the sidebar stay when the page changes: only the marks on their links are those of the new page. */
export function moveMarks(from: ParentNode, to: ParentNode): void {
  const parts = new Map(Array.from(from.querySelectorAll<HTMLElement>(KEPT), (part) => [nameOf(part), part]))
  for (const part of to.querySelectorAll<HTMLElement>(KEPT)) {
    const links = parts.get(nameOf(part))?.querySelectorAll('a[href]') ?? []
    for (const [i, link] of [...part.querySelectorAll('a[href]')].entries()) {
      const marked = links[i]
      if (marked?.getAttribute('href') === link.getAttribute('href')) {
        link.className = marked.className
        link.removeAttribute('aria-current')
        if (marked.matches('[aria-current]')) {
          link.setAttribute('aria-current', 'page')
        }
      }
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
    document.querySelector<HTMLDialogElement>('#search')?.close()
    // The theme, which a script in the head gives only to the first page.
    newDocument.documentElement.className = document.documentElement.className
    moveMarks(newDocument, document)
  })
  document.addEventListener('astro:after-swap', () => {
    restoreSidebar()
    setUp(page.signal)
  })
}
