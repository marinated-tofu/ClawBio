// Shared helpers for the end-to-end accessibility specs.
import type { Page } from '@playwright/test'

export const DOCS = (process.env['DOCS_BASE'] ?? '/docs/').replace(/\/?$/u, '/')
export const ROOT = DOCS.replace(/docs\/$/u, '')

/** What the focused element looks like to a keyboard user. */
interface FocusStop {
  /** A short description: tag, id or class, and accessible text. */
  label: string
  /** Shows a focus indicator: an outline, a box-shadow ring or a border/background change. */
  indicator: boolean
  /** At least one of its centre and corners is the topmost element (WCAG 2.4.11, not entirely obscured). */
  unobscured: boolean
  /** Has a non-zero rendered size. */
  rendered: boolean
  /** Is the <body> (focus left the page's controls). */
  body: boolean
}

/** Press Tab and describe the newly focused element. */
export async function tab(page: Page, key: 'Tab' | 'Shift+Tab' = 'Tab'): Promise<FocusStop> {
  await page.keyboard.press(key)
  const stop = await page.evaluate(async () => {
    // Let a smooth scroll to the focused element finish: three frames without movement.
    await new Promise<void>((resolve) => {
      let last = Number.NaN
      let still = 0
      const frame = (): void => {
        still = scrollY === last ? still + 1 : 0
        last = scrollY
        if (still >= 3) {
          resolve()
        } else {
          requestAnimationFrame(frame)
        }
      }
      requestAnimationFrame(frame)
    })
    const active = document.activeElement
    if (!active || active === document.body) {
      return { label: 'body', indicator: false, unobscured: false, rendered: false, body: true }
    }
    // VitePress code groups are radio inputs hidden under their labels; the label shows the focus.
    const label = active.id ? document.querySelector(`label[for="${CSS.escape(active.id)}"]`) : null
    const el = active instanceof HTMLInputElement && active.type === 'radio' && label ? label : active
    const s = getComputedStyle(el)
    // Media elements with controls: focus goes to the browser's own controls, which draw their ring.
    const media = (el instanceof HTMLVideoElement || el instanceof HTMLAudioElement) && el.controls
    const ring =
      media ||
      (s.outlineStyle !== 'none' && s.outlineWidth !== '0px') ||
      (s.boxShadow !== 'none' && s.boxShadow !== '') ||
      s.textDecorationLine.includes('underline')
    const r = el.getBoundingClientRect()
    const points = [
      [r.left + r.width / 2, r.top + r.height / 2],
      [r.left + 1, r.top + 1],
      [r.right - 1, r.bottom - 1],
    ]
    const unobscured = points.some(([x = 0, y = 0]) => {
      const top = document.elementFromPoint(x, y)
      return top !== null && (el === top || el.contains(top) || top.contains(el))
    })
    const text = (el.getAttribute('aria-label') ?? el.textContent).trim().replaceAll(/\s+/gu, ' ').slice(0, 40)
    const name = el.id ? `#${el.id}` : `.${[...el.classList].slice(0, 2).join('.')}`
    return {
      label: `${el.tagName.toLowerCase()}${name} "${text}"`,
      indicator: ring,
      unobscured,
      rendered: r.width > 0 && r.height > 0,
      body: false,
    }
  })
  return stop
}

/** True when the document scrolls sideways at the current viewport width. */
export async function overflows(page: Page): Promise<boolean> {
  const wide = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)
  return wide
}

/** Wait for web fonts, so layout is final. */
export async function settle(page: Page): Promise<void> {
  await page.evaluate(async () => {
    await document.fonts.ready
  })
}
