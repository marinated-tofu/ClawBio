// The site's step in the Astro build (scripts/site/integration.ts), on the real pages.
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { finish } from '../../scripts/site/finish.ts'
import { clawbio } from '../../scripts/site/integration.ts'
import { ROOT } from '../../scripts/site/pages.ts'

vi.mock(import('../../scripts/site/finish.ts'), () => ({ finish: vi.fn<typeof finish>() }))
vi.mock(import('../../.vitepress/mermaid.ts'), async (original) => ({
  ...(await original()),
  prerenderDiagrams: vi.fn<() => Promise<void>>().mockResolvedValue(),
}))
type Hook = (options: object) => Promise<void> | void
const hooks = (): Record<string, Hook> => clawbio().hooks as unknown as Record<string, Hook>

describe('the step of the site', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it('writes the pages before the build, without those of Markdown that is gone, and finishes them after it', async () => {
    expect.hasAssertions()

    vi.stubEnv('SITE_LIVE_NUMBERS', '0')
    const old = join(ROOT, 'site/pages/docs/no-such-page.astro')
    mkdirSync(join(ROOT, 'site/pages/docs'), { recursive: true })
    writeFileSync(old, '')
    const all = hooks()
    const injectScript = vi.fn<(stage: string, code: string) => void>()
    const addWatchFile = vi.fn<(file: string) => void>()
    const updateConfig = vi.fn<(config: { vite: { plugins: unknown[] } }) => void>()
    await all['astro:config:setup']?.({ addWatchFile, injectScript, updateConfig })

    expect(existsSync(old)).toBe(false)
    expect(existsSync(join(ROOT, 'site/pages/docs/usage.astro'))).toBe(true)
    expect(injectScript).toHaveBeenCalledExactlyOnceWith('page', "import '/site/client/main.ts'")
    expect(updateConfig.mock.calls[0]?.[0].vite.plugins).toHaveLength(7)
    expect(addWatchFile).toHaveBeenCalledWith(join(ROOT, 'usage.md'))

    await all['astro:build:done']?.({ dir: pathToFileURL('/dist/') })

    expect(finish).toHaveBeenCalledExactlyOnceWith('/dist/', expect.any(Array))
    expect(vi.mocked(finish).mock.calls[0]?.[1].length).toBeGreaterThan(100)
  }, 60_000)
})
