// The site's one navigation, as on vite.dev: a tree of sections. The top bar (and the phone menu,
// which VitePress builds from the same items) shows one entry per section, and a section's
// dropdown lists its groups; the sidebar of every page in a section shows that section, under the
// same name, with the same groups. Every page of the site belongs to exactly one section
// (sectionOf), which also lights its top-bar entry. tests/unit/nav.test.ts holds the tree to that.
// Links are site paths without the base: the docs under /docs/, the root pages at the root.
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import type { DefaultTheme } from 'vitepress'

interface NavPage {
  readonly text: string
  readonly link: string
}
interface NavGroup {
  readonly text: string
  readonly items: readonly NavPage[]
  readonly collapsed?: boolean
}
export interface NavSection {
  readonly text: string
  readonly link: string
  /** URL folders whose every page is in this section (unless a page is listed in another section). */
  readonly folders: readonly string[]
  readonly groups: readonly NavGroup[]
  /** Shown as a dropdown of its groups in the top bar (else a link to `link`). */
  readonly dropdown?: boolean
}

interface Inputs {
  readonly skills: readonly { name: string; title: string; status: string }[]
  readonly skillCount: number
  /** Generated folder groups (.vitepress/generated/sidebar.json), keyed by docs folder. */
  readonly folders: Record<string, DefaultTheme.SidebarItem[]>
  /** The site/ folder. */
  readonly site: string
}

const page = (text: string, link: string): NavPage => ({ text, link })
const group = (text: string, items: [string, string][], collapsed = false): NavGroup => ({
  text,
  collapsed,
  items: items.map(([t, link]) => page(t, link)),
})

/** Generated folder groups (docs-relative links) as nav groups under /docs/. */
const generated = (items: DefaultTheme.SidebarItem[] | undefined): NavGroup[] =>
  (items ?? []).map((g) => ({
    text: g.text ?? '',
    collapsed: true,
    items: (g.items ?? []).map((i) => page(i.text ?? '', `/docs${i.link ?? ''}`)),
  }))

/** A Markdown page's title, as its sidebar label: its first heading, else its frontmatter title, else the fallback. */
function titleOf(file: string, fallback: string): string {
  const text = readFileSync(file, 'utf8')
  const fm = /^---\n[\s\S]*?^title:\s*['"]?(.+?)['"]?\s*$/mu.exec(text)?.[1]
  const h = /^#\s+(.+)$/mu.exec(text.replace(/^---\n[\s\S]*?\n---\n/u, ''))?.[1]
  return (h ?? fm ?? fallback).trim()
}

/** The navigation tree. */
export function navTree({ skills, skillCount, folders, site }: Inputs): NavSection[] {
  const briefs = readdirSync(join(site, 'hackathon/projects'))
    .filter((f) => f.endsWith('.md'))
    .toSorted()
    .map((f): [string, string] => [
      titleOf(join(site, 'hackathon/projects', f), f.slice(0, -3)),
      `/docs/hackathon/projects/${f.slice(0, -3)}`,
    ])
  // A skill's label is its page's title (the readable name), as on the page itself.
  const byStatus = (status: string): NavPage[] =>
    skills.filter((s) => s.status === status).map((s) => page(s.title, `/docs/skills/${s.name}`))

  return [
    {
      text: 'Docs',
      link: '/docs/',
      folders: [
        '/docs/guide/',
        '/docs/deployment/',
        '/docs/tutorials/',
        '/docs/reference/',
        '/docs/contributing/',
        '/docs/community/',
      ],
      groups: [
        group('Getting started', [
          ['Start here', '/docs/'],
          ['Using ClawBio', '/docs/guide/usage'],
          ['Demo genome — The Corpasome', '/docs/guide/demo-genome'],
        ]),
        group('Concepts', [
          ['ClawBio architecture', '/docs/guide/concepts/architecture'],
          ['Skill lifecycle', '/docs/guide/concepts/skill-lifecycle'],
          ['Skill action contract', '/docs/guide/concepts/skill-action-contract'],
          ['Skill intent descriptors', '/docs/guide/concepts/skill-intents'],
          ['Data handling: what leaves your machine', '/docs/guide/concepts/data-handling'],
          ['Reproducibility guide', '/docs/guide/concepts/reproducibility'],
          ['Reference genome -- Corpas 30x WGS', '/docs/guide/concepts/reference-genome'],
        ]),
        group('Contributing and project', [
          ['Contributing to ClawBio', '/docs/contributing/'],
          ['Build a skill', '/docs/tutorials/build-a-skill'],
          ['Author a skill', '/docs/contributing/author-journey'],
          ['Integrate a framework', '/docs/contributing/framework-integration'],
          ['Governance', '/docs/community/governance'],
          ['Maintainers', '/docs/community/maintainers'],
          ['Security policy', '/docs/reference/security'],
          ['Changelog', '/docs/community/changelog'],
          ['Retired skills', '/docs/community/retired'],
          ['ClawBio brief', '/docs/community/brief'],
          ['License', '/docs/community/license'],
        ]),
        group('Tutorials', [
          ['Tutorials', '/docs/tutorials/'],
          ['Try Conversational Genome', '/docs/tutorials/conversational-genome'],
          ['Ask ClawBio in your browser', '/docs/tutorials/ask-clawbio'],
          ['Try ClawBio in Google Colab', '/docs/tutorials/run-your-first-skill'],
          ['Set up an AI coding agent', '/docs/tutorials/setup'],
          ['Penguins analysis', '/docs/tutorials/penguins-analysis'],
          ['Journal club slides', '/docs/tutorials/journal-club-slides'],
          ['Single Cell Portal', '/docs/tutorials/single-cell-portal'],
          ['Context management', '/docs/tutorials/context-management'],
          ['Agent Package Manager (APM)', '/docs/tutorials/apm'],
          ['Rules and memory', '/docs/tutorials/rules'],
          ['GitHub education — Free Copilot access', '/docs/tutorials/github-education'],
          ['Building custom agents', '/docs/tutorials/making-agents'],
          ['Agents: local to production', '/docs/tutorials/agents-local-to-production'],
          ['tmux sessions', '/docs/tutorials/tmux-sessions'],
          ['Minimal Telegram adapter tutorial', '/docs/tutorials/telegram-bot'],
        ]),
        group('How-to guides', [
          ['Pointing a custom domain at an OpenClaw webchat', '/docs/guide/how-to/custom-domain-webchat'],
          ['Packaging & distribution', '/docs/guide/how-to/releasing'],
        ]),
        group('Deployment', [['Deployment', '/docs/deployment/']]),
        group('Reference', [
          ['SKILL.md specification', '/docs/reference/skillmd-spec'],
          ['CLI reference', '/docs/reference/cli'],
          ['MCP server (deprecated)', '/docs/reference/mcp'],
        ]),
        ...generated(folders['/guide/']),
        ...generated(folders['/reference/']),
        ...generated(folders['/community/']),
      ],
    },
    {
      text: 'Skills',
      link: '/docs/skills/',
      folders: ['/docs/skills/'],
      groups: [
        group('Skills', [[`Skill Library (${skillCount})`, '/docs/skills/']]),
        { text: 'Core', items: byStatus('mvp') },
        { text: 'Extended', collapsed: true, items: byStatus('planned') },
      ],
    },
    {
      text: 'Benchmarks',
      link: '/benchmarks/',
      folders: ['/docs/benchmarks/'],
      groups: [
        group('Benchmarks', [
          ['We benchmark our skills. We publish the failures. We fix them', '/benchmarks/'],
          ['Atlas benchmark preflight', '/docs/benchmarks/atlas-preflight'],
          ['Validation and benchmarking', '/docs/guide/how-to/benchmarking'],
          ['ClawBio remediation plan', '/docs/benchmarks/remediation-plan'],
        ]),
      ],
    },
    {
      text: 'Events',
      link: '/events/',
      dropdown: true,
      // The two workshop decks (root pages, no sidebar) are reached from their workshop pages.
      folders: ['/events/', '/docs/hackathon/', '/docs/presentations/', '/workshop-slides/', '/workshop-gwas-slides/'],
      groups: [
        group('All events', [['Build agentic bioinformatics with us', '/events/']]),
        group('Workshops', [
          ['RNA-seq skill workshop', '/docs/tutorials/rnaseq-de-workshop'],
          ['Agentic variant interpretation', '/docs/tutorials/variant-interpretation-workshop'],
          ['Taller de interpretación de variantes', '/docs/tutorials/variant-interpretation-workshop-es'],
          ['GWAS workshop', '/docs/tutorials/gwas-workshop'],
          ['Exploring a personal genome at 30x depth', '/docs/tutorials/30x-wgs-workshop'],
        ]),
        group('Hackathon guide', [
          ['ClawBio hackathons: Agentic Genomics', '/docs/hackathon/'],
          ['Agentic tools tutorial', '/docs/hackathon/agentic-tools'],
        ]),
        group('Project briefs', briefs, true),
        group(
          'Past events',
          [
            ['Berlin 2026: the event', '/docs/hackathon/berlin/'],
            ['Berlin 2026: setup', '/docs/hackathon/berlin/setup'],
            ['Berlin 2026: Nebius quickstart', '/docs/hackathon/berlin/nebius-quickstart'],
            ['Berlin 2026: challenges', '/docs/hackathon/berlin/tracks'],
            ['Berlin 2026: challenge data', '/docs/hackathon/berlin/data/'],
          ],
          true,
        ),
        // One link: the Presentations page lists every talk, and its decks open in a new tab.
        group('Presentations', [['Presentations', '/docs/presentations/']]),
      ],
    },
    {
      text: 'Community',
      link: '/docs/community/',
      folders: ['/docs/research/'],
      groups: [
        group('Community', [
          ['Community', '/docs/community/'],
          ['Contributors', '/docs/community/contributors'],
          ['Genomics skills, in your editor. No bridge required', '/releases/v0.7.0/'],
          ['Related projects', '/docs/community/related-projects'],
        ]),
        group('Research', [
          ['Research projects', '/docs/research/'],
          ['Agentic genomics', '/definitions/'],
          ['Authored skills in agentic pharmacogenomics', '/docs/research/agentic-pgx-benchmark'],
          ['Genomebook', '/docs/research/genomebook'],
          [
            'Genomebook v0.2: Mendelian skill inheritance for LLM agent populations',
            '/docs/research/genomebook-report-v0.2',
          ],
        ]),
      ],
    },
  ]
}

/** A site path as VitePress' isActive sees it: no .html or .md, no index. */
export const normal = (path: string): string =>
  path
    .replace(/[?#].*$/u, '')
    .replace(/(?:index)?\.(?:html|md)$/u, '')
    .replace(/\/index$/u, '/')

/** The section a page (site path, no base) belongs to: the one listing it, else the one holding its folder. */
export function sectionOf(tree: readonly NavSection[], path: string): NavSection | undefined {
  const p = normal(path)
  const listed = tree.find((s) => s.groups.some((g) => g.items.some((i) => normal(i.link) === p)))
  if (listed) {
    return listed
  }
  return tree
    .flatMap((s) => s.folders.map((f) => [f, s] as const))
    .filter(([f]) => p.startsWith(f))
    .toSorted(([a], [b]) => b.length - a.length)[0]?.[1]
}

const escape = (s: string): string => s.replaceAll(/[.*+?^${}()|[\]\\]/gu, String.raw`\$&`)

/**
 * The regex that lights a section's top-bar entry: its folders, except pages other sections list
 * there, plus the pages it lists outside its folders. (Folders never nest across sections.)
 */
function activeMatch(tree: readonly NavSection[], section: NavSection): string {
  const inOwn = (p: string): boolean => section.folders.some((f) => p.startsWith(f))
  const links = (sections: readonly NavSection[]): string[] =>
    sections.flatMap((s) => s.groups.flatMap((g) => g.items.map((i) => normal(i.link))))
  const own = [...new Set(links([section]).filter((p) => !inOwn(p)))].map((p) => escape(p))
  const others = [...new Set(links(tree.filter((s) => s !== section)).filter((p) => inOwn(p)))].map((p) => escape(p))
  const folders = section.folders.map((f) => escape(f))
  const branches = [
    ...(own.length > 0 ? [`(?:${own.join('|')})$`] : []),
    ...(folders.length > 0
      ? [`${others.length > 0 ? `(?!(?:${others.join('|')})$)` : ''}(?:${folders.join('|')})`]
      : []),
  ]
  return `^(?:${branches.join('|')})`
}

/** The top bar (and phone menu): one entry per section; a dropdown section lists its groups. */
export function topBar(
  tree: readonly NavSection[],
): (DefaultTheme.NavItemWithLink | DefaultTheme.NavItemWithChildren)[] {
  return tree.map((s) =>
    s.dropdown === true
      ? {
          text: s.text,
          activeMatch: activeMatch(tree, s),
          items: s.groups.map((g) => ({ text: g.text, link: g.items[0]?.link ?? s.link })),
        }
      : { text: s.text, link: s.link, activeMatch: activeMatch(tree, s) },
  )
}

/**
 * The sidebar: each section, under its top-bar name, for every docs page in it (by folder, and by
 * page for a page listed in a folder another section holds). Root pages show no sidebar.
 */
export function sideBar(tree: readonly NavSection[]): DefaultTheme.SidebarMulti {
  const bySection = new Map(
    tree.map((s) => [
      s,
      [
        {
          text: s.text,
          // A group of one page by its own name is that page's link.
          items: s.groups.map((g) =>
            g.items.length === 1 && g.items[0]?.text === g.text
              ? { text: g.text, link: g.items[0].link }
              : {
                  text: g.text,
                  collapsed: g.collapsed ?? false,
                  items: g.items.map((i) => ({ text: i.text, link: i.link })),
                },
          ),
        },
      ] satisfies DefaultTheme.SidebarItem[],
    ]),
  )
  // VitePress takes the matching key with the most path segments, and the first of equals: longer
  // keys go first, so a page another section lists wins over the folder (or folder page) it sits in.
  // Root pages (outside /docs/) show no sidebar, so need no key.
  const folders = tree.flatMap((s) => s.folders.filter((f) => f.startsWith('/docs/')).map((f) => [f, s] as const))
  /** The section whose folder holds a path (the longest folder that starts it). */
  const byFolder = (path: string): NavSection | undefined =>
    folders.filter(([f]) => path.startsWith(f)).toSorted(([a], [b]) => b.length - a.length)[0]?.[1]
  // A page needs a key of its own only when its folder is another section's (or no section's):
  // VitePress writes the whole sidebar once per key into every page's site data.
  const pages = tree.flatMap((s) =>
    s.groups.flatMap((g) =>
      g.items
        .filter((i) => i.link.startsWith('/docs/') && byFolder(i.link) !== s)
        // A folder's own page (/docs/community/) in another section than the folder: its file's name, so
        // the key is not the folder's.
        .map((i) => [folders.some(([f]) => f === i.link) ? `${i.link}index` : i.link, s] as const),
    ),
  )
  const out: DefaultTheme.SidebarMulti = {}
  for (const [key, s] of [...pages, ...folders].toSorted(([a], [b]) => b.length - a.length)) {
    out[key] ??= bySection.get(s) ?? []
  }
  return out
}
