import { afterEach, describe, expect, it, vi } from 'vitest'
import { moveMarks, onEachPage } from '../../src/scripts/navigation.ts'

const header = (here: string, name = 'top'): string => `
  <header data-astro-transition-persist="${name}">
    ${['one', 'two'].map((page) => `<a href="/${page}" ${page === here ? 'class="here" aria-current="page"' : 'class=""'}></a>`).join('')}
  </header>`
const parse = (html: string): Document => new DOMParser().parseFromString(html, 'text/html')
const marks = (): (string | null)[] =>
  [...document.querySelectorAll('header a')].map(
    (link) => `${link.className} ${link.getAttribute('aria-current') ?? '-'}`,
  )

function swap(newDocument: Document): void {
  document.dispatchEvent(Object.assign(new Event('astro:before-swap'), { newDocument }))
  document.dispatchEvent(new Event('astro:after-swap'))
}

describe('the header and the sidebar when the page changes', () => {
  it('get the marks of the new page', () => {
    document.body.innerHTML = header('one')
    moveMarks(parse(header('two')), document)

    expect(marks()).toStrictEqual([' -', 'here page'])
  })

  it('keep theirs where the new page has no such part', () => {
    document.body.innerHTML = header('one')
    moveMarks(parse(header('two', 'other')), document)

    expect(marks()).toStrictEqual(['here page', ' -'])
  })
})

describe('the set-up of a page', () => {
  afterEach(() => {
    document.documentElement.className = ''
  })

  it('runs again on each new page, after the one before has stopped', () => {
    const signals: AbortSignal[] = []
    const setUp = vi.fn<(signal: AbortSignal) => void>((signal) => {
      signals.push(signal)
    })
    document.body.innerHTML = `${header('one')}<dialog id="search" open></dialog>`
    document.documentElement.className = 'js dark'
    onEachPage(setUp)
    const next = parse(header('two'))
    swap(next)

    expect(signals.map(({ aborted }) => aborted)).toStrictEqual([true, false])
    expect(next.documentElement.className).toBe('js dark')
    expect(document.querySelector('dialog')?.open).toBe(false)
    expect(marks()).toStrictEqual([' -', 'here page'])
  })
})
