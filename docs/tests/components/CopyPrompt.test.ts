// Component test for CopyPrompt: what it copies, what it says, and what it does when it may not copy.
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import CopyPrompt from '../../.vitepress/theme/components/CopyPrompt.vue'

vi.mock('vitepress/theme-without-fonts', () => ({
  VPButton: { props: ['text'], template: '<button>{{ text }}</button>' },
}))

const LABEL = 'Copy install prompt'
const write = vi.fn<(text: string) => Promise<void>>()

describe('copy the install prompt', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.stubGlobal('navigator', { clipboard: { writeText: write } })
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    write.mockReset()
    location.hash = ''
  })

  it('copies the whole prompt, says so, then offers it again', async () => {
    expect.hasAssertions()

    write.mockResolvedValue()
    const w = mount(CopyPrompt)

    expect(w.get('button').text()).toBe(LABEL)

    await w.get('button').trigger('click')
    await flushPromises()

    expect(write).toHaveBeenCalledWith(expect.stringMatching(/^Download ClawBio,[\s\S]*a file of my own\.$/u))
    expect(w.get('button').text()).toContain('Copied')
    expect(w.get('[role=status]').text()).toContain('Copied')

    await vi.advanceTimersByTimeAsync(5000)

    expect(w.get('button').text()).toBe(LABEL)

    w.unmount()
  })

  it('goes to the prompt on the page when the browser refuses the clipboard', async () => {
    expect.hasAssertions()

    write.mockRejectedValue(new Error('refused'))
    const w = mount(CopyPrompt)
    await w.get('button').trigger('click')
    await flushPromises()

    expect(location.hash).toBe('#mcp')
    expect(w.get('button').text()).toBe(LABEL)

    w.unmount()
  })
})
