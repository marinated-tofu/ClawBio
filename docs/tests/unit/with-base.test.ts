import { afterEach, describe, expect, it, vi } from 'vitest'
import { withBase } from '../../.vitepress/theme/components/with-base.ts'

describe('an address of the site', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it.each([
    ['/docs/usage', '/repo/docs/usage'],
    ['/', '/repo/'],
    ['//example.org', '//example.org'],
    ['https://example.org/', 'https://example.org/'],
    ['#part', '#part'],
  ])('%s is under the folder that the site is served from', (url, result) => {
    vi.stubEnv('BASE_URL', '/repo/')

    expect(withBase(url)).toBe(result)
  })
})
