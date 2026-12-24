// Code blocks in the tab order only while they scroll (site/client/scrollers.ts).
import { afterEach, describe, expect, it, vi } from 'vitest'
import { scrollers } from '../../site/client/scrollers.ts'
import { forget, get } from './page.ts'

type Report = (entries: { target: Element }[]) => void

describe('the code blocks and tables', () => {
  afterEach(forget)

  it('take the focus only while there is something to scroll', () => {
    const reports: Report[] = []
    vi.stubGlobal(
      'ResizeObserver',
      class {
        public observe = vi.fn<() => void>()
        public constructor(report: Report) {
          reports.push(report)
        }
      },
    )
    document.body.innerHTML = '<div class="vp-doc"><pre tabindex="0" style="overflow: auto"><code>ls</code></pre></div>'
    scrollers()
    const block = get('pre')
    const measure = (width: number, target: Element): void => {
      Object.defineProperty(block, 'scrollWidth', { value: width, configurable: true })
      reports[0]?.([{ target }])
    }
    measure(0, block)

    expect(block.hasAttribute('tabindex')).toBe(false)

    measure(900, get('code'))

    expect(block.getAttribute('tabindex')).toBe('0')
  })
})
