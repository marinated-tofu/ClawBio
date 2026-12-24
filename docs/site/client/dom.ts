// Small helpers for the scripts of the site's own controls.

/** Starts work that nothing waits for, which deals with its own failures. */
export function start(work: () => unknown): void {
  work()
}

/** Whether a part of the page is hidden (`hidden` may also be 'until-found'). */
export const isHidden = (el: Element): boolean => el.hasAttribute('hidden')

/** Runs `run` when Escape is pressed. */
export function onEscape(run: () => void): void {
  document.addEventListener('keydown', ({ key }) => {
    if (key === 'Escape') {
      run()
    }
  })
}

/** Keeps the page behind an open menu where it is, without the page moving when its scrollbar goes. */
export function lockScroll(locked: boolean): void {
  const { documentElement: root, body } = document
  root.style.scrollbarGutter = locked && innerWidth > root.clientWidth ? 'stable' : ''
  body.style.overflow = locked ? 'hidden' : ''
}

/** Runs `run` once per frame at most, however often the returned function is called. */
export function everyFrame(run: () => void): () => void {
  let waiting = false
  return () => {
    if (!waiting) {
      waiting = true
      requestAnimationFrame(() => {
        waiting = false
        run()
      })
    }
  }
}

/** Says something to a screen reader without moving the focus. */
export function announce(text: string): void {
  let region = document.querySelector('#cb-status')
  if (region === null) {
    region = document.createElement('div')
    region.id = 'cb-status'
    region.className = 'visually-hidden'
    region.setAttribute('role', 'status')
    document.body.append(region)
  }
  region.textContent = text
}

/** How the page scrolls: at once for a reader who has asked for less motion. */
export const scrollBehavior = (): ScrollBehavior =>
  matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'

type Store = 'localStorage' | 'sessionStorage'

/** What the browser remembers under a key; nothing where the reader has blocked storage, which then throws. */
export function recall(store: Store, key: string): string | null {
  try {
    return globalThis[store].getItem(key)
  } catch {
    return null
  }
}

/** Remembers a choice, where the browser allows it. */
export function keep(store: Store, key: string, value: string): void {
  try {
    globalThis[store].setItem(key, value)
  } catch {
    // The choice holds for this page.
  }
}
