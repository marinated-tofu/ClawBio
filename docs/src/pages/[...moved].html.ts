import type { APIRoute, GetStaticPaths } from 'astro'
import { moved, redirectPage } from '../redirects.ts'
import { BASE } from '../site.ts'

export const getStaticPaths: GetStaticPaths = () =>
  Object.entries(moved).map(([from, to]) => ({
    params: {
      moved: from.endsWith('.html') ? from.slice(1, -'.html'.length) : `${from.slice(1).replace(/\/$/u, '')}/index`,
    },
    props: { to: to.startsWith('/') ? BASE + to.slice(1) : to },
  }))

export const GET: APIRoute<{ to: string }> = ({ props }) =>
  new Response(redirectPage(props.to, 'This page has moved to'))
