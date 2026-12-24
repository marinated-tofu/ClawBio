// The parts of a built page that site/client/ works, as the theme draws them, and what happy-dom lacks.
import { vi } from 'vitest'

/** Media queries by their text; `change` tells who listens. */
export interface Media {
  matches: boolean
  change: (matches: boolean) => void
}

/** Stands in for matchMedia; every query answers the same. */
export function media(matches: boolean): Media {
  const listeners: ((event: { matches: boolean }) => void)[] = []
  const query = {
    matches,
    addEventListener: (_: string, run: (event: { matches: boolean }) => void) => listeners.push(run),
  }
  vi.stubGlobal('matchMedia', () => query)
  return {
    matches,
    change: (now) => {
      query.matches = now
      for (const run of listeners) {
        run({ matches: now })
      }
    },
  }
}

/** Runs animation frames at once, and tells every ResizeObserver when `resize` is called. */
export function frames(): { resize: () => void } {
  const watching: (() => void)[] = []
  vi.stubGlobal('requestAnimationFrame', (run: () => void) => {
    run()
    return 0
  })
  vi.stubGlobal(
    'ResizeObserver',
    class {
      public observe = vi.fn<() => void>()
      public constructor(report: () => void) {
        watching.push(report)
      }
    },
  )
  return {
    resize: () => {
      for (const report of watching) {
        report()
      }
    },
  }
}

/** The element of a selector; a test without it is wrong. */
export function get(selector: string): HTMLElement {
  const el = document.querySelector<HTMLElement>(selector)
  if (el === null) {
    throw new Error(`No ${selector}`)
  }
  return el
}

let listeners = new AbortController()

/** Notes the listeners that `listen` adds to `document`, which every test shares; `forget` takes them off. */
export async function onDocument(listen: () => unknown): Promise<void> {
  const add = document.addEventListener.bind(document)
  const { signal } = listeners
  const spy = vi
    .spyOn(document, 'addEventListener')
    .mockImplementation((type: string, run: EventListenerOrEventListenerObject | null) => {
      if (run !== null) {
        add(type, run, { signal })
      }
    })
  await listen()
  spy.mockRestore()
}

/** Leaves nothing of one test for the next. */
export function forget(): void {
  listeners.abort()
  listeners = new AbortController()
  vi.unstubAllGlobals()
  localStorage.clear()
  sessionStorage.clear()
  document.documentElement.className = ''
  vi.useRealTimers()
}

export const press = (key: string, init: KeyboardEventInit = {}, on: EventTarget = document): boolean =>
  on.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true, ...init }))
