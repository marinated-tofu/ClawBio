// The site's one navigation, as on vite.dev: a tree of sections. The top bar (and the phone menu,
// which VitePress builds from the same items) shows one entry per section, and a section's
// dropdown lists its groups; the sidebar of every page in a section shows that section, under the
// same name, with the same groups. Every page of the site belongs to exactly one section
// (sectionOf), which also lights its top-bar entry. tests/unit/nav.test.ts holds the tree to that.
// Links are site paths without the base: the docs under /docs/, the root pages at the root.
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { join, posix } from 'node:path'
import type { DefaultTheme } from 'vitepress'

interface NavPage {
  readonly text: string
  readonly link: string
  /** Static files (a deck's index.html) skip the SPA router. */
  readonly target?: '_self'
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
  readonly skills: readonly { name: string; status: string }[]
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

/** A page's title: its frontmatter title, else its first heading, else the fallback. */
function titleOf(file: string, fallback: string): string {
  const text = readFileSync(file, 'utf8')
  const fm = /^---\n[\s\S]*?^title:\s*['"]?(.+?)['"]?\s*$/mu.exec(text)?.[1]
  const h = file.endsWith('.html')
    ? /<title>([^<]+)<\/title>/u.exec(text)?.[1]
    : /^#\s+(.+)$/mu.exec(text.replace(/^---\n[\s\S]*?\n---\n/u, ''))?.[1]
  return (fm ?? h ?? fallback).replaceAll(/\s*[—|·-]\s*ClawBio\s*$/gu, '').trim()
}

/**
 * One entry per deck and talk, from the folders: site/presentations/ (Markdown pages, each
 * folder's index.md or a <name>.md) and public/presentations/ (decks still served as static HTML,
 * opened outside the SPA router). Other Markdown pages in a deck's folder follow it.
 */
function presentations(site: string): NavPage[] {
  const md = join(site, 'presentations')
  const pub = join(site, 'public/presentations')
  const names = new Set<string>()
  for (const dir of [md, pub]) {
    for (const e of existsSync(dir) ? readdirSync(dir, { withFileTypes: true }) : []) {
      if (e.isDirectory() || (e.name.endsWith('.md') && e.name !== 'index.md')) {
        names.add(e.name.replace(/\.md$/u, ''))
      }
    }
  }
  const pages: NavPage[] = []
  for (const name of [...names].toSorted()) {
    const folderIndex = join(md, name, 'index.md')
    const file = join(md, `${name}.md`)
    const deck = join(pub, name, 'index.html')
    if (existsSync(folderIndex)) {
      pages.push(page(titleOf(folderIndex, name), `/docs/presentations/${name}/`))
    } else if (existsSync(file)) {
      pages.push(page(titleOf(file, name), `/docs/presentations/${name}`))
    } else if (existsSync(deck)) {
      pages.push({ text: titleOf(deck, name), link: `/docs/presentations/${name}/`, target: '_self' })
    }
    const folder = join(md, name)
    const extra = existsSync(folder)
      ? readdirSync(folder, { recursive: true })
          .map(String)
          .filter((f) => f.endsWith('.md') && f !== 'index.md')
          .toSorted()
      : []
    for (const f of extra) {
      pages.push(
        page(titleOf(join(folder, f), f), `/docs/presentations/${name}/${posix.normalize(f).replace(/\.md$/u, '')}`),
      )
    }
  }
  return pages
}

/** The navigation tree. */
export function navTree({ skills, skillCount, folders, site }: Inputs): NavSection[] {
  const briefs = readdirSync(join(site, 'hackathon/projects'))
    .filter((f) => f.endsWith('.md'))
    .toSorted()
    .map((f): [string, string] => [f.slice(0, -3), `/docs/hackathon/projects/${f.slice(0, -3)}`])
  const byStatus = (status: string): NavPage[] =>
    skills.filter((s) => s.status === status).map((s) => page(s.name, `/docs/skills/${s.name}`))

  return [
    {
      text: 'Docs',
      link: '/docs/',
      folders: ['/docs/guide/', '/docs/deployment/', '/docs/tutorials/', '/docs/reference/'],
      groups: [
        group('Getting started', [
          ['Start here', '/docs/'],
          ['Introduction', '/docs/guide/'],
          ['Using ClawBio', '/docs/guide/usage'],
          ['Demo genome', '/docs/guide/demo-genome'],
        ]),
        group('Concepts', [
          ['Architecture', '/docs/guide/concepts/architecture'],
          ['Skill lifecycle', '/docs/guide/concepts/skill-lifecycle'],
          ['Skill action contract', '/docs/guide/concepts/skill-action-contract'],
          ['Skill intent descriptors', '/docs/guide/concepts/skill-intents'],
          ['Data handling & privacy', '/docs/guide/concepts/data-handling'],
          ['Reproducibility', '/docs/guide/concepts/reproducibility'],
          ['Reference genome', '/docs/guide/concepts/reference-genome'],
        ]),
        group('Tutorials', [
          ['Overview', '/docs/tutorials/'],
          ['Try Conversational Genome', '/docs/tutorials/conversational-genome'],
          ['Ask ClawBio in your browser', '/docs/tutorials/ask-clawbio'],
          ['Run your first skill', '/docs/tutorials/run-your-first-skill'],
          ['Build a skill', '/docs/tutorials/build-a-skill'],
          ['Setup', '/docs/tutorials/setup'],
          ['Penguins analysis', '/docs/tutorials/penguins-analysis'],
          ['Journal club slides', '/docs/tutorials/journal-club-slides'],
          ['Single Cell Portal', '/docs/tutorials/single-cell-portal'],
          ['Context management', '/docs/tutorials/context-management'],
          ['APM', '/docs/tutorials/apm'],
          ['Rules and memory', '/docs/tutorials/rules'],
          ['GitHub Education', '/docs/tutorials/github-education'],
          ['Building custom agents', '/docs/tutorials/making-agents'],
          ['Agents: local to production', '/docs/tutorials/agents-local-to-production'],
          ['tmux sessions', '/docs/tutorials/tmux-sessions'],
          ['Telegram bot', '/docs/tutorials/telegram-bot'],
        ]),
        group('How-to guides', [
          ['Conversational interfaces', '/docs/guide/how-to/conversational-interfaces'],
          ['Custom domain webchat', '/docs/guide/how-to/custom-domain-webchat'],
          ['Releasing', '/docs/guide/how-to/releasing'],
        ]),
        group('Deployment', [
          ['Overview', '/docs/deployment/'],
          ['Docker', '/docs/deployment/docker'],
          ['Railway', '/docs/deployment/railway'],
          ['Private cloud', '/docs/deployment/private-cloud'],
        ]),
        group('Reference', [
          ['SKILL.md spec', '/docs/reference/skillmd-spec'],
          ['CLI', '/docs/reference/cli'],
          ['MCP server (deprecated)', '/docs/reference/mcp'],
          ['Security policy', '/docs/reference/security'],
        ]),
        ...generated(folders['/guide/']),
        ...generated(folders['/reference/']),
      ],
    },
    {
      text: 'Skills',
      link: '/docs/skills/',
      folders: ['/docs/skills/'],
      groups: [
        group('Skills', [
          [`Catalog (${skillCount})`, '/docs/skills/'],
          ['Highlights', '/docs/skills/highlights'],
        ]),
        { text: 'MVP', items: byStatus('mvp') },
        { text: 'Planned', collapsed: true, items: byStatus('planned') },
      ],
    },
    {
      text: 'Benchmarks',
      link: '/benchmarks/',
      folders: ['/docs/benchmarks/'],
      groups: [
        group('Benchmarks', [
          ['Leaderboard', '/benchmarks/'],
          ['Atlas preflight', '/docs/benchmarks/atlas-preflight'],
          ['How to benchmark a skill', '/docs/guide/how-to/benchmarking'],
        ]),
      ],
    },
    {
      text: 'Events',
      link: '/docs/hackathon/',
      dropdown: true,
      folders: ['/docs/hackathon/', '/docs/presentations/'],
      groups: [
        group('Workshops', [
          ['RNA-seq skill workshop', '/docs/tutorials/rnaseq-de-workshop'],
          ['Variant interpretation', '/docs/tutorials/variant-interpretation-workshop'],
          ['Interpretación de variantes', '/docs/tutorials/variant-interpretation-workshop-es'],
          ['Variant interpretation slides', '/workshop-slides/'],
          ['GWAS workshop', '/docs/tutorials/gwas-workshop'],
          ['GWAS slides', '/workshop-gwas-slides/'],
          ['30x WGS workshop', '/docs/tutorials/30x-wgs-workshop'],
        ]),
        group('Berlin 2026', [
          ['The event', '/docs/hackathon/berlin/'],
          ['Setup', '/docs/hackathon/berlin/setup'],
          ['Nebius quickstart', '/docs/hackathon/berlin/nebius-quickstart'],
          ['Challenges', '/docs/hackathon/berlin/tracks'],
          ['Challenge data', '/docs/hackathon/berlin/data/'],
        ]),
        group('Hackathon guide', [
          ['Guide', '/docs/hackathon/'],
          ['Setup', '/docs/hackathon/setup'],
          ['Add Python', '/docs/hackathon/add-python'],
          ['Submit', '/docs/hackathon/submit'],
          ['Agentic tools', '/docs/hackathon/agentic-tools'],
        ]),
        group('Project briefs', briefs, true),
        {
          text: 'Presentations',
          collapsed: true,
          items: [page('All presentations', '/docs/presentations/'), ...presentations(site)],
        },
      ],
    },
    {
      text: 'Community',
      link: '/docs/community/',
      folders: ['/docs/community/', '/docs/contributing/', '/docs/research/', '/docs/reports/'],
      groups: [
        group('Community', [
          ['Overview', '/docs/community/'],
          ['Governance', '/docs/community/governance'],
          ['Maintainers', '/docs/community/maintainers'],
          ['Contributors', '/docs/community/contributors'],
          ['Changelog', '/docs/community/changelog'],
          ['Release notes v0.7.0', '/releases/v0.7.0/'],
          ['Retired skills', '/docs/community/retired'],
          ['License', '/docs/community/license'],
          ['Project brief', '/docs/community/brief'],
          ['Agent instructions (AGENTS.md)', '/docs/community/agents'],
          ['Security audit', '/docs/community/security-audit'],
          ['Remediation plan', '/docs/community/remediation-plan'],
          // W2 moves this page to /docs/community/related-projects.
          ['Related projects', '/marketplace/'],
        ]),
        group('Contributing', [
          ['Contributing a skill', '/docs/contributing/'],
          ['Author journey', '/docs/contributing/author-journey'],
          ['Framework integration', '/docs/contributing/framework-integration'],
          ['Design guidelines', '/docs/contributing/design-guidelines'],
        ]),
        group('Research', [
          ['Overview', '/docs/research/'],
          ['Agentic genomics: the definition', '/definitions/'],
          ['Agentic PGx benchmark', '/docs/research/agentic-pgx-benchmark'],
          ['Genomebook', '/docs/research/genomebook'],
        ]),
        group('This site', [
          ['About this docs site', '/docs/community/docs-site'],
          ['Before and after', '/docs/reports/before-after'],
        ]),
        ...generated(folders['/community/']),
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
          items: s.groups.map((g) => ({
            text: g.text,
            collapsed: g.collapsed ?? false,
            items: g.items.map((i) => ({ text: i.text, link: i.link, ...(i.target ? { target: i.target } : {}) })),
          })),
        },
      ] satisfies DefaultTheme.SidebarItem[],
    ]),
  )
  // VitePress takes the matching key with the most path segments, and the first of equals: longer
  // keys go first, so a page another section lists wins over the folder (or folder page) it sits in.
  const folders = tree.flatMap((s) => s.folders.map((f) => [f, s] as const))
  /** The section whose folder holds a path (the longest folder that starts it). */
  const byFolder = (path: string): NavSection | undefined =>
    folders.filter(([f]) => path.startsWith(f)).toSorted(([a], [b]) => b.length - a.length)[0]?.[1]
  // A page needs a key of its own only when its folder is another section's (or no section's):
  // VitePress writes the whole sidebar once per key into every page's site data.
  const pages = tree.flatMap((s) =>
    s.groups.flatMap((g) =>
      g.items.filter((i) => i.link.startsWith('/docs/') && byFolder(i.link) !== s).map((i) => [i.link, s] as const),
    ),
  )
  const out: DefaultTheme.SidebarMulti = {}
  for (const [key, s] of [...pages, ...folders].toSorted(([a], [b]) => b.length - a.length)) {
    out[key] ??= bySection.get(s) ?? []
  }
  return out
}
