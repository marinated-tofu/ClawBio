// The switch between dark and light, in the top bar and its two menus. A script in
// the <head> (.vitepress/site-data.ts) sets the visitor's colours before the first paint; this keeps the
// switches' state and the choice.
import { keep } from './dom.ts'

const KEY = 'vitepress-theme-appearance'

/** No transitions while the colours change. */
const INSTANT = '*,*::before,*::after{transition:none!important}'

function mark(isDark: boolean): void {
  for (const button of document.querySelectorAll<HTMLElement>('.VPSwitchAppearance')) {
    button.setAttribute('aria-checked', String(isDark))
  }
}

function toggle(): void {
  const style = document.createElement('style')
  style.textContent = INSTANT
  document.head.append(style)
  const isDark = document.documentElement.classList.toggle('dark')
  keep('localStorage', KEY, isDark ? 'dark' : 'light')
  mark(isDark)
  // Reading a computed style applies the new colours before the rule goes away.
  getComputedStyle(style).getPropertyValue('opacity')
  style.remove()
}

export function appearance(): void {
  mark(document.documentElement.classList.contains('dark'))
  for (const button of document.querySelectorAll('.VPSwitchAppearance')) {
    button.addEventListener('click', toggle)
  }
}
