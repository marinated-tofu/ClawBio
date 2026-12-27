export function start(work: () => unknown): void {
  work()
}

/** What was clicked: the nearest element around the event's target that fits. */
export const around = ({ target }: Event, selector: string): HTMLElement | null =>
  target instanceof Element ? target.closest<HTMLElement>(selector) : null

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

export const calm = (): boolean => matchMedia('(prefers-reduced-motion: reduce)').matches
