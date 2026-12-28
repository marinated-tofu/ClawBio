import { defineComponent, h, inject, provide, ref, ssrContextKey } from 'vue'
import type { App, InjectionKey, VNode } from 'vue'
import type { DefaultTheme } from 'vitepress'
import { dataSymbol } from 'vitepress/dist/client/app/data.js'
import { RouterSymbol } from 'vitepress/dist/client/app/router.js'
import type { Neighbourhood } from '../components/skills/graph-data.ts'
import type { PageInfo, PageLook } from '../data/pages.ts'
import { restoreSidebar } from '../scripts/sidebar.ts'
import Layout from '../layouts/Layout.vue'
import { siteData, themeFor } from './site.ts'
// After the theme's own styles, which it changes.
import '../styles/site.css'

/** VitePress' cards, for the Markdown pages: from here, so that the site's styles come after their own. */
export { default as VPFeatures } from 'vitepress/dist/client/theme-default/components/VPFeatures.vue'

const DATA = dataSymbol as InjectionKey<object>
const ROUTER = RouterSymbol as InjectionKey<object>
const TEXT: InjectionKey<() => VNode> = Symbol('text')

const site = {
  site: ref(siteData),
  theme: ref(siteData.themeConfig),
  frontmatter: ref({}),
  localeIndex: ref('root'),
  isDark: ref(true),
}

/** Gives an app what VitePress' components read, and lets an error in one of them fail the build. */
export function provideSite(app: App): void {
  app.provide(DATA, site)
  app.component(
    'Content',
    defineComponent(() => inject(TEXT, () => h('div'), false)),
  )
  app.config.throwUnhandledErrorInProduction = true
}

const WHOLE_WINDOW = { sidebar: false, aside: false, editLink: false, prev: false, next: false }
const FRAMES: Readonly<Record<NonNullable<PageLook['frame']>, { pageClass?: string; [setting: string]: unknown }>> = {
  doc: {},
  wide: { pageClass: 'cb-wide', aside: false },
  bands: { ...WHOLE_WINDOW, pageClass: 'cb-home' },
  bare: { ...WHOLE_WINDOW, layout: 'page', footer: false },
}

interface Props {
  readonly page: PageInfo
  readonly frame: NonNullable<PageLook['frame']>
  readonly section?: Parameters<typeof themeFor>[0]
  readonly headers: readonly DefaultTheme.OutlineItem[]
  readonly text: string
  readonly graph?: Neighbourhood | undefined
}

/** VitePress' layout around a page's text. It is drawn in the build: none of its code goes to the browser. */
export const Frame = defineComponent(
  ({ page, frame, section, headers, text, graph }: Props) => {
    const { address, source, search } = page
    const isDocs = address.startsWith('/docs/')
    const look = FRAMES[frame]
    const pageClass = [isDocs ? [] : 'cb-root-page', look.pageClass ?? []].flat().join(' ')
    const frontmatter = { ...look, pageClass, editLink: isDocs }
    const relativePath = `${address.slice(1).replace(/(?<=^|\/)$/u, 'index')}.md`
    const data = { ...page, relativePath, filePath: source, headers, frontmatter, isNotFound: address === '/404' }
    provide(DATA, {
      ...site,
      theme: ref(themeFor(section)),
      page: ref(data),
      frontmatter: ref(frontmatter),
      lang: ref(siteData.lang),
    })
    provide(ROUTER, { route: { path: address, hash: '', query: '', data } })
    provide(TEXT, () =>
      h('div', { class: 'cb-text', ...(search ? { 'data-pagefind-body': '' } : {}) }, [h('div', { innerHTML: text })]),
    )
    // The theme notes the icons it uses here; the only one is in site.css.
    provide(ssrContextKey, { vpIcons: new Set() })
    return () => h(Layout, { graph, script: `(${restoreSidebar.toString()})()` })
  },
  { props: ['page', 'frame', 'section', 'headers', 'text', 'graph'] },
)
