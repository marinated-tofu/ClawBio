export function start(work: () => unknown): void {
  work()
}

export const announce = (text: string): void => {
  document.querySelector('#cb-status')?.replaceChildren(text)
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
