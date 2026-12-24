// The scripts of every page; the search and the animations load when they are used.
import { appearance } from './appearance.ts'
import { codeBlocks } from './code.ts'
import { announce, start } from './dom.ts'
import { menus } from './menus.ts'
import { outline } from './outline.ts'
import { scrollers } from './scrollers.ts'
import { tabs } from './tabs.ts'
import { topBar } from './top-bar.ts'

for (const work of [appearance, topBar, menus, outline, codeBlocks, scrollers, tabs]) {
  work()
}
// A live part writes the text in it anew when its JavaScript arrives.
document.addEventListener('astro:hydrate', scrollers, true)

let openSearch: (() => void) | undefined
async function search(): Promise<void> {
  try {
    const { searchBox } = await import('./search.ts')
    openSearch ??= searchBox()
    openSearch()
  } catch {
    announce('The search did not load. Reload the page to try again.')
  }
}
document.querySelector('.VPNavBarSearchButton')?.addEventListener('click', () => {
  start(search)
})
document.addEventListener('keydown', (event) => {
  const { key, target } = event
  // A key pressed while writing is part of the text.
  const isWriting = target instanceof Element && target.closest('input, select, textarea, [contenteditable]') !== null
  if (key.toLowerCase() === 'k' ? event.ctrlKey || event.metaKey : key === '/' && !isWriting) {
    event.preventDefault()
    start(search)
  }
})

// The landing-style pages' parts rise in as the page scrolls.
if (document.querySelector('.cb-section')) {
  start(async () => {
    const { revealOnScroll } = await import('../../.vitepress/theme/scroll-reveal.ts')
    revealOnScroll(document)
  })
}
