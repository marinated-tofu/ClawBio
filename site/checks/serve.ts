// Serves .vitepress/dist under DOCS_BASE (default /docs/) the way GitHub Pages does with clean URLs.
//   npm run serve:dist            (PORT=4173 by default)
import { BASE, serve } from './lib.ts'

const { origin } = await serve(Number(process.env['PORT'] ?? 4173))
console.log(`Serving .vitepress/dist at ${origin}${BASE}`)
