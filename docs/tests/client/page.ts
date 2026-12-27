import { vi } from 'vitest'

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

export function get(selector: string, root: ParentNode = document): HTMLElement {
  const el = root.querySelector<HTMLElement>(selector)
  if (el === null) {
    throw new Error(`No ${selector}`)
  }
  return el
}

let listeners = new AbortController()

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
