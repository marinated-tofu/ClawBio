import { beforeEach, describe, expect, it, vi } from 'vitest'
import { rememberSidebar, restoreSidebar } from '../../src/scripts/sidebar.ts'

function sidebar(name = 'Docs pages', linkAt = 100): Element {
  document.body.innerHTML = `
    <nav id="section-pages" aria-label="${name}">
      <details open><a>One</a></details>
      <details><a aria-current="page">Two</a></details>
      <details open><a>Three</a></details>
    </nav>`
  const list = document.querySelector('#section-pages')
  const link = document.querySelector('[aria-current]')
  if (!list || !link) {
    throw new Error('no sidebar')
  }
  vi.spyOn(list, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, 0, 200, 400))
  vi.spyOn(link, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, linkAt, 200, 20))
  return list
}
const open = (): boolean[] => [...document.querySelectorAll('details')].map((group) => group.open)

describe('the sidebar from page to page', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
    sessionStorage.clear()
  })

  it('keeps its place and its groups, and opens the group of the page', () => {
    const before = sidebar()
    before.scrollTop = 60
    for (const group of document.querySelectorAll('details')) {
      group.open = false
    }
    rememberSidebar()

    const after = sidebar()
    restoreSidebar()

    expect(after.scrollTop).toBe(60)
    expect(open()).toStrictEqual([false, true, false])
  })

  it('starts afresh in another section', () => {
    sidebar().scrollTop = 60
    rememberSidebar()

    const after = sidebar('Skills pages')
    restoreSidebar()

    expect(after.scrollTop).toBe(0)
    expect(open()).toStrictEqual([true, false, true])
  })

  it('brings the page that is shown into view', () => {
    const list = sidebar('Docs pages', 900)
    restoreSidebar()

    expect(list.scrollTop).toBe(700)
  })

  it('works without storage, and on a page without a sidebar', () => {
    vi.stubGlobal('sessionStorage', {
      getItem: () => {
        throw new Error('blocked')
      },
      clear: () => null,
    })
    const list = sidebar('Docs pages', 900)
    restoreSidebar()

    expect(list.scrollTop).toBe(700)

    document.body.replaceChildren()

    expect(() => {
      restoreSidebar()
      rememberSidebar()
    }).not.toThrow()
  })
})
