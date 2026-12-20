import { defineAsyncComponent } from 'vue'
import { useData } from 'vitepress'
import type { Theme } from 'vitepress'
// System fonts, as on clawbio.ai and docs.clawbio.ai: no Inter download.
import DefaultTheme, { VPButton } from 'vitepress/theme-without-fonts'
import { enhanceAppWithTabs } from 'vitepress-plugin-tabs/client'
import 'virtual:group-icons.css'
import './styles.css'
import Layout from './Layout.vue'
import { searchDialog } from './a11y/search-dialog.ts'
import { instantToggle } from './appearance.ts'

export default {
  extends: DefaultTheme,
  Layout,
  enhanceApp({ app }) {
    enhanceAppWithTabs(app)
    app.provide('toggle-appearance', instantToggle(app.runWithContext(useData).isDark))
    // The searchable list (skill catalog, benchmark leaderboard), loaded only on the pages that use it.
    app.component(
      'DataList',
      defineAsyncComponent(() => import('./components/DataList.vue')),
    )
    // Markdown `{.md-button}` links render as VitePress' own button (.vitepress/md-links.ts).
    app.component('VPButton', VPButton)
    // The search box as a WAI-ARIA modal dialog, with focus returned on close (browser only).
    if (typeof document !== 'undefined') {
      searchDialog()
    }
  },
} satisfies Theme
