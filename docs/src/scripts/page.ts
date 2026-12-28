// The scripts of every page; the search and the animations load when they are used.
import { appearance } from './appearance.ts'
import { codeBlocks } from './code.ts'
import { announce, start } from './dom.ts'
import { menus } from './menus.ts'
import { onEachPage } from './navigation.ts'
import { outline } from './outline.ts'
import { scrollers } from './scrollers.ts'
import { rememberSidebar } from './sidebar.ts'
import { tabs } from './tabs.ts'
import { topBar } from './top-bar.ts'

async function search(): Promise<void> {
  try {
    const { openSearch } = await import('./search.ts')
    openSearch()
  } catch {
    announce('The search did not load. Reload the page to try again.')
  }
}

codeBlocks()
document.addEventListener('click', ({ target }) => {
  if (target instanceof Element && target.closest('.VPNavBarSearchButton')) {
    start(search)
  }
})
document.addEventListener('keydown', (event) => {
  if (event.key.toLowerCase() === 'k' && (event.ctrlKey || event.metaKey)) {
    event.preventDefault()
    start(search)
  }
})
addEventListener('pagehide', rememberSidebar)

onEachPage((signal) => {
  for (const work of [appearance, topBar, menus, outline, tabs]) {
    work(signal)
  }
  scrollers(document, signal)
  // A live part writes the text in it anew when its JavaScript arrives.
  document.addEventListener(
    'astro:hydrate',
    ({ target }) => {
      if (target instanceof Element) {
        scrollers(target, signal)
      }
    },
    { capture: true, signal },
  )
  // The landing-style pages' parts rise in as the page scrolls.
  if (document.querySelector('.cb-section')) {
    start(async () => {
      const { revealOnScroll } = await import('./scroll-reveal.ts')
      revealOnScroll(document, signal)
    })
  }
})
