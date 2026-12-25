// Numbers from GitHub, read when the site is built. A committed snapshot stands in when GitHub does not
// answer, or when SITE_LIVE_NUMBERS=0 asks for a build that is the same each time (CI's audits and screenshots).
import { siteDate } from './dates.ts'

const PER_PAGE = 100

/** What GitHub's REST API answers for a path (GH_TOKEN raises its rate limit). */
export async function fromGitHub<T>(path: string): Promise<T> {
  const token = process.env['GH_TOKEN'] ?? process.env['GITHUB_TOKEN']
  const answer = await fetch(`https://api.github.com/repos/${path}`, {
    headers: { accept: 'application/vnd.github+json', ...(token ? { authorization: `Bearer ${token}` } : {}) },
    signal: AbortSignal.timeout(15_000),
  })
  if (!answer.ok) {
    throw new Error(`GitHub answered ${String(answer.status)} for ${path}`)
  }
  return (await answer.json()) as T
}

/** A whole list, page after page until a short one. */
export async function listFromGitHub<T>(path: string, page = 1): Promise<T[]> {
  const items = await fromGitHub<T[]>(
    `${path}${path.includes('?') ? '&' : '?'}per_page=${String(PER_PAGE)}&page=${String(page)}`,
  )
  return items.length < PER_PAGE ? items : [...items, ...(await listFromGitHub<T>(path, page + 1))]
}

/** What `read` gets from GitHub, or the snapshot; with the day it is from, and where it came from in words. */
export async function liveOr<T extends object>(
  snapshot: T & { readonly fetched: string },
  read: () => Promise<T>,
): Promise<T & { readonly fetched: string; readonly source: string }> {
  if (process.env['SITE_LIVE_NUMBERS'] !== '0') {
    try {
      const live = await read()
      return {
        ...live,
        fetched: new Date().toISOString().slice(0, 10),
        source: 'GitHub API, read when the site was built',
      }
    } catch (error) {
      console.warn(`[github] ${String(error)}; using the snapshot of ${snapshot.fetched}`)
    }
  }
  return { ...snapshot, source: `snapshot of ${siteDate(snapshot.fetched)}` }
}
