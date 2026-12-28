// "On this page" beside the text: marks the heading that the reader is at.

/** Whether the reader is at a heading, up to 4px under the top bar, or after it. */
const isPast = (heading: Element): boolean =>
  heading.getBoundingClientRect().top <= Number(getComputedStyle(heading).scrollMarginTop.replace('px', '')) + 4

export function outline(signal: AbortSignal): void {
  const list = document.querySelector('.VPDocAsideOutline')
  const marker = list?.querySelector<HTMLElement>('.outline-marker')
  if (!list || !marker) {
    return
  }
  const links = [...list.querySelectorAll<HTMLAnchorElement>('.outline-link')]
  const headings = links.map(({ hash }) => document.querySelector(`#${CSS.escape(decodeURIComponent(hash.slice(1)))}`))
  let shown: HTMLAnchorElement | undefined
  const update = (): void => {
    // None at the top of the page, and the last one at its end.
    const isAtEnd = scrollY + innerHeight >= document.documentElement.scrollHeight
    const at = headings.findLastIndex((heading) => scrollY >= 1 && heading !== null && (isAtEnd || isPast(heading)))
    const link = links[at]
    if (link === shown || !list.checkVisibility()) {
      return
    }
    shown?.classList.remove('active')
    link?.classList.add('active')
    shown = link
    marker.style.opacity = link ? '1' : '0'
    if (link) {
      const { top, height } = link.getBoundingClientRect()
      const start = marker.offsetParent?.getBoundingClientRect().top ?? 0
      marker.style.top = `${String(top - start + (height - marker.offsetHeight) / 2)}px`
      // A list longer than the window follows the reader, back to its start as well.
      link.scrollIntoView({ block: 'nearest' })
    } else {
      list.closest('.aside-container')?.scrollTo({ top: 0 })
    }
  }
  update()
  addEventListener('scroll', update, { passive: true, signal })
  addEventListener('resize', update, { signal })
}
