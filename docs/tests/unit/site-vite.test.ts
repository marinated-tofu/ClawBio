// The Vite plugins of the site (scripts/site/theme.ts, vite.ts), on the real files of VitePress' theme: a new
// version of it that the changes no longer fit fails here first.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Plugin } from 'vite'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { builtTheme, siteModule } from '../../scripts/site/theme.ts'
import { dataModules, oneStylesheet, sitePlugins } from '../../scripts/site/vite.ts'

const THEME = join(import.meta.dirname, '../../node_modules/vitepress/dist/client/theme-default')

type Hook = (...args: unknown[]) => unknown
const hook = (plugin: Plugin, name: 'config' | 'load' | 'resolveId' | 'transform'): Hook =>
  plugin[name] as unknown as Hook

const change = (file: string): unknown =>
  hook(builtTheme(), 'transform')(readFileSync(join(THEME, file), 'utf8'), join(THEME, file))

describe("the theme's parts that only the browser would draw", () => {
  it.each([
    ['components/VPNavBarHamburger.vue', 'aria-controls="VPNavScreen"'],
    ['components/VPNavScreen.vue', ':hidden="!open"'],
    ['components/VPBackdrop.vue', ':hidden="!show"'],
    ['components/VPLocalNavOutlineDropdown.vue', ':hidden="!open" ref="items"'],
    ['components/VPNavBarExtra.vue', 'v-if="hasContent" hidden'],
    ['components/VPNavBarSearch.vue', '() => null'],
    ['components/VPNavMenu.vue', "screen ? 'Main Navigation'"],
    ['components/VPFooter.vue', 'aria-label="Site"'],
    ['components/VPDocFooter.vue', 'aria-label="Edit and browse"'],
    ['components/VPLocalNav.vue', '<nav\n    aria-label="Page menus"'],
    ['composables/layout.js', 'page.value.headers'],
    ['composables/sidebar.js', '!hasActiveLink$1.value'],
  ])('%s', (file, text) => {
    expect(change(file)).toContain(text)
  })

  it('leaves every other file, and the parts that Vue makes of one', () => {
    const transform = hook(builtTheme(), 'transform')

    expect(change('components/VPDoc.vue')).toBeNull()
    expect(transform('x', join(THEME, 'components/VPBackdrop.vue?type=style'))).toBeNull()
    expect(transform('x', '/other.vue')).toBeNull()
  })

  it('fails when a new version of the theme no longer has the text', () => {
    expect(() => hook(builtTheme(), 'transform')('new', join(THEME, 'components/VPBackdrop.vue'))).toThrow(
      'components/VPBackdrop.vue has changed',
    )
  })
})

describe('the modules of the build', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it("gives the theme the site's settings", () => {
    const plugin = siteModule()
    const id = hook(plugin, 'resolveId')('@siteData')

    expect(hook(plugin, 'config')()).toMatchObject({ define: { __ALGOLIA__: 'false' } })
    expect(hook(plugin, 'load')(id)).toContain('"title":"ClawBio"')
    expect(hook(plugin, 'resolveId')('vitepress', '/docs/.vitepress/theme/Layout.vue')).toMatch(/client\/index\.js$/u)
    expect(hook(plugin, 'resolveId')('vitepress', '/docs/scripts/site/pages.ts')).toBeNull()
    expect(hook(plugin, 'resolveId')('vue')).toBeNull()
    expect(hook(plugin, 'load')('vue')).toBeNull()
  })

  it('brings no styles to the browser a second time', () => {
    const plugin = oneStylesheet()
    const transform = hook(plugin, 'transform')
    const applies = plugin.applyToEnvironment as unknown as Hook

    expect(transform('a{}', '/a.css')).toStrictEqual({ code: '', map: null })
    expect(transform('a{}', '/A.vue?vue&type=style&index=0')).toStrictEqual({ code: '', map: null })
    expect(transform('x', '/a.ts')).toBeNull()
    expect(applies({ name: 'client' })).toBe(true)
    expect(applies({ name: 'prerender' })).toBe(false)
  })

  it('has the data of the data modules in place of their code', async () => {
    expect.hasAssertions()

    vi.stubEnv('SITE_LIVE_NUMBERS', '0')
    const load = hook(dataModules(), 'load')
    const facts = await load(join(import.meta.dirname, '../../.vitepress/data/site-facts.data.ts'))

    expect(facts).toMatch(/^export const data = \{.*"stars":\d+/u)
    await expect(load('/other.ts')).resolves.toBeNull()
  })

  it('has every plugin, the last with the icons of the names in the pages', async () => {
    expect.hasAssertions()

    const plugins = sitePlugins('<label data-title="npm">npm</label>')
    const icons = plugins.at(-1) as unknown as Record<string, Hook>

    expect(plugins).toHaveLength(7)
    await expect(icons['load']?.('\0virtual:group-icons.css')).resolves.toContain('npm')
  })
})
