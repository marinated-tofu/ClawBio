// The tabs of `:::tabs` (WAI-ARIA tabs pattern): arrows, Home and End move between them.
function choose(all: readonly HTMLElement[], chosen: HTMLElement): void {
  // What is above the reader may change height: the tabs stay where they are on the screen.
  const before = chosen.getBoundingClientRect().top
  for (const tab of all) {
    tab.setAttribute('aria-selected', String(tab === chosen))
    tab.tabIndex = tab === chosen ? 0 : -1
    document.querySelector(`#${tab.getAttribute('aria-controls') ?? ''}`)?.toggleAttribute('hidden', tab !== chosen)
  }
  scrollBy({ top: chosen.getBoundingClientRect().top - before, behavior: 'instant' })
  chosen.focus()
}

export function tabs(signal: AbortSignal): void {
  for (const group of document.querySelectorAll('.plugin-tabs')) {
    const all = [...group.querySelectorAll<HTMLElement>(':scope > div > [role=tab]')]
    for (const [i, tab] of all.entries()) {
      const moves: Record<string, number> = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: -1 }
      tab.addEventListener(
        'click',
        () => {
          choose(all, tab)
        },
        { signal },
      )
      tab.addEventListener(
        'keydown',
        (event) => {
          const to = moves[event.key]
          if (to !== undefined) {
            event.preventDefault()
            choose(all, all.at(to % all.length) ?? tab)
          }
        },
        { signal },
      )
    }
  }
}
