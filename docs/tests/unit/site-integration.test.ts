// The site's step in the Astro build (scripts/site/integration.ts, write-pages.ts), on the real pages.
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { finish, pruneStylesheets } from '../../scripts/site/finish.ts'
import { clawbio } from '../../scripts/site/integration.ts'
import { ROOT } from '../../scripts/site/pages.ts'

const events = vi.hoisted(() => ({
  change: (_event: string, _file: string | null): void => undefined,
  close: vi.fn<() => void>(),
}))
vi.mock(import('../../scripts/site/finish.ts'), () => ({
  finish: vi.fn<typeof finish>().mockResolvedValue(3),
  pruneStylesheets: vi.fn<typeof pruneStylesheets>(),
}))
vi.mock(import('../../.vitepress/one-site.ts'), async (original) => ({
  ...(await original()),
  copyDocsPublic: vi.fn<(dist: string) => void>(),
}))
vi.mock(import('../../.vitepress/mermaid.ts'), async (original) => ({
  ...(await original()),
  prerenderDiagrams: vi.fn<() => Promise<void>>().mockResolvedValue(),
}))
vi.mock('node:fs', async (original) => ({
  ...(await original<object>()),
  watch: (_: string, __: object, run: typeof events.change) => {
    events.change = run
    return { close: events.close }
  },
}))

type Hook = (options: object) => Promise<void> | void
const hooks = (): Record<string, Hook> => clawbio().hooks as unknown as Record<string, Hook>

describe('the step of the site', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
    vi.useRealTimers()
  })

  it('writes the pages before the build, without those of Markdown that is gone, and finishes them after it', async () => {
    expect.hasAssertions()

    vi.stubEnv('SITE_LIVE_NUMBERS', '0')
    const old = join(ROOT, 'site/pages/docs/no-such-page.astro')
    mkdirSync(join(ROOT, 'site/pages/docs'), { recursive: true })
    writeFileSync(old, '')
    const all = hooks()
    const injectScript = vi.fn<(stage: string, code: string) => void>()
    const updateConfig = vi.fn<(config: { vite: { plugins: unknown[] } }) => void>()
    await all['astro:config:setup']?.({ injectScript, updateConfig })

    expect(existsSync(old)).toBe(false)
    expect(existsSync(join(ROOT, 'site/pages/docs/usage.astro'))).toBe(true)
    expect(injectScript).toHaveBeenCalledExactlyOnceWith('page', "import '/site/client/main.ts'")
    expect(updateConfig.mock.calls[0]?.[0].vite.plugins).toHaveLength(8)

    const info = vi.fn<(text: string) => void>()
    await all['astro:build:done']?.({ dir: pathToFileURL('/dist/'), logger: { info } })

    expect(pruneStylesheets).toHaveBeenCalledExactlyOnceWith('/dist/')
    expect(vi.mocked(finish).mock.calls[0]?.[2].length).toBeGreaterThan(100)
    expect(info).toHaveBeenCalledExactlyOnceWith('search index of 3 pages')
  }, 60_000)

  it('writes them again when Markdown changes while the site is served', async () => {
    expect.hasAssertions()

    vi.stubEnv('SITE_LIVE_NUMBERS', '0')
    const once = vi.fn<(event: string, run: () => void) => void>()
    const send = vi.fn<(message: object) => void>()
    await hooks()['astro:server:setup']?.({ server: { httpServer: { once }, ws: { send } } })
    vi.useFakeTimers()
    events.change('change', 'node_modules/a.md')
    events.change('change', 'a.ts')
    events.change('change', null)

    expect(vi.getTimerCount()).toBe(0)

    events.change('change', 'a.md')
    events.change('change', 'a.md')

    expect(vi.getTimerCount()).toBe(1)

    vi.advanceTimersByTime(100)
    vi.useRealTimers()
    await vi.waitFor(
      () => {
        expect(send).toHaveBeenCalledExactlyOnceWith({ type: 'full-reload' })
      },
      { timeout: 30_000 },
    )

    once.mock.calls[0]?.[1]()

    expect(events.close).toHaveBeenCalledExactlyOnceWith()
  }, 60_000)
})
