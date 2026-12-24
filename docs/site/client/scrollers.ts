// Code blocks and tables that scroll sideways, from the keyboard.

/** The ones that the pages make focusable. */
const SCROLLERS = '.vp-doc :is(pre, table)[tabindex], .cb-deck :is(pre, table), [data-scroller]'

/**
 * Keeps each in the tab order only while it has something to scroll to: one that fits its box has
 * nothing to do there, and a stop on it is one key press more for everyone who uses Tab.
 */
export function scrollers(): void {
  for (const scroller of document.querySelectorAll(SCROLLERS)) {
    const sizes = new ResizeObserver(() => {
      const isLarger = scroller.scrollWidth > scroller.clientWidth || scroller.scrollHeight > scroller.clientHeight
      const canScroll = isLarger && getComputedStyle(scroller).overflowX !== 'visible'
      scroller[canScroll ? 'setAttribute' : 'removeAttribute']('tabindex', '0')
    })
    // What is in it can grow when its box does not: when the fonts load, or a list is filtered.
    for (const part of [scroller, ...scroller.children]) {
      sizes.observe(part)
    }
  }
}
