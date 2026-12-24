// The phone menu, the sidebar as a drawer and its sections, and the "On this page" list of a narrow
// window: buttons that show and hide a part of the page (WAI-ARIA disclosure pattern).
import { isHidden, lockScroll, onEscape, scrollBehavior } from './dom.ts'

/** From this width the top bar shows its links, and the phone menu closes. */
const TABLET = '(min-width: 48rem)'
/** What the open phone menu covers, and what the open sidebar does. */
const UNDER_MENU = '.VPSkipLink, .VPLocalNav, .VPSidebar, .VPContent, .VPFooter'
const UNDER_SIDEBAR = '.VPSkipLink, .VPNav, .VPLocalNav, .VPContent, .VPFooter'

/** What is covered is out of reach, also of the keyboard and of screen readers. */
function cover(selector: string, isCovered: boolean): void {
  for (const part of document.querySelectorAll<HTMLElement>(selector)) {
    part.inert = isCovered
  }
}

export function phoneMenu(): void {
  const button = document.querySelector<HTMLElement>('.VPNavBarHamburger')
  const menu = document.querySelector<HTMLElement>('#VPNavScreen')
  if (button === null || menu === null) {
    return
  }
  const show = (open: boolean): void => {
    menu.hidden = !open
    button.classList.toggle('active', open)
    button.setAttribute('aria-expanded', String(open))
    // Only while it is open: closed, the menu is not on the page.
    button.toggleAttribute('aria-controls', open)
    if (open) {
      button.setAttribute('aria-controls', menu.id)
    }
    document.querySelector('.VPNavBar')?.classList.toggle('screen-open', open)
    cover(UNDER_MENU, open)
    lockScroll(open)
  }
  button.addEventListener('click', () => {
    show(isHidden(menu))
  })
  onEscape(() => {
    if (!isHidden(menu)) {
      show(false)
      button.focus()
    }
  })
  matchMedia(TABLET).addEventListener('change', ({ matches }) => {
    if (matches && !isHidden(menu)) {
      show(false)
    }
  })
}

export function sidebarDrawer(): void {
  const button = document.querySelector<HTMLElement>('.VPLocalNav .menu')
  const sidebar = document.querySelector('.VPSidebar')
  const backdrop = document.querySelector<HTMLElement>('.VPBackdrop')
  if (button === null || sidebar === null || backdrop === null) {
    return
  }
  const show = (open: boolean): void => {
    sidebar.classList.toggle('open', open)
    backdrop.hidden = !open
    cover(UNDER_SIDEBAR, open)
    button.setAttribute('aria-expanded', String(open))
    lockScroll(open)
  }
  button.addEventListener('click', () => {
    show(true)
    sidebar.querySelector<HTMLElement>('#VPSidebarNav')?.focus()
  })
  const close = (): void => {
    show(false)
    button.focus()
  }
  backdrop.addEventListener('click', close)
  onEscape(() => {
    if (!isHidden(backdrop)) {
      close()
    }
  })
}

/** The sidebar's sections open and close: at the arrow, and at the name of one that is not a link. */
export function sidebarSections(): void {
  document.querySelector('.VPSidebar')?.addEventListener('click', ({ target }) => {
    const item = target instanceof Element ? target.closest('.VPSidebarItem.collapsible > .item') : null
    const caret = item?.querySelector('.caret')
    if (!(target instanceof Element) || !item || !caret) {
      return
    }
    if (target.closest('a') === null) {
      const collapsed = item.parentElement?.classList.toggle('collapsed') === true
      caret.setAttribute('aria-expanded', String(!collapsed))
    }
  })
}

function toTop(): void {
  scrollTo({ top: 0, left: 0, behavior: scrollBehavior() })
}

export function outlineMenu(): void {
  const root = document.querySelector<HTMLElement>('.VPLocalNavOutlineDropdown')
  const button = root?.querySelector('button')
  const list = root?.querySelector<HTMLElement>('.items')
  if (!root || !button) {
    return
  }
  if (!list) {
    // A page without headings: its button goes back to the top.
    button.addEventListener('click', toTop)
    return
  }
  const show = (open: boolean): void => {
    list.hidden = !open
    button.classList.toggle('open', open)
    button.setAttribute('aria-expanded', String(open))
    lockScroll(open)
  }
  button.addEventListener('click', () => {
    // The list ends above the window's lower edge, also while the bar is still below the top bar.
    root.style.setProperty('--vp-vh', `${String(innerHeight + Math.min(scrollY - button.offsetHeight, 0))}px`)
    show(isHidden(list))
  })
  document.addEventListener('click', ({ target }) => {
    const chosen = target instanceof Element && target.closest('.items a') !== null
    if (!isHidden(list) && (chosen || !(target instanceof Node && root.contains(target)))) {
      show(false)
    }
  })
  onEscape(() => {
    if (!isHidden(list)) {
      show(false)
      button.focus()
    }
  })
}
