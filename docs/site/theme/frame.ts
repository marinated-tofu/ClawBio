// The page around the text: VitePress' theme (top bar, sidebar, outline, footer), drawn to HTML while
// the site is built. None of its code goes to the browser; site/client/ works its controls.
import { defineComponent, h, inject, provide, ref, ssrContextKey } from 'vue'
import type { App, InjectionKey, VNode } from 'vue'
import { dataSymbol, siteDataRef } from 'vitepress/dist/client/app/data.js'
import { RouterSymbol } from 'vitepress/dist/client/app/router.js'
import type { PageData } from '../../scripts/site/pages.ts'
import Layout from '../../.vitepress/theme/Layout.vue'

/** What VitePress' useData() and useRouter() read. */
const DATA = dataSymbol as InjectionKey<object>
const ROUTER = RouterSymbol as InjectionKey<object>
const TEXT: InjectionKey<() => VNode> = Symbol('text')

const FIXED = { localeIndex: ref('root'), isDark: ref(true) }
/** The site's settings (scripts/site/theme.ts gives them to VitePress). */
const site = { site: siteDataRef, theme: ref(siteDataRef.value.themeConfig), frontmatter: ref({}), ...FIXED }

/** The page's text, where the theme puts it (its <Content />). */
const PAGE_TEXT = ['Content', defineComponent(() => inject(TEXT, () => h('div'), false))] as const

/** Gives an app what VitePress' components read, and lets an error in one of them fail the build. */
export function provideSite(app: App): void {
  app.provide(DATA, site)
  app.component(...PAGE_TEXT)
  app.config.throwUnhandledErrorInProduction = true
}

/** The site's layout around a page's text. */
export const SiteFrame = defineComponent(
  ({ page, text = '' }: { readonly page: PageData; readonly text?: string | undefined }) => {
    const data = { ...page, relativePath: `${page.path}.md`, filePath: page.source, isNotFound: page.path === '404' }
    provide(DATA, {
      ...site,
      page: ref(data),
      frontmatter: ref(page.frontmatter),
      lang: ref(page.lang),
    })
    provide(ROUTER, { route: { path: siteDataRef.value.base + page.address, hash: '', query: '', data } })
    // Only this part of a page is searched (Pagefind).
    const searched = page.searched ? { 'data-pagefind-body': '' } : {}
    provide(TEXT, () => h('div', { style: 'position:relative', ...searched }, [h('div', { innerHTML: text })]))
    // The theme notes the icons it uses here; the only one is in styles.css.
    provide(ssrContextKey, { vpIcons: new Set() })
    return () => h(Layout)
  },
  { props: ['page', 'text'] },
)
