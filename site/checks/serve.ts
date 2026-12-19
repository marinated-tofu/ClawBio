// Serves the built site the way GitHub Pages does: the root pages (home/.vitepress/dist) at the root,
// beside the repository files the deploy stages, and the docs (.vitepress/dist) under DOCS_BASE
// (default /docs/) with clean URLs.
//   npm run serve:dist            (PORT=4173 by default, SERVE_HOST=0.0.0.0 to listen beyond loopback)
import { BASE, HOME_BASE, serve } from './lib.ts'

const { origin } = await serve(Number(process.env['PORT'] ?? 4173))
console.log(`Serving the root pages at ${origin}${HOME_BASE} and the docs at ${origin}${BASE}`)
