// The phone menu, the sidebar as a drawer and its sections, the "On this page" list of a narrow window
// and "More options": buttons that show and hide a part of the page (WAI-ARIA disclosure pattern).

/** Each menu: its button, the part of the page that holds it, and what is hidden until it opens. */
const MENUS = [
  ['.VPNavBarHamburger', '.VPNav', '#VPNavScreen'],
  ['.VPLocalNav .menu', '.VPSidebar', '.VPBackdrop'],
  ['.VPLocalNavOutlineDropdown button', '.VPLocalNavOutlineDropdown', '.VPLocalNavOutlineDropdown .items'],
  ['.VPNavBarExtra button', '.VPNavBarExtra', '.VPNavBarExtra .menu'],
]
/** The first two menus cover the page: these other parts are then out of reach. */
const PARTS = '.VPSkipLink, .VPNav, .VPLocalNav, .VPSidebar, .VPContent, .VPFooter'
/** The theme's names for an open menu, its button and its bar. */
const OPEN = ['active', 'open', 'screen-open']

function listen(button: HTMLElement, root: HTMLElement, panel: HTMLElement, signal: AbortSignal): void {
  const covered = root.matches('.VPNav, .VPSidebar') ? document.querySelectorAll<HTMLElement>(PARTS) : []
  const isInside = (node: EventTarget | null): boolean =>
    node instanceof Node && (root.contains(node) || button.contains(node))
  const isOpen = (): boolean => button.getAttribute('aria-expanded') === 'true'
  const show = (open: boolean): void => {
    const hadFocus = isInside(document.activeElement) || panel.contains(document.activeElement)
    button.setAttribute('aria-expanded', String(open))
    panel.hidden = !open
    for (const part of [button, root, ...root.children]) {
      part.classList[open ? 'add' : 'remove'](...OPEN)
    }
    for (const part of covered) {
      part.inert = open && part !== root
    }
    if (open) {
      root.querySelector<HTMLElement>('#VPSidebarNav')?.focus()
    } else if (hadFocus) {
      button.focus()
    }
  }
  const close = (): void => {
    if (isOpen()) {
      show(false)
    }
  }
  button.addEventListener(
    'click',
    () => {
      show(!isOpen())
    },
    { signal },
  )
  for (const type of ['click', 'focusin']) {
    document.addEventListener(
      type,
      ({ target }) => {
        // The button that closes the sidebar is beside it: it can have the focus.
        const isBeside = type === 'focusin' && target instanceof Node && panel.contains(target)
        if (
          (!isInside(target) && !isBeside) ||
          (target instanceof Element && target.closest('.items a') && type === 'click')
        ) {
          close()
        }
      },
      { signal },
    )
  }
  document.addEventListener(
    'keydown',
    ({ key }) => {
      if (key === 'Escape') {
        close()
      }
    },
    { signal },
  )
  // A wider window has other menus.
  addEventListener(
    'resize',
    () => {
      if (button.offsetParent === null) {
        close()
      }
    },
    { signal },
  )
  // The top bar and the sidebar stay when the page changes: they go on closed.
  signal.addEventListener('abort', close)
}

export function menus(signal: AbortSignal): void {
  for (const names of MENUS) {
    const [button, root, panel] = names.map((name) => document.querySelector<HTMLElement>(name))
    if (button && root && panel) {
      listen(button, root, panel, signal)
    }
  }
  // The sidebar's sections open and close at the arrow, and at the name of one that is not a link.
  for (const item of document.querySelectorAll('.VPSidebarItem.collapsible > .item')) {
    item.addEventListener(
      'click',
      ({ target }) => {
        if (target instanceof Element && !target.closest('a')) {
          const isClosed = item.parentElement?.classList.toggle('collapsed') === true
          item.querySelector('.caret')?.setAttribute('aria-expanded', String(!isClosed))
        }
      },
      { signal },
    )
  }
}
