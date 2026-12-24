// "On this page" beside the text: marks the heading that the reader is at.
import { everyFrame, scrollBehavior } from './dom.ts'

/** From this width the list is beside the text. */
const WIDE = '(min-width: 80rem)'

/** A heading and the place on the page, in px, from which it is the current one. */
interface Place {
  readonly id: string
  readonly top: number
}

/** The current heading: none at the top of the page, and the last at its end. */
export function current(places: readonly Place[], y: number, isAtEnd: boolean): string | undefined {
  if (y < 1) {
    return undefined
  }
  return (isAtEnd ? places : places.filter(({ top }) => top <= y)).at(-1)?.id
}

export function outline(): void {
  const list = document.querySelector('.VPDocAsideOutline')
  const marker = list?.querySelector<HTMLElement>('.outline-marker')
  const links = [...(list?.querySelectorAll<HTMLAnchorElement>('.outline-link') ?? [])]
  if (!marker || links.length === 0) {
    return
  }
  const wide = matchMedia(WIDE)
  const targets = links.flatMap((link) => {
    const id = decodeURIComponent(link.hash.slice(1))
    const heading = document.querySelector(`#${CSS.escape(id)}`)
    return heading ? [{ id, link, heading }] : []
  })
  let shown: HTMLAnchorElement | undefined

  const show = (id: string | undefined): void => {
    const link = targets.find((target) => target.id === id)?.link
    if (link === shown) {
      return
    }
    shown?.classList.remove('active')
    link?.classList.add('active')
    shown = link
    marker.style.opacity = link ? '1' : '0'
    if (link) {
      const parentTop = link.offsetParent instanceof HTMLElement ? link.offsetParent.offsetTop : 0
      marker.style.top = `${String(link.offsetTop + parentTop + (link.offsetHeight - marker.offsetHeight) / 2)}px`
    }
    // A list longer than the window follows the reader, back to its start as well.
    if (link) {
      link.scrollIntoView({ block: 'nearest', behavior: scrollBehavior() })
    } else {
      list?.closest('.aside-container')?.scrollTo({ top: 0, behavior: scrollBehavior() })
    }
  }
  const update = everyFrame(() => {
    if (wide.matches) {
      const places = targets.map(({ id, heading }) => ({
        id,
        top:
          heading.getBoundingClientRect().top +
          scrollY -
          Number(getComputedStyle(heading).scrollMarginTop.replace('px', '')) -
          4,
      }))
      show(current(places, scrollY, scrollY + innerHeight >= document.documentElement.scrollHeight))
    }
  })
  update()
  addEventListener('scroll', update, { passive: true })
  wide.addEventListener('change', update)
}
