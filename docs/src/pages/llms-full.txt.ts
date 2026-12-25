// Every page's Markdown in one file, for an agent that reads the whole site at once.
import type { APIRoute } from 'astro'
import { markdownOf, pages } from '../data/pages.ts'

export const GET: APIRoute = () =>
  new Response(
    pages
      .filter(({ address, search }) => search && address !== '/')
      .map((page) => markdownOf(page))
      .join('\n'),
  )
