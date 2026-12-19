import { expect, test } from '@playwright/test'

const base = (process.env['DOCS_BASE'] ?? '/docs/').replace(/\/?$/u, '/')
const pages = {
  home: '',
  catalog: 'skills/',
  skill: 'skills/pharmgx-reporter',
  guide: 'guide/',
}

test.beforeEach(async ({ context, baseURL }, testInfo) => {
  const scheme = testInfo.project.use.colorScheme ?? 'light'
  // VitePress keeps the scheme in localStorage; match it to the project so the toggle agrees.
  await context.addInitScript((s) => {
    localStorage.setItem('vitepress-theme-appearance', s)
  }, scheme)
  // Only this site: third-party embeds and badges would make screenshots flaky.
  await context.route(
    (u) => u.origin !== new URL(baseURL ?? '').origin,
    async (r) => {
      await r.abort()
    },
  )
})

for (const [name, path] of Object.entries(pages)) {
  test(name, async ({ page }) => {
    await page.goto(base + path, { waitUntil: 'load' })
    // The site uses the system font stack, which differs between machines; pin the fonts that
    // Playwright's --with-deps installs everywhere so the Linux baselines hold on any runner.
    await page.addStyleTag({
      content: `*:not(pre, code, pre *, code *) { font-family: 'DejaVu Sans', 'Noto Color Emoji', sans-serif !important; }
        pre, code, pre *, code * { font-family: 'DejaVu Sans Mono', monospace !important; }`,
    })
    await page.evaluate(async () => {
      await document.fonts.ready
    })

    await expect(page).toHaveScreenshot(`${name}.png`, { fullPage: false })
  })
}
