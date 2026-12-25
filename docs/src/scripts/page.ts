// What works the controls of every page. The search and the reveals load when they are used.
import { announce, start, stored } from './dom.ts'
import { outline } from './outline.ts'

/** The nearest element of a selector around an event's target. */
const around = ({ target }: Event, selector: string): HTMLElement | null =>
  target instanceof Element ? target.closest<HTMLElement>(selector) : null

async function search(): Promise<void> {
  try {
    const { openSearch } = await import('./search.ts')
    openSearch()
  } catch {
    announce('The search did not load. Reload the page to try again.')
  }
}

function markTheme(): void {
  for (const button of document.querySelectorAll('.theme')) {
    button.setAttribute('aria-checked', String(document.documentElement.classList.contains('dark')))
  }
}
function changeTheme(): void {
  // No transitions while the colours change. Reading a style applies the new ones.
  const style = document.createElement('style')
  style.textContent = '*,*::before,*::after{transition:none!important}'
  document.head.append(style)
  stored('localStorage', 'theme', document.documentElement.classList.toggle('dark') ? 'dark' : 'light')
  markTheme()
  getComputedStyle(style).getPropertyValue('opacity')
  style.remove()
}

/** Opens a dialog; the one for the sidebar borrows its list from beside the text. */
function openDialog(id: string): void {
  const dialog = document.querySelector<HTMLDialogElement>(`#${id}`)
  const pages = id === 'sections' ? document.querySelector('#section-pages') : null
  const home = pages?.parentElement
  if (pages && home) {
    dialog?.append(pages)
    dialog?.addEventListener(
      'close',
      () => {
        home.append(pages)
      },
      { once: true },
    )
  }
  dialog?.showModal()
}
function closeDialog(event: Event): void {
  // A click on the backdrop has the dialog itself as its target.
  const dialog = around(event, 'dialog')
  if (
    dialog instanceof HTMLDialogElement &&
    (event.target === dialog || around(event, 'dialog :is(a, [data-closes])'))
  ) {
    dialog.close()
  }
}

async function copyCode(button: HTMLElement): Promise<void> {
  const block = button.closest<HTMLElement>('.code-block')
  const code = block?.querySelector('pre')?.textContent ?? ''
  // The prompts of a shell session are not part of its commands.
  const isShell = /^(?:shellscript|shell|bash|sh|zsh|console)$/u.test(block?.dataset['lang'] ?? '')
  try {
    await navigator.clipboard.writeText(isShell ? code.replaceAll(/^ *[$>] /gmu, '').trim() : code)
    button.classList.add('copied')
    announce('Copied')
  } catch {
    announce('The browser did not allow the copy')
  }
  setTimeout(() => {
    button.classList.remove('copied')
    announce('')
  }, 2000)
}

/** Shows a tab's panel (WAI-ARIA tabs pattern). */
function openTab(chosen: HTMLElement): void {
  for (const tab of chosen.parentElement?.children ?? []) {
    const isChosen = tab === chosen
    tab.setAttribute('aria-selected', String(isChosen))
    tab.setAttribute('tabindex', isChosen ? '0' : '-1')
    document.querySelector(`#${tab.getAttribute('aria-controls') ?? ''}`)?.toggleAttribute('hidden', !isChosen)
  }
  chosen.focus()
}

/** One listener for all, because a live part writes the text in it anew when its JavaScript arrives. */
function onClick(event: Event): void {
  const copy = around(event, '.code-block > .copy')
  const tab = around(event, '.tabs [role=tab]')
  const opener = around(event, '[data-opens]')
  if (copy) {
    start(() => copyCode(copy))
  } else if (tab) {
    openTab(tab)
  } else if (opener) {
    openDialog(opener.dataset['opens'] ?? '')
  } else if (around(event, '.theme')) {
    changeTheme()
  } else if (around(event, '.top .search')) {
    start(search)
  } else {
    closeDialog(event)
  }
  // The "On this page" list of a narrow window closes at a link in it, and at a click beside it.
  const list = document.querySelector('.page-bar details')
  if (!around(event, '.page-bar summary, .page-bar .list') || around(event, '.page-bar .list a')) {
    list?.removeAttribute('open')
  }
}

function onKey(event: KeyboardEvent): void {
  const { key } = event
  const tab = around(event, '.tabs [role=tab]')
  // A key pressed while writing is part of the text.
  const isWriting = around(event, 'input, select, textarea, [contenteditable]') !== null
  if (key.toLowerCase() === 'k' ? event.ctrlKey || event.metaKey : key === '/' && !isWriting) {
    event.preventDefault()
    start(search)
  } else if (key === 'Escape') {
    document.querySelector('.page-bar details')?.removeAttribute('open')
  } else if (tab) {
    const tabs = [...(tab.parentElement?.querySelectorAll<HTMLElement>('[role=tab]') ?? [])]
    const at = tabs.indexOf(tab)
    const to = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: -1 }[key]
    const next = to === undefined ? undefined : tabs.at(to % tabs.length)
    if (next) {
      event.preventDefault()
      openTab(next)
    }
  }
}

/** Code and tables that scroll sideways are a stop of the Tab key only while they have something to scroll to. */
function scrollers(root: ParentNode): void {
  for (const scroller of root.querySelectorAll(':is(.prose, .cb-deck) :is(pre, table), [data-scroller]')) {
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

document.addEventListener('click', onClick)
document.addEventListener('keydown', onKey)
markTheme()
outline()
scrollers(document)
// A live part writes its own anew.
document.addEventListener(
  'astro:hydrate',
  ({ target }) => {
    if (target instanceof Element) {
      scrollers(target)
    }
  },
  true,
)

// The landing-style pages' parts rise in as the page scrolls.
if (document.querySelector('.cb-section')) {
  start(async () => {
    const { revealOnScroll } = await import('./scroll-reveal.ts')
    revealOnScroll(document)
  })
}
