// The top bar, and the bar under it of a page without headings.
import { calm } from './dom.ts'

/** Parts of the bar, the last first. */
const parts = (selector: string): HTMLElement[] => [...document.querySelectorAll<HTMLElement>(selector)].toReversed()

/** Moves what the bar has no room for into its "More options" menu: the theme switch, then the links from the right. */
function fitTopBar(menu: HTMLElement, list: HTMLElement, signal: AbortSignal): void {
  const own = parts('.VPNavBarMenu li, .VPNavBarAppearance')
  const copies = parts('.VPNavBarExtra :is(.VPMenuLink, .group:has(.VPSwitch))')
  const fit = (): void => {
    let count = -1
    do {
      count += 1
      for (const [i, part] of own.entries()) {
        part.hidden = i < count
      }
      for (const [i, copy] of copies.entries()) {
        copy.hidden = i >= count
      }
      menu.hidden = count === 0
    } while (list.offsetWidth > (list.parentElement?.clientWidth ?? 0) && count < own.length)
  }
  const sizes = new ResizeObserver(fit)
  sizes.observe(menu.parentElement ?? menu)
  document.fonts.addEventListener('loadingdone', fit, { signal })
  signal.addEventListener('abort', () => {
    sizes.disconnect()
  })
}

export function topBar(signal: AbortSignal): void {
  const [bar, menu, list, empty] = ['.VPNavBar', '.VPNavBarExtra', '.VPNavBarMenu .list', '.VPLocalNav.fixed'].map(
    (part) => document.querySelector<HTMLElement>(part),
  )
  if (menu && list) {
    fitTopBar(menu, list, signal)
  }
  // The bar has no line under it at the top of the page. The one with nothing but "Return to top" comes
  // once the top bar has left the screen.
  const update = (): void => {
    bar?.classList.toggle('top', scrollY <= 0)
    empty?.toggleAttribute('hidden', scrollY < (bar?.offsetHeight ?? 0))
  }
  update()
  addEventListener('scroll', update, { passive: true, signal })
  document.querySelector('.VPLocalNav.empty .VPLocalNavOutlineDropdown button')?.addEventListener('click', () => {
    scrollTo({ top: 0, behavior: calm() ? 'auto' : 'smooth' })
  })
}
