// What VitePress and its tabs plugin leave out of their controls' WAI-ARIA patterns: the phone menu's
// button does not name the menu it opens, Home and End do nothing in a tab list, and nothing groups a
// code group's radio buttons. Checked by checks/e2e/apg.spec.ts.

/** Home and End go to a tab list's first and last tab, which then opens, as with the arrow keys. */
function onKeydown(event: KeyboardEvent): void {
  const { key, target } = event
  if ((key !== 'Home' && key !== 'End') || !(target instanceof Element)) {
    return
  }
  const tabs = target.closest('.plugin-tabs--tab-list')?.querySelectorAll<HTMLElement>('[role="tab"]')
  const tab = tabs?.[key === 'Home' ? 0 : tabs.length - 1]
  if (tab) {
    event.preventDefault()
    tab.focus()
    tab.click()
  }
}

/** Completes the built page's controls. */
export function completeWidgets(doc: Document = document): void {
  const menu = doc.querySelector('.VPNavBarHamburger')
  if (menu) {
    // Only while it is open: closed, the menu is not on the page.
    new MutationObserver(() => {
      if (menu.getAttribute('aria-expanded') === 'true') {
        menu.setAttribute('aria-controls', 'VPNavScreen')
      } else {
        menu.removeAttribute('aria-controls')
      }
    }).observe(menu, { attributeFilter: ['aria-expanded'] })
  }
  doc.addEventListener('keydown', onKeydown)
}

/**
 * Makes each code group's choices a named group, on every page shown. Written in the Markdown, the
 * role would stop Vue from keeping the page's static parts as text, and the page would weigh more.
 */
export function nameCodeGroups(doc: Document = document): void {
  for (const choices of doc.querySelectorAll('.vp-code-group .tabs')) {
    choices.setAttribute('role', 'radiogroup')
    choices.setAttribute('aria-label', 'Versions of this code')
  }
}

/** Code blocks and tables that the pages make focusable, for scrolling sideways with the keyboard. */
const SCROLLERS = '.vp-doc :is(pre, table)[tabindex], .cb-deck :is(pre, table), [data-scroller]'
let watching: ResizeObserver | undefined

/**
 * Keeps a code block or table in the tab order only while it has something to scroll to: one that fits
 * its box has nothing to do there, and a stop on it is one key press more for everyone who uses Tab.
 */
export function focusScrollers(doc: Document = document): void {
  watching?.disconnect()
  watching = new ResizeObserver((entries) => {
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
  for (const scroller of doc.querySelectorAll<HTMLElement>(SCROLLERS)) {
    scroller.dataset['scroller'] = ''
    watching.observe(scroller)
    // What is in it can grow when its box does not: when the fonts load, or a list is filtered.
    for (const inner of scroller.children) {
      watching.observe(inner)
    }
  }
}
