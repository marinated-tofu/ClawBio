import type { Theme } from 'vitepress'
// System fonts, as on clawbio.ai and docs.clawbio.ai: no Inter download.
import DefaultTheme from 'vitepress/theme-without-fonts'
import { enhanceAppWithTabs } from 'vitepress-plugin-tabs/client'
import 'virtual:group-icons.css'
import './styles.css'
import BenchmarkBoard from './components/BenchmarkBoard.vue'
import SkillCatalog from './components/SkillCatalog.vue'
import SkillStatus from './components/SkillStatus.vue'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    enhanceAppWithTabs(app)
    app.component('BenchmarkBoard', BenchmarkBoard)
    app.component('SkillCatalog', SkillCatalog)
    app.component('SkillStatus', SkillStatus)
  },
} satisfies Theme
