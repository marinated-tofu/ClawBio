import { skills } from './data/skills.ts'

interface Group {
  readonly text: string
  readonly closed?: boolean
  readonly pages: readonly string[]
}

export interface Section {
  readonly text: string
  readonly link: string
  readonly groups: readonly Group[]
  readonly also?: readonly string[]
}

const skillPages = (core: boolean): string[] =>
  skills.filter((skill) => skill.core === core).map(({ name }) => `/docs/skills/${name}`)

export const sections: readonly Section[] = [
  {
    text: 'Docs',
    link: '/docs/',
    groups: [
      { text: 'Getting started', pages: ['/docs/', '/docs/usage', '/docs/demo-genome'] },
      {
        text: 'Concepts',
        pages: [
          '/docs/architecture',
          '/docs/skill-lifecycle',
          '/docs/skill-action-contract',
          '/docs/skill-intents',
          '/docs/data-handling',
          '/docs/reproducibility',
          '/docs/benchmarking',
          '/docs/reference-genome',
        ],
      },
      {
        text: 'Contributing and project',
        pages: [
          '/docs/contributing/',
          '/docs/tutorials/build-a-skill',
          '/docs/contributing/author-journey',
          '/docs/contributing/framework-integration',
          '/docs/contributing/design-guidelines',
          '/docs/community/governance',
          '/docs/community/maintainers',
          '/docs/reference/security',
          '/docs/clawbio-brief',
        ],
      },
      {
        text: 'Tutorials',
        pages: [
          '/docs/tutorials/',
          '/docs/tutorials/conversational-genome',
          '/docs/tutorials/ask-clawbio',
          '/docs/tutorials/run-your-first-skill',
          '/docs/tutorials/setup',
          '/docs/tutorials/penguins-analysis',
          '/docs/tutorials/journal-club-slides',
          '/docs/tutorials/single-cell-portal',
          '/docs/tutorials/context-management',
          '/docs/tutorials/apm',
          '/docs/tutorials/rules',
          '/docs/tutorials/github-education',
          '/docs/tutorials/making-agents',
          '/docs/tutorials/agents-local-to-production',
          '/docs/tutorials/tmux-sessions',
          '/docs/tutorial-roboterri-install',
        ],
      },
      {
        text: 'How-to guides',
        pages: ['/docs/custom-domain-webchat', '/docs/conversational-interfaces', '/docs/releasing'],
      },
      { text: 'Deployment', pages: ['/docs/deployment/'] },
      { text: 'Reference', pages: ['/docs/reference/skillmd-spec', '/docs/reference/cli', '/docs/reference/mcp'] },
    ],
    also: ['/docs/reference/kitchen-sink'],
  },
  {
    text: 'Skills',
    link: '/docs/skills/',
    groups: [
      { text: 'Skills', pages: ['/docs/skills/'] },
      { text: 'Core', pages: skillPages(true) },
      { text: 'Extended', closed: true, pages: skillPages(false) },
    ],
  },
  {
    text: 'Events',
    link: '/events/',
    groups: [{ text: 'All events', pages: ['/events/'] }],
    also: ['/workshop-slides/', '/workshop-gwas-slides/'],
  },
  {
    text: 'Community',
    link: '/docs/community/',
    groups: [
      {
        text: 'Community',
        pages: [
          '/docs/community/',
          '/docs/community/contributors',
          '/releases/v0.7.0/',
          '/docs/community/related-projects',
        ],
      },
      { text: 'Research', pages: ['/docs/research/', '/definitions/', '/docs/research/agentic-pgx-benchmark'] },
    ],
  },
]

const pagesOf = ({ groups }: Section): string[] => groups.flatMap(({ pages }) => pages)

export const sectionOf = (address: string): Section | undefined =>
  sections.find((section) => [...pagesOf(section), ...(section.also ?? [])].includes(address))

export function around(address: string): { before: string | undefined; after: string | undefined } {
  const section = sectionOf(address)
  const pages = section ? pagesOf(section) : []
  const at = pages.indexOf(address)
  return at === -1 ? { before: undefined, after: undefined } : { before: pages[at - 1], after: pages[at + 1] }
}
