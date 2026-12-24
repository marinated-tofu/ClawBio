// The scripts of every page. The site's text needs none of them; the search and the animations load
// when they are used.
import { appearance } from './appearance.ts'
import { codeGroups, copyButtons } from './code.ts'
import { announce, start } from './dom.ts'
import { outlineMenu, phoneMenu, sidebarDrawer, sidebarSections } from './menus.ts'
import { outline } from './outline.ts'
import { scrollers } from './scrollers.ts'
import { tabs } from './tabs.ts'
import { skipLink, topBar, topOfPage } from './top-bar.ts'

appearance()
topBar()
topOfPage()
skipLink()
phoneMenu()
sidebarDrawer()
sidebarSections()
outlineMenu()
outline()
copyButtons()
codeGroups()
scrollers()
tabs()

/** A key pressed while writing is part of the text. */
const isWriting = (target: EventTarget | null): boolean =>
  target instanceof HTMLElement && (target.isContentEditable || target.matches('input, select, textarea'))

async function search(): Promise<void> {
  try {
    const { openSearch } = await import('./search.ts')
    await openSearch()
  } catch {
    announce('The search did not load. Reload the page to try again.')
  }
}
document.querySelector('.VPNavBarSearchButton')?.addEventListener('click', () => {
  start(search)
})
document.addEventListener('keydown', (event) => {
  const isShortcut =
    event.key.toLowerCase() === 'k' ? event.ctrlKey || event.metaKey : event.key === '/' && !isWriting(event.target)
  if (isShortcut) {
    event.preventDefault()
    start(search)
  }
})

// The landing-style pages' parts rise in as the page scrolls.
async function reveal(): Promise<void> {
  const { revealOnScroll } = await import('../../.vitepress/theme/scroll-reveal.ts')
  revealOnScroll(document)
}
if (document.querySelector('.cb-section')) {
  start(reveal)
}
