// The parts of a built page that site/client/ works, as the theme draws them, and what happy-dom lacks.
import { vi } from 'vitest'

/** Stands in for matchMedia; every query answers the same. */
export function media(matches: boolean): void {
  vi.stubGlobal('matchMedia', () => ({ matches }))
}

/** Tells every ResizeObserver when what it returns is called. */
export function resizer(): () => void {
  const watching: (() => void)[] = []
  vi.stubGlobal(
    'ResizeObserver',
    class {
      public observe = vi.fn<() => void>()
      public constructor(report: () => void) {
        watching.push(report)
      }
    },
  )
  return () => {
    for (const report of watching) {
      report()
    }
  }
}

/** The element of a selector; a test without it is wrong. */
export function get(selector: string, root: ParentNode = document): HTMLElement {
  const el = root.querySelector<HTMLElement>(selector)
  if (el === null) {
    throw new Error(`No ${selector}`)
  }
  return el
}

/** Gives elements a size, which happy-dom has none of. */
export function size(selector: string, width: number): void {
  for (const el of document.querySelectorAll(selector)) {
    for (const name of ['offsetWidth', 'clientWidth']) {
      Object.defineProperty(el, name, { value: width, configurable: true })
    }
  }
}

let listeners = new AbortController()

/** Notes the listeners that `listen` adds to `document`, which every test shares; `forget` takes them off. */
export async function onDocument(listen: () => unknown): Promise<void> {
  const add = document.addEventListener.bind(document)
  const { signal } = listeners
  const spy = vi
    .spyOn(document, 'addEventListener')
    .mockImplementation((type: string, run: EventListenerOrEventListenerObject | null, options) => {
      if (run !== null) {
        add(type, run, { signal, capture: options === true })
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
  vi.restoreAllMocks()
  localStorage.clear()
  sessionStorage.clear()
  document.documentElement.className = ''
  vi.useRealTimers()
}

export const press = (key: string, init: KeyboardEventInit = {}, on: EventTarget = document): boolean =>
  on.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true, ...init }))
