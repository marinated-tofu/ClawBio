// The stars and forks of the projects on /docs/community/related-projects; the words are in the page.
import { fromGitHub, liveOr } from './github.ts'
import snapshot from './related-projects.json' with { type: 'json' }

const { numbers, source: from } = await liveOr<{ numbers: Record<string, { stars: number; forks: number }> }>(
  snapshot,
  async () => {
    const all = Object.keys(snapshot.numbers).map(async (name) => {
      const repo = await fromGitHub<{ stargazers_count: number; forks_count: number }>(name)
      return [name, { stars: repo.stargazers_count, forks: repo.forks_count }] as const
    })
    return { numbers: Object.fromEntries(await Promise.all(all)) }
  },
)

const count = (value: number | undefined): string => value?.toLocaleString('en-GB') ?? '?'
export const stars = (repo: string): string => count(numbers[repo]?.stars)
export const forks = (repo: string): string => count(numbers[repo]?.forks)
export const countedFrom = from
