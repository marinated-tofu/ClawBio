import type { Theme } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import 'virtual:group-icons.css'
import './styles.css'
import SkillCatalog from './components/SkillCatalog.vue'
import SkillStatus from './components/SkillStatus.vue'
import HomeQuickStart from './components/HomeQuickStart.vue'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('SkillCatalog', SkillCatalog)
    app.component('SkillStatus', SkillStatus)
    app.component('HomeQuickStart', HomeQuickStart)
  },
} satisfies Theme
