// Small helpers for the scripts of the site's own controls.

/** Starts work that nothing waits for, which deals with its own failures. */
export function start(work: () => unknown): void {
  work()
}

/** Says something to a screen reader without moving the focus (layouts/Page.astro has the region). */
export const announce = (text: string): void => {
  document.querySelector('#said')?.replaceChildren(text)
}

/** What the browser remembers under a key, after it has kept a new value; null where the reader has blocked storage, which then throws. */
export function stored(store: 'localStorage' | 'sessionStorage', key: string, value?: string): string | null {
  try {
    if (value !== undefined) {
      globalThis[store].setItem(key, value)
    }
    return globalThis[store].getItem(key)
  } catch {
    return null
  }
}

/** Whether the reader asked for less motion. */
export const calm = (): boolean => matchMedia('(prefers-reduced-motion: reduce)').matches
