// Runs the scripts of src/scripts/ on a small page, and stands in for what happy-dom lacks.
import { vi } from 'vitest'

/** Tells every ResizeObserver when what it returns is called; `watched` gets what they watch. */
export function resizer(watched: Element[] = []): () => void {
  const watching: (() => void)[] = []
  const observe = (el: Element): void => {
    watched.push(el)
  }
  vi.stubGlobal(
    'ResizeObserver',
    class {
      public observe = observe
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

let listeners = new AbortController()

/**
 * Runs a page's own script, or another, on a page that has just loaded. `forget` takes off the listeners that it
 * adds to `document`, which every test shares.
 */
export async function load(html: string, script = 'page'): Promise<void> {
  document.body.innerHTML = `${html}<output id="said"></output>`
  vi.resetModules()
  const add = document.addEventListener.bind(document)
  const { signal } = listeners
  const spy = vi
    .spyOn(document, 'addEventListener')
    .mockImplementation((type: string, run: EventListenerOrEventListenerObject | null, options) => {
      if (run !== null) {
        add(type, run, { signal, capture: options === true })
      }
    })
  await import(`../../src/scripts/${script}.ts`)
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
