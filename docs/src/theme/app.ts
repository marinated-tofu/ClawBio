import type { App } from 'vue'

/** Each Vue component of a page is an app of its own. VitePress' components read the site's settings, which only the build has. */
export default async function setup(app: App): Promise<void> {
  if (import.meta.env.SSR) {
    const { provideSite } = await import('./frame.ts')
    provideSite(app)
  }
}
