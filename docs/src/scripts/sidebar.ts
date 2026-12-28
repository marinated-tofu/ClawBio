import { stored } from './dom.ts'

/** Runs in the page right after the sidebar, before it is painted, so it can use nothing from outside. */
export function restoreSidebar(): void {
  const list = document.querySelector('.VPSidebar')
  if (!list) {
    return
  }
  try {
    const [name, top, open = ''] = (sessionStorage.getItem('sidebar') ?? '').split('|')
    if (name === list.querySelector('.text')?.textContent) {
      for (const [i, group] of list.querySelectorAll('.VPSidebarItem.collapsible').entries()) {
        const isOpen = open[i] === '1' || group.matches('.has-active')
        group.classList.toggle('collapsed', !isOpen)
        group.querySelector('.caret')?.setAttribute('aria-expanded', String(isOpen))
      }
      list.scrollTop = Number(top)
    }
  } catch {
    // The reader has blocked storage: the list starts at its top.
  }
  const link = list.querySelector('.is-active > .item')?.getBoundingClientRect()
  const { top, bottom, height } = list.getBoundingClientRect()
  if (link && (link.top < top || link.bottom > bottom)) {
    list.scrollTop += link.top - top - height / 2
  }
}

export function rememberSidebar(): void {
  const list = document.querySelector('.VPSidebar')
  if (list) {
    const groups = list.querySelectorAll('.VPSidebarItem.collapsible')
    const open = Array.from(groups, (group) => Number(!group.classList.contains('collapsed'))).join('')
    stored('sessionStorage', 'sidebar', [list.querySelector('.text')?.textContent, list.scrollTop, open].join('|'))
  }
}
