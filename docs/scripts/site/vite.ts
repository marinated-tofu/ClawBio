// The Vite plugins of the site.
import { relative } from 'node:path'
import type { Plugin } from 'vite'
import { groupIconVitePlugin } from 'vitepress-plugin-group-icons'
import { docsPublic } from '../../.vitepress/one-site.ts'
import { trimTheme } from '../../.vitepress/theme-trim.ts'
import { builtTheme, siteModule } from './theme.ts'

/** The build draws every component, so its stylesheet has all their rules: the browser's scripts bring none again. */
export const oneStylesheet = (): Plugin => ({
  name: 'clawbio:one-stylesheet',
  apply: 'build',
  enforce: 'pre',
  applyToEnvironment: ({ name }) => name === 'client',
  transform: (_code, id) => (/\.css$|[?&]type=style/u.test(id) ? { code: '', map: null } : null),
})

/** What reads the data of each `*.data.ts` module. Vite runs this file (astro.config.ts), so it finds them. */
const LOADERS = import.meta.glob<{ load: () => unknown; data?: unknown }>('../../.vitepress/data/*.data.ts', {
  eager: true,
  import: 'default',
})

/** Gives a `*.data.ts` module its data, read once while the site is built, in place of its code. */
export const dataModules = (): Plugin => ({
  name: 'clawbio:data',
  enforce: 'pre',
  load: async (id) => {
    const loader = LOADERS[relative(import.meta.dirname, id)]
    if (loader === undefined) {
      return null
    }
    loader.data ??= loader.load()
    return `export const data = ${JSON.stringify(await loader.data)}`
  },
})

/** Every plugin of the site. `html` is the text of all its pages, which Vite never sees: the icons read names in it. */
export function sitePlugins(html: string): Plugin[] {
  const icons = groupIconVitePlugin()
  ;(icons.transform as { handler: (code: string) => void }).handler(html)
  return [builtTheme(), siteModule(), dataModules(), oneStylesheet(), trimTheme(), docsPublic(), icons]
}
