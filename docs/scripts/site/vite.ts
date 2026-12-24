// The Vite plugins of the site.
import { join } from 'node:path'
import type { Plugin } from 'vite'
import { groupIconVitePlugin } from 'vitepress-plugin-group-icons'
import { docsPublic } from '../../.vitepress/one-site.ts'
import { trimTheme } from '../../.vitepress/theme-trim.ts'
import { builtTheme, siteModule } from './theme.ts'

/**
 * Every component is drawn in the build, so the build's stylesheet has all their rules: the scripts
 * for the browser bring none again.
 */
export function oneStylesheet(): Plugin {
  return {
    name: 'clawbio:one-stylesheet',
    apply: 'build',
    enforce: 'pre',
    applyToEnvironment: ({ name }) => name === 'client',
    transform: (_code, id) => (/\.css$|[?&]type=style/u.test(id) ? { code: '', map: null } : null),
  }
}

interface Loader {
  readonly load: () => unknown
}

/** The loaders of the root pages' data. Vite runs this file (astro.config.ts), so it finds them. */
const LOADERS = import.meta.glob<Loader>('../../.vitepress/data/*.data.ts', {
  eager: true,
  import: 'default',
})

/** One module's path and its data. */
async function readLoader(file: string, { load }: Loader): Promise<[string, unknown]> {
  return [join(import.meta.dirname, file), await load()]
}

/** The data of each `*.data.ts` module by its path, read once when the build starts. */
export async function readData(): Promise<ReadonlyMap<string, unknown>> {
  return new Map(await Promise.all(Object.entries(LOADERS).map(([file, loader]) => readLoader(file, loader))))
}

/** Gives a `*.data.ts` module its data in place of its code. */
export function dataModules(data: ReadonlyMap<string, unknown>): Plugin {
  return {
    name: 'clawbio:data',
    enforce: 'pre',
    load: (id) => (data.has(id) ? `export const data = ${JSON.stringify(data.get(id))}` : null),
  }
}

/** The icons before the names of code blocks. Its plugin reads the names from the Markdown that VitePress compiles. */
export function iconNames(html: () => string): Plugin[] {
  const icons = groupIconVitePlugin()
  return [
    icons,
    {
      name: 'clawbio:icon-names',
      async buildStart() {
        const { transform } = icons
        if (typeof transform === 'object') {
          await transform.handler.call(this as never, html(), 'all.md', {
            moduleType: 'js',
            rawId: 'all.md',
            attributes: {},
            phase: 'evaluation',
          })
        }
      },
    },
  ]
}

/** Every plugin of the site. `html` gives the text of all its pages. */
export async function sitePlugins(html: () => string): Promise<Plugin[]> {
  return [
    builtTheme(),
    siteModule(),
    dataModules(await readData()),
    oneStylesheet(),
    trimTheme(),
    docsPublic(),
    ...iconNames(html),
  ]
}
