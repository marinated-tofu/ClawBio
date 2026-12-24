// What the two accessibility scans share (a11y.ts: axe-core; a11y-visual.ts: IBM Equal Access): every
// page of the site, in light and dark, at a phone's and a desktop's width, a few pages at a time.
//   A11Y_SHARD=1/3 scans the first third of the pages, to split a run over machines.
//   A11Y_ONLY=<regular expression> scans only the pages whose address matches, while fixing one.
import os from 'node:os'
import { chromium } from 'playwright-core'
import type { Browser, Page } from 'playwright-core'
import { BASE, HOME_BASE, homePages, launchOptions, localOnly, pageSets, serve } from './lib.ts'

export const VIEWS = [
  { name: 'desktop-light', width: 1280, height: 800, scheme: 'light' },
  { name: 'desktop-dark', width: 1280, height: 800, scheme: 'dark' },
  { name: 'phone-light', width: 390, height: 844, scheme: 'light' },
  { name: 'phone-dark', width: 390, height: 844, scheme: 'dark' },
] as const
export type View = (typeof VIEWS)[number]

const NOT_FOUND = new Set([`${BASE}this-page-does-not-exist`, `${HOME_BASE}this-page-does-not-exist.html`])

/** Every hand-written page, every skill page, every root page and both 404 pages. */
export function everyPage(): string[] {
  const { handWritten, skills } = pageSets()
  const all = [...handWritten, ...skills, ...homePages(), ...NOT_FOUND]
  const [part = 1, parts = 1] = (process.env['A11Y_SHARD'] ?? '1/1').split('/').map(Number)
  const only = new RegExp(process.env['A11Y_ONLY'] ?? '', 'u')
  return all.filter((p, i) => i % parts === part - 1 && only.test(p))
}

async function open(browser: Browser, origin: string, view: View): Promise<Page> {
  const context = await browser.newContext({
    viewport: { width: view.width, height: view.height },
    deviceScaleFactor: 1,
    reducedMotion: 'reduce',
    colorScheme: view.scheme,
  })
  // VitePress keeps the chosen scheme in localStorage; set it so the toggle state matches.
  await context.addInitScript((s) => {
    localStorage.setItem('vitepress-theme-appearance', s)
  }, view.scheme)
  await localOnly(context, origin)
  return context.newPage()
}

async function load(page: Page, origin: string, path: string): Promise<void> {
  const res = await page.goto(origin + path, { waitUntil: 'load' })
  const status = res?.status() ?? 0
  if (status !== (NOT_FOUND.has(path) ? 404 : 200)) {
    throw new Error(`HTTP ${String(status)}`)
  }
  // The page's own scripts have run: they put a stop on what scrolls, and take it off what does not.
  await page.waitForFunction(() => {
    const app = document.querySelector('#app')
    return app === null || '__vue_app__' in app
  })
  await page.evaluate(async () => {
    await document.fonts.ready
    await new Promise((resolve) => {
      setTimeout(resolve, 100)
    })
  })
}

/** Runs `scan` on every page in every view; a page that throws is reported by `onError`. */
export async function scanPages(
  pages: readonly string[],
  scan: (page: Page, path: string, view: View) => Promise<void>,
  onError: (path: string, view: View, message: string) => void,
): Promise<void> {
  const { origin, server } = await serve()
  const browser = await chromium.launch(launchOptions())
  const queue = VIEWS.flatMap((view) => pages.map((path) => ({ path, view })))
  // Chromium's own processes take the rest of the CPUs.
  const workers = Number(process.env['A11Y_JOBS'] ?? os.availableParallelism() + 1)
  const one = async (page: Page, path: string, view: View): Promise<void> => {
    try {
      await load(page, origin, path)
      await scan(page, path, view)
    } catch (error) {
      onError(path, view, error instanceof Error ? error.message : String(error))
    }
  }
  const work = async (): Promise<void> => {
    const tabs = new Map<View, Page>()
    for (let job = queue.shift(); job; job = queue.shift()) {
      const { path, view } = job
      const page = tabs.get(view) ?? (await open(browser, origin, view))
      tabs.set(view, page)
      await one(page, path, view)
    }
  }
  try {
    await Promise.all(Array.from({ length: workers }, work))
  } finally {
    await browser.close()
    server.close()
  }
}
