// The tabs of `:::tabs` (WAI-ARIA tabs pattern): arrows, Home and End move between them. Tabs with the
// same key (`key:agent`) change together, on every page.
import { stored } from './dom.ts'

const STORE = 'clawbio:tabs:'
const tabsOf = (group: Element): HTMLElement[] => [...group.querySelectorAll<HTMLElement>(':scope > div > [role=tab]')]

/** Opens the tab of that name in a group, if it has one. */
function open(group: Element, name: string | null): void {
  const all = tabsOf(group)
  const chosen = all.find((tab) => tab.textContent === name)
  for (const tab of chosen ? all : []) {
    tab.setAttribute('aria-selected', String(tab === chosen))
    tab.tabIndex = tab === chosen ? 0 : -1
    document.querySelector(`#${tab.getAttribute('aria-controls') ?? ''}`)?.toggleAttribute('hidden', tab !== chosen)
  }
}

function choose(group: HTMLElement, tab: HTMLElement): void {
  const { key } = group.dataset
  // The groups above the reader may change height: the tabs stay where they are on the screen.
  const before = tab.getBoundingClientRect().top
  open(group, tab.textContent)
  if (key !== undefined) {
    stored('localStorage', STORE + key, tab.textContent)
    for (const other of document.querySelectorAll(`.plugin-tabs[data-key="${CSS.escape(key)}"]`)) {
      open(other, tab.textContent)
    }
  }
  scrollBy({ top: tab.getBoundingClientRect().top - before, behavior: 'instant' })
  tab.focus()
}

export function tabs(): void {
  for (const group of document.querySelectorAll<HTMLElement>('.plugin-tabs')) {
    open(group, stored('localStorage', STORE + (group.dataset['key'] ?? '')))
    const all = tabsOf(group)
    for (const [i, tab] of all.entries()) {
      const moves: Record<string, number> = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: -1 }
      tab.addEventListener('click', () => {
        choose(group, tab)
      })
      tab.addEventListener('keydown', (event) => {
        const to = moves[event.key]
        if (to !== undefined) {
          event.preventDefault()
          choose(group, all.at(to % all.length) ?? tab)
        }
      })
    }
  }
}
