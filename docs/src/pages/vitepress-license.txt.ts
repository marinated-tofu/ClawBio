import { readFileSync } from 'node:fs'
import type { APIRoute } from 'astro'

const licence = new URL('LICENSE', import.meta.resolve('vitepress/package.json'))

/** The licence of the theme, which asks to go with every copy of it. */
export const GET: APIRoute = () => new Response(readFileSync(licence, 'utf8'))
