// Every component of a page is drawn by its own Vue app (@astrojs/vue). VitePress' components, such as
// the feature cards, read the site's settings while they are drawn, which only the build does.
import type { App } from 'vue'

export default async function setup(app: App): Promise<void> {
  if (import.meta.env.SSR) {
    const { provideSite } = await import('./frame.ts')
    provideSite(app)
  }
}
