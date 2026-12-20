// The BioSkill Marketplace (marketplace.html): the types, sorting and filtering of its two tables.
// The rows themselves (curated agent-skill repositories from across GitHub and ClawBio's own early
// skills, as gathered in March 2026) are the `repos` and `nativeSkills` frontmatter of
// home/marketplace/index.md: a snapshot by design, as the page says "Data sourced from GitHub · March 2026".
import type { InjectionKey } from 'vue'

export type Readiness = 'ready' | 'partial' | 'not-ready'
/** A checklist mark: y done, p partly, n missing. */
export type Mark = 'y' | 'p' | 'n'

export interface Repo {
  org: string
  name: string
  url: string
  description: string
  /** Extra words the search box matches. */
  keywords: string
  skills: number
  /** Stars and forks for sorting (0 when unknown), and as shown. */
  stars: number
  starsText: string
  forks: number
  forksText: string
  readiness: Readiness
  tags: string[]
  checklist: [Mark, string][]
}

export interface NativeSkill {
  emoji: string
  name: string
  description: string
  status: string
  /** A green dot (runs today) or an amber one (SKILL.md only). */
  live: boolean
  python: boolean
  tests: number | null
  demo: boolean
}

export const READINESS_LABEL: Record<Readiness, string> = {
  ready: '✓ READY',
  partial: '~ PARTIAL',
  'not-ready': '— FRAMEWORK',
}
const READINESS_RANK: Record<Readiness, number> = { ready: 1, partial: 2, 'not-ready': 3 }
export const MARK_ICON: Record<Mark, string> = { y: '✓', p: '~', n: '—' }

export type SortValue = string | number
export interface Column<T> {
  label: string
  numeric: boolean
  align?: 'right' | 'center'
  value: (row: T) => SortValue
}

const tick = (yes: boolean): string => (yes ? MARK_ICON.y : MARK_ICON.n)

export const repoColumns: Column<Repo>[] = [
  { label: 'Repository', numeric: false, value: (r) => `${r.org}${r.name}` },
  { label: 'Description', numeric: false, value: (r) => r.description },
  { label: 'Skills', numeric: true, align: 'right', value: (r) => r.skills },
  { label: 'Stars', numeric: true, align: 'right', value: (r) => r.stars },
  { label: 'Forks', numeric: true, align: 'right', value: (r) => r.forks },
  { label: 'OpenClaw Ready', numeric: true, value: (r) => READINESS_RANK[r.readiness] },
  { label: 'Domains', numeric: false, value: (r) => r.tags.join('') },
]

export const skillColumns: Column<NativeSkill>[] = [
  { label: 'Skill', numeric: false, value: (s) => `${s.emoji}${s.name}` },
  { label: 'Description', numeric: false, value: (s) => s.description },
  { label: 'Status', numeric: false, value: (s) => s.status },
  { label: 'Python', numeric: false, align: 'center', value: (s) => tick(s.python) },
  { label: 'Tests', numeric: true, align: 'center', value: (s) => s.tests ?? 0 },
  { label: 'Demo', numeric: false, align: 'center', value: (s) => tick(s.demo) },
]

export interface Sort {
  column: number
  ascending: boolean
}

/** The next sort after a click on `column`: ascending first, then flipping on each click. */
export const nextSort = (current: Sort | null, column: number): Sort => ({
  column,
  ascending: current?.column === column ? !current.ascending : true,
})

/** Rows in the order of `sort` (a stable sort; numbers by value, text case-insensitively). */
export function sortRows<T>(rows: readonly T[], columns: readonly Column<T>[], sort: Sort | null): T[] {
  const column = sort === null ? undefined : columns[sort.column]
  if (sort === null || column === undefined) {
    return [...rows]
  }
  const { value, numeric } = column
  const direction = sort.ascending ? 1 : -1
  return rows.toSorted((a, b) => {
    const va = value(a)
    const vb = value(b)
    const order = numeric ? Number(va) - Number(vb) : String(va).toLowerCase().localeCompare(String(vb).toLowerCase())
    return direction * order
  })
}

// ---------- search and filter ----------

export type Filter = 'all' | Readiness

/** Whether a repository shows for a search text and a readiness filter. */
export function repoMatches(repo: Repo, query: string, filter: Filter): boolean {
  if (filter !== 'all' && repo.readiness !== filter) {
    return false
  }
  const q = query.toLowerCase()
  if (q === '') {
    return true
  }
  const text = [
    repo.keywords,
    repo.org,
    repo.name,
    repo.description,
    String(repo.skills),
    `★ ${repo.starsText}`,
    `☍ ${repo.forksText}`,
    READINESS_LABEL[repo.readiness],
    ...repo.tags,
  ]
  return text.join(' ').toLowerCase().includes(q)
}

/** "9 repos", "1 repo". */
export const repoCount = (n: number): string => `${String(n)} repo${n === 1 ? '' : 's'}`

/** The repository table's state, which MarketplacePage provides to each RepoRows. */
export interface RepoTable {
  /** Whether the repository's row is shown under the search and filter. */
  shown: (name: string) => boolean
  /** Whether the repository's readiness checklist is open. */
  isOpen: (name: string) => boolean
  toggle: (name: string) => void
}
export const REPO_TABLE: InjectionKey<RepoTable> = Symbol('repo table')
