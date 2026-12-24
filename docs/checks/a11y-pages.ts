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

/** The menus and boxes that are closed in every page: what opens each, and where it is there: `text` is the size of the text, in %. */
const CLOSED: Readonly<
  Record<string, { views: string; width?: number; text?: number; button: string; opened: string }>
> = {
  menu: { views: 'phone', button: '.VPNavBarHamburger', opened: '#VPNavScreen' },
  sidebar: { views: 'phone', button: '.VPLocalNav .menu', opened: '.VPSidebar.open' },
  outline: { views: 'phone', button: '.VPLocalNavOutlineDropdown button', opened: '.VPLocalNavOutlineDropdown .items' },
  more: { views: 'desktop', width: 800, text: 150, button: '.VPNavBarExtra > button', opened: '.VPNavBarExtra .menu' },
  search: { views: '', button: '.VPNavBarSearchButton', opened: '.VPLocalSearchBox' },
}
/** A page with one of them open is an address of its own: `/docs/usage?open=menu`. */
const openedIn = (path: string): (typeof CLOSED)[string] | undefined => CLOSED[path.split('?open=')[1] ?? '']

const NOT_FOUND = new Set([`${BASE}this-page-does-not-exist`, `${HOME_BASE}this-page-does-not-exist.html`])

/** Every hand-written page, every skill page, every root page, both 404 pages, and a page with each menu open. */
export function everyPage(): string[] {
  const { handWritten, skills } = pageSets()
  const all = [
    ...handWritten,
    ...skills,
    ...homePages(),
    ...NOT_FOUND,
    ...Object.keys(CLOSED).map((name) => `${BASE}usage?open=${name}`),
  ]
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

const sizeFor = (path: string, view: View): { width: number; height: number } => ({
  width: openedIn(path)?.width ?? view.width,
  height: view.height,
})

/** Opens the menu or the search box that the address names. */
async function openPart(page: Page, path: string): Promise<void> {
  const closed = openedIn(path)
  if (closed) {
    await page.evaluate((text) => {
      document.documentElement.style.fontSize = `${String(text)}%`
    }, closed.text ?? 100)
    await page.click(closed.button)
    await page.waitForSelector(closed.opened, { state: 'visible' })
  }
}

async function load(page: Page, origin: string, path: string): Promise<void> {
  const res = await page.goto(origin + path, { waitUntil: 'load' })
  const status = res?.status() ?? 0
  if (status !== (NOT_FOUND.has(path) ? 404 : 200)) {
    throw new Error(`HTTP ${String(status)}`)
  }
  await page.evaluate(async () => {
    await document.fonts.ready
    // The page's script puts a stop on what scrolls, and takes it off what does not.
    await new Promise((resolve) => {
      setTimeout(resolve, 100)
    })
  })
  await openPart(page, path)
}

/** Runs `scan` on every page in every view; a page that throws is reported by `onError`. */
export async function scanPages(
  pages: readonly string[],
  scan: (page: Page, path: string, view: View) => Promise<void>,
  onError: (path: string, view: View, message: string) => void,
): Promise<void> {
  const { origin, server } = await serve()
  const browser = await chromium.launch(launchOptions())
  const queue = VIEWS.flatMap((view) =>
    pages.filter((path) => view.name.startsWith(openedIn(path)?.views ?? '')).map((path) => ({ path, view })),
  )
  // Chromium's own processes take the rest of the CPUs.
  const workers = Number(process.env['A11Y_JOBS'] ?? os.availableParallelism() + 1)
  const one = async (page: Page, path: string, view: View): Promise<void> => {
    try {
      await page.setViewportSize(sizeFor(path, view))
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
