// Code blocks and tables that scroll sideways, from the keyboard.

/** The ones that the pages make focusable. */
const SCROLLERS = '.vp-doc :is(pre, table)[tabindex], .cb-deck :is(pre, table), [data-scroller]'

/**
 * Keeps a code block or table in the tab order only while it has something to scroll to: one that fits
 * its box has nothing to do there, and a stop on it is one key press more for everyone who uses Tab.
 */
export function scrollers(): void {
  const sizes = new ResizeObserver((entries) => {
    for (const entry of entries) {
      const target = entry.target.closest('[data-scroller]') ?? entry.target
      const more = target.scrollWidth > target.clientWidth || target.scrollHeight > target.clientHeight
      if (more && getComputedStyle(target).overflowX !== 'visible') {
        target.setAttribute('tabindex', '0')
      } else {
        target.removeAttribute('tabindex')
      }
    }
  })
  for (const scroller of document.querySelectorAll<HTMLElement>(SCROLLERS)) {
    scroller.dataset['scroller'] = ''
    sizes.observe(scroller)
    // What is in it can grow when its box does not: when the fonts load, or a list is filtered.
    for (const inner of scroller.children) {
      sizes.observe(inner)
    }
  }
}
