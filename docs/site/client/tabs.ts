// The tabs of `:::tabs` (WAI-ARIA tabs pattern): arrows, Home and End move between them. Tabs with the
// same key (`key:agent`) change together, on every page.
import { keep, recall } from './dom.ts'

const STORE = 'vitepress:tabsSharedState'

const tabsOf = (root: Element): HTMLElement[] => [
  ...root.querySelectorAll<HTMLElement>(':scope > [role=tablist] > [role=tab]'),
]

/** The choices of earlier pages, by key. */
function saved(): Record<string, string> {
  try {
    const choices: unknown = JSON.parse(recall('localStorage', STORE) ?? '{}')
    const named = Object.entries(choices ?? {}).filter(
      (entry): entry is [string, string] => typeof entry[1] === 'string',
    )
    return Object.fromEntries(named)
  } catch {
    return {}
  }
}

function open(root: Element, chosen: HTMLElement): void {
  for (const tab of tabsOf(root)) {
    const isChosen = tab === chosen
    tab.setAttribute('aria-selected', String(isChosen))
    tab.tabIndex = isChosen ? 0 : -1
    const panel = document.querySelector<HTMLElement>(`#${tab.getAttribute('aria-controls') ?? ''}`)
    if (panel) {
      panel.hidden = !isChosen
    }
  }
}

/** Opens the tab of that name in every group with that key. */
function openAll(key: string, name: string): void {
  for (const root of document.querySelectorAll<HTMLElement>('.plugin-tabs[data-key]')) {
    const tab = root.dataset['key'] === key ? tabsOf(root).find((one) => one.textContent === name) : undefined
    if (tab) {
      open(root, tab)
    }
  }
}

function choose(root: HTMLElement, tab: HTMLElement): void {
  const { key } = root.dataset
  if (key === undefined) {
    open(root, tab)
    return
  }
  // The groups above the reader may change height: the tabs stay where they are on the screen.
  const before = tab.getBoundingClientRect().top
  openAll(key, tab.textContent)
  scrollBy({ top: tab.getBoundingClientRect().top - before, behavior: 'instant' })
  keep('localStorage', STORE, JSON.stringify({ ...saved(), [key]: tab.textContent }))
}

/** The tab a key moves to. */
export function placeOf(key: string, at: number, count: number): number | undefined {
  const moves: Record<string, number> = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: count - 1 }
  const to = moves[key]
  return to === undefined ? undefined : (to + count) % count
}

function listen(root: HTMLElement): void {
  const list = root.querySelector('[role=tablist]')
  list?.addEventListener('click', ({ target }) => {
    const tab = target instanceof Element ? target.closest<HTMLElement>('[role=tab]') : null
    if (tab) {
      choose(root, tab)
    }
  })
  list?.addEventListener('keydown', (event) => {
    const all = tabsOf(root)
    const at = all.findIndex((one) => one.matches(':focus'))
    const to = event instanceof KeyboardEvent ? placeOf(event.key, at, all.length) : undefined
    const tab = to === undefined ? undefined : all[to]
    if (tab) {
      event.preventDefault()
      tab.focus()
      choose(root, tab)
    }
  })
}

export function tabs(): void {
  for (const root of document.querySelectorAll<HTMLElement>('.plugin-tabs')) {
    listen(root)
  }
  for (const [key, name] of Object.entries(saved())) {
    openAll(key, name)
  }
}
