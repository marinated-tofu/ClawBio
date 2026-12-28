import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import DesignToken from '../../src/components/DesignToken.vue'
import { violations } from './browser.ts'

const show = (name: string, value: string, more = {}): ReturnType<typeof mount> =>
  mount(DesignToken, { props: { name, value, ...more }, attachTo: document.body })

describe('design token', () => {
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('copies a colour and says so for a moment', async () => {
    expect.hasAssertions()

    vi.useFakeTimers()
    const writeText = vi.fn<(text: string) => Promise<void>>().mockResolvedValue()
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    const w = show('bg', '#000')
    await w.find('button').trigger('click')
    await flushPromises()

    expect(writeText).toHaveBeenCalledWith('#000')
    expect(w.find('[role="status"]').text()).toBe('Copied')

    await vi.advanceTimersByTimeAsync(1400)

    expect(w.find('[role="status"]').text()).toBe('')
  })

  it('says nothing when the browser refuses the clipboard', async () => {
    expect.hasAssertions()

    vi.stubGlobal('navigator', {
      clipboard: { writeText: vi.fn<() => Promise<void>>().mockRejectedValue(new Error('refused')) },
    })
    const w = show('bg', '#fff')
    await w.find('button').trigger('click')
    await flushPromises()

    expect(w.find('[role="status"]').text()).toBe('')
  })

  it('names a palette colour when asked', () => {
    expect(show('palette-ink', '#111', { label: true }).find('button').text()).toBe('Copyink#111')
  })

  it('draws a spacing at its length and a corner at its radius', () => {
    expect(show('space-8', '0.5rem').find('rect').attributes('width')).toBe('8')
    expect(show('radius-sm', '2px').find('rect').attributes('rx')).toBe('2')
    expect(show('radius-full', '999px').find('rect').attributes('rx')).toBe('16')
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    await expect(violations(show('bg', '#fff'))).resolves.toStrictEqual([])
  })
})
