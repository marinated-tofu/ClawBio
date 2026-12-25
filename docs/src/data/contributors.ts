// ClawBio's contributors on GitHub, without the bots.
import contributors from './contributors.json' with { type: 'json' }
import { listFromGitHub, liveOr } from './github.ts'
import type { Person } from '../components/home/people.ts'

interface Contributor {
  readonly login: string
  readonly avatar_url: string
  readonly html_url: string
  readonly contributions: number
}

/** Who runs the project, from MAINTAINERS.md (tests/unit/people.test.ts checks each is named there). */
export const ROLES: Readonly<Record<string, string>> = {
  manuelcorpas: 'Lead maintainer',
  camlloyd: 'Second maintainer',
  'jaymoore-research': 'Repository admin',
}

/** AI agents' accounts, which GitHub lists as people. */
const AGENTS = new Set(['claude', 'cursoragent'])

export const { contributors: everyone, source } = await liveOr<{ contributors: Contributor[] }>(
  contributors,
  async () => {
    const all = await listFromGitHub<Contributor & { type: string }>('ClawBio/ClawBio/contributors')
    return { contributors: all.filter(({ type }) => type === 'User') }
  },
)

/** The contributors as the herd and the race show them (ContributorHerd.vue, ContributorRace.vue). */
export const people: Person[] = everyone
  .filter(({ login }) => !AGENTS.has(login))
  .map(({ login, html_url: url, contributions: commits }) => ({
    login,
    url,
    commits,
    role: ROLES[login],
  }))
