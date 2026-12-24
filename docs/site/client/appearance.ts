// The switch between dark and light, in the top bar and its two menus. A script in the <head>
// (.vitepress/site-data.ts) sets the visitor's colours before the first paint.
import { stored } from './dom.ts'

export function appearance(): void {
  const { classList } = document.documentElement
  const switches = document.querySelectorAll('.VPSwitchAppearance')
  const mark = (): void => {
    for (const button of switches) {
      button.setAttribute('aria-checked', String(classList.contains('dark')))
    }
  }
  const change = (): void => {
    // No transitions while the colours change. Reading a style applies the new ones.
    const style = document.createElement('style')
    style.textContent = '*,*::before,*::after{transition:none!important}'
    document.head.append(style)
    stored('localStorage', 'vitepress-theme-appearance', classList.toggle('dark') ? 'dark' : 'light')
    mark()
    getComputedStyle(style).getPropertyValue('opacity')
    style.remove()
  }
  mark()
  for (const button of switches) {
    button.addEventListener('click', change)
  }
}
