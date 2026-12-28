import { beforeEach, describe, expect, it, vi } from 'vitest'
import { rememberSidebar, restoreSidebar } from '../../src/scripts/sidebar.ts'

const group = (classes: string, items: string): string =>
  `<section class="VPSidebarItem collapsible ${classes}"><button class="caret"></button>${items}</section>`

function sidebar(name = 'Docs', linkAt = 100): Element {
  document.body.innerHTML = `
    <div class="VPSidebar"><p class="text">${name}</p>
      ${group('', '<a>One</a>')}
      ${group('collapsed has-active', '<div class="is-active"><div class="item">Two</div></div>')}
      ${group('', '<a>Three</a>')}
    </div>`
  const list = document.querySelector('.VPSidebar')
  const link = document.querySelector('.is-active > .item')
  if (!list || !link) {
    throw new Error('no sidebar')
  }
  vi.spyOn(list, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, 0, 200, 400))
  vi.spyOn(link, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, linkAt, 200, 20))
  return list
}
const groups = (): Element[] => [...document.querySelectorAll('.collapsible')]
const open = (): boolean[] => groups().map(({ classList }) => !classList.contains('collapsed'))

describe('the sidebar from page to page', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
    sessionStorage.clear()
  })

  it('keeps its place and its groups, and opens the group of the page', () => {
    const before = sidebar()
    before.scrollTop = 60
    for (const { classList } of groups()) {
      classList.add('collapsed')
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

    const after = sidebar('Skills')
    restoreSidebar()

    expect(after.scrollTop).toBe(0)
    expect(open()).toStrictEqual([true, false, true])
  })

  it('brings the page that is shown into view', () => {
    const list = sidebar('Docs', 900)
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
    const list = sidebar('Docs', 900)
    restoreSidebar()

    expect(list.scrollTop).toBe(700)

    document.body.replaceChildren()

    expect(() => {
      restoreSidebar()
      rememberSidebar()
    }).not.toThrow()
  })
})
