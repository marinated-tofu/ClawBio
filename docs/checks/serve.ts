// Serves the built site (.output) the way GitHub Pages does, for the browser tests.
//   npm run preview               (PORT=4173 by default)
import { BASE, serve } from './lib.ts'

const { origin } = await serve(Number(process.env['PORT'] ?? 4173))
console.log(`Serving the site at ${origin}${BASE}`)
