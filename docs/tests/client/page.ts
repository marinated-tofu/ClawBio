import { vi } from 'vitest'

/** Tells every ResizeObserver, when what it returns is called; `watched` gets what they observe, and `ended` a call for each that stops. */
export function resizer(watched: Element[] = [], ended = vi.fn<() => void>()): () => void {
  const watching: (() => void)[] = []
  const observe = (el: Element): void => {
    watched.push(el)
  }
  vi.stubGlobal(
    'ResizeObserver',
    class {
      public observe = observe
      public disconnect = ended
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

export function get(selector: string, root: ParentNode = document): HTMLElement {
  const el = root.querySelector<HTMLElement>(selector)
  if (el === null) {
    throw new Error(`No ${selector}`)
  }
  return el
}

let listeners = new AbortController()

/** Gives elements a size, which happy-dom has none of. */
export function size(selector: string, width: number): void {
  for (const el of document.querySelectorAll(selector)) {
    for (const name of ['offsetWidth', 'clientWidth']) {
      Object.defineProperty(el, name, { value: width, configurable: true })
    }
  }
}

/** Ends with the test, as a page's ends with the page. */
export const signal = (): AbortSignal => listeners.signal

export async function load(html: string, script = 'page'): Promise<void> {
  document.body.innerHTML = `${html}<output id="cb-status"></output>`
  vi.resetModules()
  const add = document.addEventListener.bind(document)
  const spy = vi
    .spyOn(document, 'addEventListener')
    .mockImplementation((type: string, run: EventListenerOrEventListenerObject | null, options) => {
      if (run !== null) {
        add(type, run, {
          signal: signal(),
          capture: typeof options === 'object' ? options.capture === true : options === true,
        })
      }
    })
  await import(`../../src/scripts/${script}.ts`)
  spy.mockRestore()
}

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
