// Component test for DesignToken: a colour to copy, a spacing, a corner, and a name that is not a token.
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import DesignToken from '../../.vitepress/theme/components/DesignToken.vue'
import { violations } from './browser.ts'

vi.mock('../../.vitepress/data/design-tokens.data.ts', () => ({
  data: {
    light: { bg: '#fff', 'palette-ink': '#111', 'space-8': '0.5rem', 'radius-sm': '2px', 'radius-full': '999px' },
    dark: { bg: '#000' },
  },
}))
const token = (name: string, more = {}): ReturnType<typeof mount> =>
  mount(DesignToken, { props: { name, ...more }, attachTo: document.body })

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
    const w = token('bg', { scheme: 'dark' })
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
    const w = token('bg')
    await w.find('button').trigger('click')
    await flushPromises()

    expect(w.find('[role="status"]').text()).toBe('')
  })

  it('names a palette colour when asked', () => {
    expect(token('palette-ink', { label: true }).find('button').text()).toBe('Copyink#111')
  })

  it('draws a spacing at its length and a corner at its radius', () => {
    expect(token('space-8').find('rect').attributes('width')).toBe('8')
    expect(token('radius-sm').find('rect').attributes('rx')).toBe('2')
    expect(token('radius-full').find('rect').attributes('rx')).toBe('16')
  })

  it('fails on a name that is not a token', () => {
    vi.spyOn(console, 'warn').mockReturnValue()

    expect(() => token('no-such')).toThrow('tokens.css has no --cb-no-such')
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    await expect(violations(token('bg'))).resolves.toStrictEqual([])
  })
})
