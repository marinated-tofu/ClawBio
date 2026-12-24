// The top bar's "More options" menu: what the bar has no room for moves there, the GitHub link first,
// then the theme switch, then the sections from the right (as VitePress' own bar does).
import { everyFrame, onEscape } from './dom.ts'

/** The widths of the bar's parts, in px. */
interface Widths {
  /** The sections' links, in order. */
  readonly items: readonly number[]
  readonly appearance: number
  readonly social: number
  /** The room for all of them. */
  readonly room: number
  /** The width of the "More options" button. */
  readonly more: number
}

/** What stays in the bar. */
interface Fit {
  readonly items: number
  readonly appearance: boolean
  readonly social: boolean
}

const sum = (widths: readonly number[]): number => widths.reduce((total, width) => total + width, 0)

/** What fits in the bar beside the menu's button; everything, without that button, if there is room. */
export function fit({ items, appearance, social, room, more }: Widths): Fit {
  const links = sum(items)
  if (links + appearance + social <= room) {
    return { items: items.length, appearance: true, social: true }
  }
  const left = room - more
  const count = items.findIndex((_width, i) => sum(items.slice(0, i + 1)) > left)
  return {
    items: count === -1 ? items.length : count,
    appearance: links + appearance <= left,
    social: links + appearance + social <= left,
  }
}

/** Room for rounding and for the lines between the parts. */
const SLACK = 24
/** The menu button's width until it has been on the page. */
const BUTTON = 48
/** Narrower, the bar has the phone menu's button instead. */
const WIDE = '(min-width: 48rem)'

const widthOf = (el: Element | null): number =>
  el instanceof HTMLElement ? Math.max(el.offsetWidth, el.scrollWidth) : 0

function flyout(menu: HTMLElement, button: HTMLElement): void {
  // A menu that the pointer opened absorbs the click that usually follows.
  let hovered = false
  const show = (open: boolean, byPointer = false): void => {
    button.setAttribute('aria-expanded', String(open))
    hovered = byPointer
  }
  const isOpen = (): boolean => button.getAttribute('aria-expanded') === 'true'
  const inside = (target: EventTarget | null): boolean => target instanceof Node && menu.contains(target)

  button.addEventListener('click', () => {
    show(hovered || !isOpen())
  })
  button.addEventListener('pointerenter', ({ pointerType }) => {
    if (pointerType === 'mouse' && !isOpen()) {
      show(true, true)
    }
  })
  menu.addEventListener('pointerleave', ({ pointerType }) => {
    if (pointerType === 'mouse') {
      show(false)
    }
  })
  for (const type of ['pointerdown', 'focusin']) {
    document.addEventListener(type, ({ target }) => {
      if (!inside(target)) {
        show(false)
      }
    })
  }
  onEscape(() => {
    if (isOpen()) {
      const focused = inside(document.activeElement)
      show(false)
      if (focused) {
        button.focus()
      }
    }
  })
}

export function topBar(): void {
  const bar = document.querySelector<HTMLElement>('.VPNavBar .content-body')
  const menu = bar?.querySelector<HTMLElement>('.VPNavBarExtra')
  const button = menu?.querySelector<HTMLElement>('button')
  if (!bar || !menu || !button) {
    return
  }
  const nav = bar.querySelector('.VPNavBarMenu')
  const items = [...bar.querySelectorAll('.VPNavBarMenu li')]
  const appearance = bar.querySelector('.VPNavBarAppearance')
  const social = bar.querySelector('.VPNavBarSocialLinks')
  const moved = [...menu.querySelectorAll<HTMLElement>('.VPMenuLink')]
  const [links, theme, github] = menu.querySelectorAll<HTMLElement>('.group')
  const wide = matchMedia(WIDE)
  let more = BUTTON

  /** Everything else in the bar keeps its width: the search and the stars. */
  const room = (): number => {
    const flexible = new Set<Element | null>([nav, appearance, social, menu])
    const rest = [...bar.children].filter((el) => !flexible.has(el))
    return bar.clientWidth - sum(rest.map((el) => (el instanceof HTMLElement ? el.offsetWidth : 0))) - SLACK
  }
  const apply = (now: Fit): void => {
    for (const [i, item] of items.entries()) {
      item.classList.toggle('collapsed', i >= now.items)
    }
    for (const [i, link] of moved.entries()) {
      link.hidden = i < now.items
    }
    appearance?.classList.toggle('collapsed', !now.appearance)
    social?.classList.toggle('collapsed', !now.social)
    const parts: [HTMLElement | undefined, boolean][] = [
      [links, now.items === items.length],
      [theme, now.appearance],
      [github, now.social],
    ]
    for (const [part, isInBar] of parts) {
      if (part) {
        part.hidden = isInBar
      }
    }
    menu.hidden = parts.every(([, isInBar]) => isInBar)
  }
  const update = everyFrame(() => {
    more = menu.offsetWidth || more
    apply(
      wide.matches
        ? fit({
            items: items.map((item) => widthOf(item)),
            appearance: widthOf(appearance),
            social: widthOf(social),
            room: room(),
            more,
          })
        : { items: items.length, appearance: true, social: true },
    )
  })
  const sizes = new ResizeObserver(update)
  for (const el of [bar, ...bar.children, ...items]) {
    sizes.observe(el)
  }
  flyout(menu, button)
}

/**
 * The bar has no line under it while the page is at its top, and a bar with nothing but "Return to top"
 * comes once the top bar has left the screen.
 */
export function topOfPage(): void {
  const bar = document.querySelector<HTMLElement>('.VPNavBar')
  const toTop = document.querySelector<HTMLElement>('.VPLocalNav.fixed')
  const update = (): void => {
    bar?.classList.toggle('top', scrollY <= 0)
    if (bar && toTop) {
      toTop.hidden = scrollY < bar.offsetHeight
    }
  }
  update()
  addEventListener('scroll', update, { passive: true })
}

/** The skip link moves the focus too, so that Tab goes on from the text. */
export function skipLink(): void {
  document.querySelector('.VPSkipLink')?.addEventListener('click', () => {
    const content = document.querySelector<HTMLElement>('#VPContent')
    if (content) {
      content.tabIndex = -1
      content.focus()
      content.addEventListener(
        'blur',
        () => {
          content.removeAttribute('tabindex')
        },
        { once: true },
      )
    }
  })
}
