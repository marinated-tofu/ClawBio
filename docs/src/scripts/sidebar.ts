import { stored } from './dom.ts'

/** Runs in the page right after the sidebar, before it is painted, so it can use nothing from outside. */
export function restoreSidebar(): void {
  const list = document.querySelector('#section-pages')
  if (!list) {
    return
  }
  try {
    const [name, top, open = ''] = (sessionStorage.getItem('sidebar') ?? '').split('|')
    if (name === list.getAttribute('aria-label')) {
      for (const [i, group] of list.querySelectorAll('details').entries()) {
        group.open = open[i] === '1' || group.querySelector('[aria-current]') !== null
      }
      list.scrollTop = Number(top)
    }
  } catch {
    // The reader has blocked storage: the list starts at its top.
  }
  const link = list.querySelector('[aria-current]')?.getBoundingClientRect()
  const { top, bottom, height } = list.getBoundingClientRect()
  if (link && (link.top < top || link.bottom > bottom)) {
    list.scrollTop += link.top - top - height / 2
  }
}

export function rememberSidebar(): void {
  const list = document.querySelector('#section-pages')
  if (list) {
    const open = Array.from(list.querySelectorAll('details'), (group) => Number(group.open)).join('')
    stored('sessionStorage', 'sidebar', [list.getAttribute('aria-label'), list.scrollTop, open].join('|'))
  }
}
