// Generates every repository-sourced page of the docs site. Nothing here is hand-copied:
//
//  - every tracked *.md outside site/ (git ls-files)   -> one page each (routes below)
//  - skills/<name>/SKILL.md + skills/catalog.json      -> skills/<name>.md (+ .vitepress/parts/skills/<name>.md)
//  - skills/<name>/**/*.md (references, demos, evals)  -> skills/<name>/<path>.md sub-pages
//  - pyproject.toml, catalog.json, clawbio/cli.py       -> .vitepress/generated/facts.json
//  - bench_runs/leaderboard.json                         -> .vitepress/generated/leaderboard.json
//
// It then fails the build when:
//  - a tracked Markdown file has no page and is not listed in md-coverage-exclude.jsonc
//  - skills/catalog.json is missing a skill folder or lists a removed one (stale catalog)
//  - a docs.clawbio.ai (MkDocs) URL in data/legacy-urls.json has no page to land on
//  - an old clawbio.ai root URL in data/root-urls.json has no page or redirect, or a root page in
//    home/ is missing from it
//
// Generated files are gitignored (see site/.gitignore) and listed in
// .vitepress/generated/manifest.json so the next run removes exactly them.
import { execFileSync } from 'node:child_process'
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  statSync,
  writeFileSync,
} from 'node:fs'
import { dirname, join, posix, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import matter from 'gray-matter'
import { STATUS_LABEL, rowView, siteDates, skillPage as skillSlug, summaryText, totals } from '../data/leaderboard.ts'
import type { BenchData, Status } from '../data/leaderboard.ts'
import type {
  Catalog,
  CatalogSkill,
  Facts,
  Leaderboard,
  LegacyUrl,
  SidebarGroup,
  SidebarLink,
  SkillFrontmatter,
  SkillIndexEntry,
} from '../types.ts'

const here = import.meta.dirname
const SITE = resolve(here, '../..')
const REPO = resolve(SITE, '..')
const GEN = join(SITE, '.vitepress/generated')
const GH = 'https://github.com/ClawBio/ClawBio'
const GH_BLOB = `${GH}/blob/main/`
const GH_TREE = `${GH}/tree/main/`
const RAW = 'https://raw.githubusercontent.com/ClawBio/ClawBio/main/'

/** Hand-picked routes for the repo's narrative docs; everything else is routed by folder. */
const SYNCED: Record<string, string> = {
  'docs/tutorial-roboterri-install.md': 'tutorials/telegram-bot',
  'docs/usage.md': 'guide/usage',
  'docs/demo-genome.md': 'guide/demo-genome',
  'docs/architecture.md': 'guide/concepts/architecture',
  'docs/skill-lifecycle.md': 'guide/concepts/skill-lifecycle',
  'docs/skill-action-contract.md': 'guide/concepts/skill-action-contract',
  'docs/skill-intents.md': 'guide/concepts/skill-intents',
  'docs/data-handling.md': 'guide/concepts/data-handling',
  'docs/reproducibility.md': 'guide/concepts/reproducibility',
  'docs/reference-genome.md': 'guide/concepts/reference-genome',
  'docs/custom-domain-webchat.md': 'guide/how-to/custom-domain-webchat',
  'docs/benchmarking.md': 'guide/how-to/benchmarking',
  'docs/releasing.md': 'guide/how-to/releasing',
  'docs/skill-highlights.md': 'skills/highlights',
  'docs/atlas-benchmark-preflight.md': 'benchmarks/atlas-preflight',
  'docs/CLAWBIO-BRIEF.md': 'community/brief',
  'GOVERNANCE.md': 'community/governance',
  'MAINTAINERS.md': 'community/maintainers',
  'REMEDIATION-PLAN.md': 'benchmarks/remediation-plan',
  'CHANGELOG.md': 'community/changelog',
  'GENOMEBOOK/REPORT-v0.2.md': 'research/genomebook-report-v0.2',
  // A sample report of the equity-scorer skill: listed under that skill's "More files".
  'examples/demo_report/report.md': 'skills/equity-scorer/heim-demo-report',
}

/**
 * Repository files with no page of their own: their text is in a hand-written page (the generator
 * writes it to .vitepress/generated/fragments/<fragment>.md, which that page includes with
 * `<!--@include: @/.vitepress/generated/fragments/<fragment>.md-->`), or a fuller page covers it.
 * Links to them go to `route`. `demote` keeps the file's title as an h2 under the page's own h1.
 */
export const MERGED: Record<string, { route: string; fragment?: string; demote?: boolean; append?: boolean }> = {
  // The getting-started guide covers the README.
  'README.md': { route: 'guide/' },
  // research/genomebook.md includes GENOMEBOOK/README.md, the fuller overview.
  'docs/genomebook.md': { route: 'research/genomebook' },
  'GENOMEBOOK/README.md': { route: 'research/genomebook', fragment: 'genomebook', demote: true },
  'CONTRIBUTING.md': { route: 'contributing/', fragment: 'contributing' },
  'SECURITY.md': { route: 'reference/security', fragment: 'security', demote: true },
  'docs/talks/london-bioinformatics-meetup-2026.md': {
    route: 'presentations/',
    fragment: 'london-bioinformatics-meetup-2026',
    demote: true,
  },
  // `append`: the file's text closes the generated page at `route`, its headings one level down.
  'RETIRED.md': { route: 'guide/concepts/skill-lifecycle', append: true },
  'docs/conversational-interfaces.md': { route: 'guide/how-to/custom-domain-webchat', append: true },
}

/**
 * Hand-written pages folded into another page: the file sits in .vitepress/parts/ (no page of its
 * own) and the generator writes it, headings one level down, to fragments/<fragment>.md for the page
 * that includes it. Its links are site links already.
 */
export const PARTS: Record<string, string> = {
  '.vitepress/parts/deployment/docker.md': 'deployment-docker',
  '.vitepress/parts/deployment/railway.md': 'deployment-railway',
  '.vitepress/parts/deployment/private-cloud.md': 'deployment-private-cloud',
  '.vitepress/parts/hackathon/setup.md': 'hackathon-setup',
  '.vitepress/parts/hackathon/first-skill.md': 'hackathon-first-skill',
  '.vitepress/parts/hackathon/add-python.md': 'hackathon-add-python',
  '.vitepress/parts/hackathon/submit.md': 'hackathon-submit',
}

/**
 * Repository files with no page : notes for developers
 * and AI agents, GitHub forms, data files, a removed bot's install guide. They stay in the
 * repository; a link to one goes to `route`, and redirects/docs.json sends its old address there.
 */
export const UNPUBLISHED: Record<string, string> = {
  'site/README.md': 'community/',
  'AGENTS.md': 'contributing/',
  'SECURITY-AUDIT.md': 'community/changelog',
  '.github/ISSUE_TEMPLATE/bug_report.md': 'contributing/',
  '.github/ISSUE_TEMPLATE/new_skill.md': 'contributing/',
  '.github/PULL_REQUEST_TEMPLATE.md': 'contributing/',
  'templates/SKILL-TEMPLATE.md': 'tutorials/build-a-skill',
}

/**
 * The decks in the repository's slides/ folder are published under public/presentations/ (publishDecks()):
 * their old URLs (clawbio.ai/slides/..., clawbio.github.io/ClawBio/slides/...) link there.
 */
export const SLIDES: [string, string][] = [
  ['slides/pitch/', 'presentations/vc-pitch-2026/'],
  ['slides/genomebook/', 'presentations/genomebook/'],
  ['slides/', 'presentations/top-1-percent-ai-user/'],
]

/** Folder -> section prefix, and the sidebar group each lands in. First match wins. */
const SECTIONS = [
  { from: 'GENOMEBOOK/', to: 'guide/genomebook/', group: 'Genomebook', sidebar: '/guide/' },
  { from: 'examples/', to: 'guide/examples/', group: 'Examples', sidebar: '/guide/' },
  { from: 'corpas-30x/', to: 'guide/examples/corpas-30x/', group: 'Examples', sidebar: '/guide/' },
  { from: 'commands/', to: 'reference/commands/', group: 'Agent commands', sidebar: '/reference/' },
  { from: 'clawbio/', to: 'reference/package/', group: 'Python package', sidebar: '/reference/' },
  { from: 'templates/', to: 'community/templates/', group: 'Templates', sidebar: '/community/' },
  { from: '.github/', to: 'community/github/', group: 'GitHub templates', sidebar: '/community/' },
  { from: 'docs/', to: 'guide/notes/', group: 'More notes', sidebar: '/guide/' },
  { from: '', to: 'community/repo/', group: 'Repository files', sidebar: '/community/' },
]

// HTML tags we let through from source markdown. Anything else that looks like a tag
// (`<output_dir>`, `<sample>`) is a placeholder and gets escaped so Vue compiles it.
const ALLOWED_TAGS = new Set(
  'a img br p div span details summary sub sup kbd b i em strong code pre table thead tbody tr td th picture source hr ul ol li h1 h2 h3 h4 blockquote'.split(
    ' ',
  ),
)

// ---------- inputs ----------
const tracked: string[] = (() => {
  try {
    return execFileSync('git', ['ls-files', '*.md'], { cwd: REPO, encoding: 'utf8' }).split('\n').filter(Boolean)
  } catch {
    // No git (tarball checkout): walk the tree instead.
    return readdirSync(REPO, { recursive: true })
      .map((f) => String(f).split('\\').join('/'))
      .filter((f) => f.endsWith('.md') && !/(^|\/)(node_modules|\.git)\//u.test(f))
  }
})()
/**
 * Internal files (test fixtures and notes, agent prompts, task skeletons) that get no page, so
 * links to them are dropped rather than pointing at a page nobody should read. Each needs a reason.
 */
const EXCLUDED: { path: string; reason: string }[] = (
  JSON.parse(
    readFileSync(join(SITE, 'md-coverage-exclude.jsonc'), 'utf8')
      .replaceAll(/^\s*\/\/.*$/gmu, '')
      .replaceAll(/,(\s*[}\]])/gu, '$1'),
  ) as { exclude: { path: string; reason: string }[] }
).exclude
const excludedPaths = new Set(EXCLUDED.map((e) => e.path))
const sources = tracked.filter((f) => (!f.startsWith('site/') || f === 'site/README.md') && !excludedPaths.has(f))

const skillsDir = join(REPO, 'skills')
const catalog = JSON.parse(readFileSync(join(skillsDir, 'catalog.json'), 'utf8')) as Catalog
const catalogByName = new Map<string, CatalogSkill>(catalog.skills.map((s) => [s.name, s]))
/** Skill folders scripts/generate_catalog.py leaves out of the catalogue on purpose (read, not copied). */
const excludedSkills = new Set(
  [
    ...(
      /EXCLUDED_FOLDERS\s*=\s*\{([^}]*)\}/u.exec(
        readFileSync(join(REPO, 'scripts/generate_catalog.py'), 'utf8'),
      )?.[1] ?? ''
    ).matchAll(/"([^"]+)"/gu),
  ].map((m) => m[1] ?? ''),
)
/** Every skill the catalogue may list: the site shows the same skills as skills/catalog.json. */
const skillNames = readdirSync(skillsDir)
  .filter((d) => existsSync(join(skillsDir, d, 'SKILL.md')) && !excludedSkills.has(d))
  .toSorted()

/** Unpublished by folder: skills' tool cards, AI evals, prompts and test notes. */
const UNPUBLISHED_FOLDERS: [RegExp, (m: RegExpExecArray) => string][] = [
  [/^skills\/([^/]+)\/(?:.+\/)?(?:galaxy_skills|evals|prompts|tests)\//u, (m) => `skills/${m[1] ?? ''}`],
  [/^skills\/([^/]+)\//u, (m) => (excludedSkills.has(m[1] ?? '') ? 'skills/' : '')],
]

/** The page a link to an unpublished file goes to, or undefined for a published file. */
function unpublished(path: string): string | undefined {
  if (UNPUBLISHED[path] !== undefined) {
    return UNPUBLISHED[path]
  }
  for (const [re, to] of UNPUBLISHED_FOLDERS) {
    const m = re.exec(path)
    const route = m ? to(m) : ''
    if (route !== '') {
      return route
    }
  }
  return undefined
}

const slug = (p: string): string =>
  p
    .split('/')
    .map((s) => s.toLowerCase().replaceAll(/[^a-z0-9._-]+/gu, '-'))
    .join('/')

/** The SECTIONS entry for a repo path (the last entry matches everything). */
const sectionOf = (path: string): (typeof SECTIONS)[number] =>
  SECTIONS.find((x) => path.startsWith(x.from)) ?? (SECTIONS.at(-1) as (typeof SECTIONS)[number])

/** repo path -> site route (no extension, no leading slash), or null for merged files */
function routeFor(path: string): string {
  const hidden = unpublished(path)
  if (hidden !== undefined) {
    return hidden
  }
  const merged = MERGED[path]
  if (merged) {
    return merged.route
  }
  if (SYNCED[path]) {
    return SYNCED[path]
  }
  let m = /^skills\/([^/]+)\/SKILL\.md$/u.exec(path)
  if (m?.[1]) {
    return `skills/${m[1]}`
  }
  m = /^skills\/([^/]+)\/(.+)\.md$/u.exec(path)
  if (m?.[1] && m[2]) {
    return `skills/${m[1]}/${slug(m[2])}`
  }
  m = /^skills\/([^/]+)\.md$/u.exec(path)
  if (m?.[1]) {
    return `skills/repo-${slug(m[1])}`
  }
  const s = sectionOf(path)
  return s.to + slug(path.slice(s.from.length).replace(/\.md$/u, ''))
}
const ROUTES = new Map(sources.map((p) => [p, routeFor(p)]))

// ---------- checks ----------
const problems: string[] = []

// ---------- placeholder text ----------
/** Template text left in a title ("Skill Name", "TODO", "Lorem ipsum"): never a page title. */
const PLACEHOLDER =
  /^(?:skill[ -]?name|your skill( name)?|my[- ]awesome[- ]skill|title|todo|tbd|lorem\b.*|untitled|xxx+)$/iu
/** A section heading, not a title ("Why This Exists", "Overview"): never a skill page's title. */
const GENERIC_HEADING =
  /^(?:why this exists|why (?:it|this skill) exists|overview|introduction|intro|about|summary|description|background|usage|purpose|motivation|what (?:it|this skill) does|quick ?start|getting started)$/iu

// ---------- output bookkeeping ----------
const manifestFile = join(GEN, 'manifest.json')
const previous = new Set<string>(
  existsSync(manifestFile) ? (JSON.parse(readFileSync(manifestFile, 'utf8')) as string[]) : [],
)
const written: string[] = []
/** The longest run of whole sentences (else words) of a paragraph that fits a meta description. */
const DESCRIPTION_MAX = 160
const DESCRIPTION_MIN = 20

/**
 * A page's own meta description: its first paragraph of prose (headings, HTML, code, tables, lists,
 * images and callouts skipped; links and emphasis kept as their text), so no two pages share the
 * site's default. Empty when the page has no prose paragraph.
 */
function firstParagraph(markdown: string): string {
  let fence = false
  const para: string[] = []
  for (const line of markdown.split('\n')) {
    const t = line.trim()
    if (/^(?:```|~~~)/u.test(t)) {
      fence = !fence
      continue
    }
    const skip = fence || /^(?:#|<|\||:::|!\[|[-*+] |\d+\. |>|---|\{\{|\[!)/u.test(t)
    if (t === '' || skip) {
      if (para.length > 0) {
        break
      }
      continue
    }
    para.push(t)
  }
  const text = para
    .join(' ')
    .replaceAll(/!?\[([^\]]*)\]\([^)]*\)(?:\{[^}]*\})?/gu, '$1')
    .replaceAll(/[*_`]+/gu, '')
    .replaceAll(/\s+/gu, ' ')
    .trim()
  if (text.length <= DESCRIPTION_MAX) {
    return text.length >= DESCRIPTION_MIN ? text : ''
  }
  const sentences = text.match(/[^.!?]+[.!?]+(?:\s|$)/gu) ?? []
  let cut = ''
  for (const sentence of sentences) {
    if ((cut + sentence).trim().length > DESCRIPTION_MAX) {
      break
    }
    cut += sentence
  }
  if (cut.trim().length >= DESCRIPTION_MIN) {
    return cut.trim()
  }
  return `${text.slice(0, DESCRIPTION_MAX - 1).replace(/\s+\S*$/u, '')}…`
}

const usedDescriptions = new Set<string>()

/** The page with a `description:` from its first paragraph when its front matter has none. */
function withDescription(content: string, route: string): string {
  const { data, content: body } = matter(content)
  if (typeof data['description'] === 'string' && data['description'].trim() !== '') {
    return content
  }
  const title = typeof data['title'] === 'string' ? data['title'] : (/^#\s+(.+)$/mu.exec(body)?.[1] ?? '')
  let description = firstParagraph(body)
  // A page with no prose paragraph (a list, a table, a report) is described by its title.
  if (description === '' && title.trim() !== '') {
    description = `${title.replaceAll(/[*_`]+/gu, '').trim()}.`
  }
  // Two pages with the same first paragraph (copies of one example) are told apart by their titles.
  if (usedDescriptions.has(description) && title.trim() !== '') {
    description = `${title.replaceAll(/[*_`]+/gu, '').trim()}: ${description}`
  }
  // Still the same (two copies of one example report): the folder it is in tells them apart.
  if (usedDescriptions.has(description)) {
    description = `${description} (${posix.basename(posix.dirname(route))})`
  }
  if (description === '') {
    return content
  }
  usedDescriptions.add(description)
  const fm = /^---\n([\s\S]*?)\n---\n/u.exec(content)
  const line = `description: ${JSON.stringify(description)}`
  if (fm === null) {
    return `---\n${line}\n---\n\n${content}`
  }
  const kept = (fm[1] ?? '').split('\n').filter((l) => !l.startsWith('description:'))
  return `---\n${[...kept, line].join('\n')}\n---\n${content.slice(fm[0].length)}`
}

/** Shell commands: a bare code block whose first line starts with one is `bash`, any other `text`. */
const SHELL =
  /^\s*(?:\$ |pip3? |git |cd |python3? |uv |npm |npx |clawbio |export |curl |docker |bash |conda |mkdir |ls |source |brew |gh )/u

/** Every code block names its language: a bare fence gets `bash` (a command) or `text`. */
function withFenceLanguages(markdown: string): string {
  const lines = markdown.split('\n')
  let open: string | null = null
  for (const [i, line] of lines.entries()) {
    const fence = /^(\s*)(`{3,}|~{3,})(.*)$/u.exec(line)
    if (fence === null) {
      continue
    }
    const [, indent = '', marks = '', info = ''] = fence
    if (open === null) {
      open = marks
      if (info.trim() === '') {
        lines[i] = `${indent}${marks}${SHELL.test(lines[i + 1] ?? '') ? 'bash' : 'text'}`
      }
    } else if (marks.startsWith(open) && info.trim() === '') {
      open = null
    }
  }
  return lines.join('\n')
}

function out(route: string, page: string): void {
  const content = withFenceLanguages(withDescription(page, route))
  const rel = `${route}.md`
  const file = join(SITE, rel)
  if (existsSync(file) && !previous.has(rel)) {
    throw new Error(`[generate] refusing to overwrite hand-written ${rel}`)
  }
  mkdirSync(dirname(file), { recursive: true })
  writeFileSync(file, content)
  written.push(rel)
}

// ---------- markdown sanitising ----------
/** Map a repo-relative path (+ optional #hash) to a site link or a GitHub URL. */
function mapLink(repoPath: string, hash: string): string {
  const norm = posix.normalize(repoPath).replace(/\/$/u, '')
  // An unpublished file's anchors are not on the page its links go to.
  const hidden = unpublished(norm)
  if (hidden !== undefined) {
    return `/${hidden}`
  }
  let target
  const md = ROUTES.get(norm) ?? ROUTES.get(`${norm}/README.md`)
  const skill = /^skills\/([^/]+)$/u.exec(norm)
  if (md) {
    target = `/${md}`
  } else if (skill?.[1] && skillNames.includes(skill[1])) {
    target = `/skills/${skill[1]}`
  } else if (norm === 'skills') {
    target = '/skills/'
  } else if (norm === '.' || norm === '') {
    target = GH
  } else {
    const abs = join(REPO, norm)
    const isDir = existsSync(abs) && statSync(abs).isDirectory()
    target = `${isDir ? GH_TREE : GH_BLOB}${norm}`
  }
  return target + (hash || '')
}

const LINK_RE = /(!?\[[^\]]*\]\()([^)\s]+)((?:\s+"[^"]*")?\))/gu
const ATTR_RE = /\b(href|src)="([^"]+)"/gu

/** A link to a deck under slides/ on clawbio.ai or GitHub Pages -> the docs' copy, else null. */
function slidesLink(url: string): string | null {
  const m = /^https:\/\/(?:clawbio\.ai|clawbio\.github\.io\/ClawBio)\/(slides\/[^#?]*)(#.*)?$/u.exec(url)
  const [, path, hash = ''] = m ?? []
  if (path === undefined) {
    return null
  }
  const [from, to] = SLIDES.find(([f]) => `${path}/`.startsWith(f)) ?? []
  if (from === undefined || to === undefined) {
    return null
  }
  const rest = `${path}/`.slice(from.length).replace(/\/$/u, '')
  return `/${to}${rest === '' || rest.endsWith('/') ? `${rest}index.html` : rest}${hash}`
}

/** A GitHub link to a repository file the site renders -> its page; anything else stays as is. */
function githubLink(url: string): string {
  const m = /^https:\/\/github\.com\/ClawBio\/ClawBio\/(?:blob|tree)\/main\/([^#?]+)(#.*)?$/u.exec(url)
  if (!m?.[1] || /^#L\d/u.test(m[2] ?? '')) {
    return url
  }
  const target = mapLink(decodeURI(m[1]), m[2] ?? '')
  return target.startsWith('/') ? target : url
}

function rewriteUrl(url: string, srcFile: string, isImage: boolean): string {
  if (!isImage && url.startsWith('https:')) {
    return slidesLink(url) ?? githubLink(url)
  }
  if (/^(?:[a-z][a-z0-9+.-]*:|#|\/\/)/iu.test(url)) {
    return url
  }
  const [pathPart, hash = ''] = url.split(/(?=#)/u)
  const path = pathPart ?? ''
  const repoPath = url.startsWith('/') ? path.slice(1) : posix.join(posix.dirname(srcFile), path)
  if (isImage) {
    return `${RAW}${posix.normalize(repoPath)}`
  }
  return mapLink(decodeURI(repoPath), hash)
}

function escapeTags(line: string): string {
  // Leave autolinks (<https://...>) alone; escape unknown/placeholder tags.
  return line.replaceAll(
    /<(\/?)([A-Za-z][\w:-]*)([^<>]*)(>?)/gu,
    (all, slash: string, name: string, rest: string, close: string) => {
      if (/^(https?|mailto):?/iu.test(name) && !slash) {
        return all
      }
      if (ALLOWED_TAGS.has(name.toLowerCase()) && close) {
        return all
      }
      return `&lt;${slash}${name}${rest}${close ? '&gt;' : ''}`
    },
  )
}

/** Rewrite links (unless rewrite=false) and make arbitrary GitHub markdown safe for VitePress/Vue. */
function sanitize(md: string, srcFile: string, rewrite = true): string {
  let fence: string | null = null
  const res: string[] = []
  for (let line of md.split('\n')) {
    const f = /^\s*(`{3,}|~{3,})/u.exec(line)
    if (f) {
      if (!fence) {
        fence = f[1] ?? null
      } else if (line.trim().startsWith(fence)) {
        fence = null
      }
      res.push(line)
      continue
    }
    if (fence) {
      res.push(line)
      continue
    }
    if (rewrite) {
      line = line
        .replaceAll(
          LINK_RE,
          (_, a: string, url: string, b: string) => a + rewriteUrl(url, srcFile, a.startsWith('!')) + b,
        )
        .replaceAll(ATTR_RE, (_, attr: string, url: string) => `${attr}="${rewriteUrl(url, srcFile, attr === 'src')}"`)
    }
    // Escape prose outside inline code spans; mustaches would be evaluated by Vue.
    line = line
      .split(/(`+[^`]*`+)/u)
      .map((part, i) =>
        i % 2 ? part : escapeTags(part).replaceAll('{{', '&#123;&#123;').replaceAll('}}', '&#125;&#125;'),
      )
      .join('')
    res.push(line)
  }
  // An unclosed fence would swallow the rest of the page; close it.
  if (fence) {
    res.push(fence)
  }
  return res.join('\n')
}

const stripFirstH1 = (md: string): string => md.replace(/^\s*#\s+(.+)\n/u, '')
const firstH1 = (md: string): string | undefined => /^#\s+(.+)$/mu.exec(md)?.[1]?.trim()
const yamlStr = (s: string): string => JSON.stringify(s)
const cleanTitle = (t: unknown): string =>
  String(t)
    .replace(/^[^\p{L}\p{N}]+\s*/u, '')
    .replaceAll(/[`*_]/gu, '')
    .trim()

/** Split frontmatter from the body; a file whose frontmatter won't parse keeps its body only. */
function parseText(raw: string, src: string): { content: string; data: Record<string, unknown> } {
  try {
    const { content, data } = matter(raw)
    return { content, data }
  } catch (error) {
    const e = error as { reason?: string; message?: string }
    console.warn(`[generate] ${src}: frontmatter not parseable (${e.reason ?? e.message}); body only`)
    return { content: raw.replace(/^---[\s\S]*?\n---\n/u, ''), data: {} }
  }
}

function parse(src: string): { content: string; data: Record<string, unknown> } {
  return parseText(readFileSync(join(REPO, src), 'utf8'), src)
}

// ---------- generic pages ----------
// Sidebar key -> group -> items.
const groups = new Map<string, Map<string, SidebarLink[]>>()
function addSidebar(path: string, route: string, title: string): void {
  if (SYNCED[path]) {
    return
  }
  const s = sectionOf(path)
  const bySidebar = groups.get(s.sidebar) ?? new Map<string, SidebarLink[]>()
  const items = bySidebar.get(s.group) ?? []
  items.push({ text: title, link: `/${route}` })
  bySidebar.set(s.group, items)
  groups.set(s.sidebar, bySidebar)
}

/**
 * Generated tool cards, eval fixtures, test data and example outputs: rendered (every Markdown
 * file has a page) but left out of the local search index, which every reader downloads.
 */
const NOT_SEARCHED = /(?:^|\/)(?:galaxy_skills|evals|tests|fixtures|demo_report|expected_output|examples)\//u

/** A placeholder title fails the build, except in templates, whose placeholders are the point. */
function checkTitle(title: string, src: string): void {
  if (PLACEHOLDER.test(title) && !/(?:^|\/)templates\//u.test(src)) {
    problems.push(`${src}: placeholder title "${title}"`)
  }
}

/** Shift every heading outside code fences one level down (`#` -> `##`). */
function demoteHeadings(md: string): string {
  let fence: string | null = null
  return md
    .split('\n')
    .map((line) => {
      const f = /^\s*(`{3,}|~{3,})/u.exec(line)
      if (f) {
        if (fence === null) {
          fence = f[1] ?? null
        } else if (line.trim().startsWith(fence)) {
          fence = null
        }
        return line
      }
      return fence === null && /^#{1,5} /u.test(line) ? `#${line}` : line
    })
    .join('\n')
}

/**
 * Live numbers in repository Markdown: `<!--fact:stars-->767<!--/fact-->` reads 767 on GitHub and
 * the build's number on the site (site-facts.data.ts: the GitHub API, or its committed snapshot).
 */
const FACTS: Record<string, string> = {
  stars: "live.stars.toLocaleString('en-GB')",
  forks: "live.forks.toLocaleString('en-GB')",
  contributors: 'live.contributors',
  date: 'liveDate(live.githubDate)',
}
const FACT_RE = /<!--fact:(\w+)-->[\s\S]*?<!--\/fact-->/gu

/** The page's text with its fact markers bound to the build's numbers, and the script that loads them. */
function liveFacts(body: string, route: string, src: string): { body: string; script: string } {
  if (!body.includes('<!--fact:')) {
    return { body, script: '' }
  }
  const bound = body.replaceAll(FACT_RE, (_, name: string) => {
    const expr = FACTS[name]
    if (expr === undefined) {
      throw new Error(`[generate] ${src}: unknown fact "${name}" (known: ${Object.keys(FACTS).join(', ')})`)
    }
    return `{{ ${expr} }}`
  })
  const up = '../'.repeat(route.split('/').length - 1)
  return {
    body: bound,
    script:
      `<script setup>\nimport { data as live } from '${up || './'}.vitepress/data/site-facts.data.ts'\n` +
      // The site's one date format, "26 Jul 2026" (checks/consistency.mts); en-GB's short September is "Sept".
      "const liveDate = (iso) => { const d = new Date(iso); return [d.getUTCDate(), 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[d.getUTCMonth()], d.getUTCFullYear()].join(' ') }\n" +
      '</script>\n\n',
  }
}

function genericPage(src: string, route: string): string {
  const { content, data } = parse(src)
  const fallback = posix.basename(src, '.md').replaceAll(/[-_]+/gu, ' ')
  const title =
    cleanTitle((typeof data['title'] === 'string' ? data['title'] : '') || firstH1(content) || fallback) || fallback
  checkTitle(title, src)
  const { body, script } = liveFacts(sanitize(stripFirstH1(content), src).replaceAll(/^# /gmu, '## '), route, src)
  // MERGED files that close this page.
  const appended = Object.entries(MERGED)
    .filter(([, m]) => m.append === true && m.route === route)
    .map(([file]) => `\n\n${sanitize(demoteHeadings(parse(file).content.trim()), file)}`)
    .join('')
  out(
    route,
    `---\ntitle: ${yamlStr(title)}\nsource: ${yamlStr(src)}\n${NOT_SEARCHED.test(src) ? 'search: false\n' : ''}---\n\n${script}# ${title}\n\n` +
      `${body.trim() || '_This file is empty._'}${appended}\n`,
  )
  return title
}

/** A MERGED file's text for the hand-written page that includes it. */
function fragment(src: string, name: string, demote: boolean): void {
  const { content } = parse(src)
  const body = demote ? demoteHeadings(content.trim()) : stripFirstH1(content)
  mkdirSync(join(GEN, 'fragments'), { recursive: true })
  writeFileSync(join(GEN, 'fragments', `${name}.md`), `${withFenceLanguages(sanitize(body, src)).trim()}\n`)
}

/** A PARTS file's text for the hand-written page that includes it (its links are site links). */
function partFragment(rel: string, name: string): void {
  const { content } = parseText(readFileSync(join(SITE, rel), 'utf8'), rel)
  mkdirSync(join(GEN, 'fragments'), { recursive: true })
  writeFileSync(
    join(GEN, 'fragments', `${name}.md`),
    `${sanitize(demoteHeadings(content.trim()), rel, false).trim()}\n`,
  )
}

// ---------- skills ----------
/** A skill's frontmatter `name` made readable: "omics-target-evidence-mapper" -> "Omics target evidence mapper". */
function readableName(name: string): string {
  const words = name.replaceAll(/[-_]+/gu, ' ').trim()
  return words.charAt(0).toUpperCase() + words.slice(1)
}

/** A skill page whose title is template text or a section heading fails the build. */
function checkSkillTitle(title: string, src: string): void {
  if (PLACEHOLDER.test(title) || GENERIC_HEADING.test(title) || PLACEHOLDER.test(title.replaceAll(' ', '-'))) {
    problems.push(`${src}: skill page title "${title}" is template text or a section heading, not the skill's name`)
  }
}

/**
 * A skill page's title: its SKILL.md's first heading when that heading is a title, else its
 * frontmatter `name` made readable. A heading that is template text ("Skill Name") or a section
 * heading ("Why This Exists", "Overview") is not a title.
 */
function skillTitle(h1: string | undefined, name: string, src: string): string {
  const title = cleanTitle(h1 ?? '')
  const titled = title !== '' && !PLACEHOLDER.test(title) && !GENERIC_HEADING.test(title)
  const chosen = titled ? title : readableName(name)
  checkSkillTitle(chosen, src)
  return chosen
}

/** A file of .vitepress/data. */
const siteData = (file: string): unknown => JSON.parse(readFileSync(join(SITE, '.vitepress/data', file), 'utf8'))
const plainTags = siteData('skill-tags.json') as Record<string, string[]>

type SkillRecord = SkillIndexEntry & { evidence: NonNullable<CatalogSkill['maturity_evidence']>; body: string }

function skillRecord(name: string): SkillRecord {
  const src = `skills/${name}/SKILL.md`
  const { content, data } = parse(src)
  const fm = data as SkillFrontmatter
  const c: CatalogSkill = catalogByName.get(name) ?? { name }
  const meta = fm.metadata ?? {}
  const keywords = c.tags !== undefined && c.tags.length > 0 ? c.tags : (meta.tags ?? [])
  return {
    name,
    title: skillTitle(firstH1(content), name, src),
    description: (c.description || fm.description || '').trim(),
    status: c.status || 'planned',
    tier: c.maturity_tier || 'spec-only',
    version: c.version || meta.version || '',
    alias: c.cli_alias || meta.runtime?.alias || '',
    demo: c.demo_command || '',
    license: c.license || fm.license || '',
    author: meta.author || '',
    tags: plainTags[name] ?? [],
    keywords,
    category: keywords[0] || 'other',
    inCatalog: catalogByName.has(name),
    evidence: c.maturity_evidence ?? {},
    chaining: c.chaining_partners ?? [],
    src,
    body: content,
  }
}

// ---------- a skill page's example run and neighbours ----------
type SkillDemoData = Record<string, { result: string } & Record<string, unknown>>
interface SkillGraphData {
  themes: { id: string; name: string }[]
  skills: Record<string, { theme: string; links: string[] }>
}
const demos = siteData('skill-demos.json') as SkillDemoData
const graph = siteData('skill-graph.json') as SkillGraphData
/** A skill's page title, by name; filled before the pages are written. */
const skillTitles = new Map<string, string>()

/** Where a demo's values come from, in the words under it. */
function demoNote(s: SkillRecord, result: string): string {
  if (result.includes('Real counts')) {
    return 'Real ClinicalTrials.gov counts'
  }
  return s.tier === 'spec-only' ? 'Not built yet: shows the planned output' : 'Example data'
}

/** The front matter SkillDemo.vue and SkillNeighbours.vue read (JSON is YAML too). */
function skillExtras(s: SkillRecord): string {
  const demo = demos[s.name]
  const own = graph.skills[s.name]
  const lines: string[] = []
  if (demo) {
    lines.push(`demo: ${JSON.stringify({ ...demo, note: demoNote(s, demo.result) })}`)
  }
  if (own) {
    const back = Object.entries(graph.skills).filter(([, g]) => g.links.includes(s.name))
    const near = [...new Set([...own.links, ...back.map(([n]) => n)])].filter((n) => skillNames.includes(n))
    if (near.length > 0) {
      const node = (name: string): object => ({
        name,
        title: skillTitles.get(name) ?? readableName(name),
        theme: graph.skills[name]?.theme ?? own.theme,
      })
      const view = { title: 'Works with', skill: node(s.name), neighbours: near.slice(0, 10).map((n) => node(n)) }
      lines.push(`graph: ${JSON.stringify(view)}`)
    }
  }
  return lines.map((l) => `${l}\n`).join('')
}

const DEMO = `<script setup>
import words from '../.vitepress/data/demo-words.json'
</script>
`

const yesNo = (v: boolean | undefined): string => (v === true ? 'yes' : 'no')

function skillPage(s: SkillRecord, extras: [string, string, string][]): string {
  const rows = [
    ['Status', s.status === 'mvp' ? 'Core' : 'Extended'],
    ['Maturity tier', s.tier],
    ['Version', s.version && `\`${s.version}\``],
    ['CLI alias', s.alias && `\`${s.alias}\``],
    ['Demo', s.demo && `\`${s.demo}\``],
    ['License', s.license],
    ['Author', s.author],
    ['Tags', s.tags.join(', ')],
    ['Technical keywords', s.keywords.map((t) => `\`${t}\``).join(' ')],
    ['Has tests / demo', s.inCatalog ? `${yesNo(s.evidence.has_tests)} / ${yesNo(s.evidence.has_demo)}` : ''],
    ['Chains with', s.chaining.map((n) => (skillNames.includes(n) ? `[${n}](/skills/${n})` : n)).join(', ')],
  ].filter(([, v]) => v)
  const table = [
    '| Field | Value |',
    '| --- | --- |',
    ...rows.map(([k, v]) => `| ${k} | ${String(v).replaceAll('|', String.raw`\|`)} |`),
  ].join('\n')
  const body = sanitize(stripFirstH1(s.body), s.src).replaceAll(/^# /gmu, '## ')
  // Prose ported from docs.clawbio.ai; its links are site routes already.
  const guideSrc = `.vitepress/parts/skills/${s.name}.md`
  const guide = existsSync(join(SITE, guideSrc))
    ? `## Guide\n\n${sanitize(stripFirstH1(matter(readFileSync(join(SITE, guideSrc), 'utf8')).content), guideSrc, false)
        .replaceAll(/^(#{1,5}) /gmu, '#$1 ')
        .trim()}\n\n`
    : ''
  const more =
    extras.length > 0
      ? `## More files\n\n${extras.map(([t, r, p]) => `- [${t}](/${r}) <code>${p.slice(s.src.length - 8)}</code>`).join('\n')}\n`
      : ''
  return `---
title: ${yamlStr(s.title)}
description: ${yamlStr(s.description)}
outline: [2, 3]
${skillExtras(s)}---

${s.name in demos ? DEMO : ''}
# ${s.title} ${s.status === 'mvp' ? '<Badge type="tip" text="Core" />' : '<Badge type="info" text="Extended" />'}

${s.description ? `> ${sanitize(s.description, s.src)}\n` : ''}
${s.name in demos ? `<SkillDemo :demo="$frontmatter.demo" :words="words" name="${s.alias || s.name}" />\n` : ''}
${table}

${s.inCatalog ? '' : '::: warning Not in catalog.json\nThis skill has a SKILL.md but is not listed in `skills/catalog.json` yet.\n:::\n'}
${guide}## Skill specification

${body.trim()}

${more}`
}

// ---------- facts ----------
/** A dynamic version: __version__ in the file [tool.hatch.version] names. */
function hatchVersion(py: string): string {
  const path = /\[tool\.hatch\.version\]\s*\npath\s*=\s*"([^"]+)"/u.exec(py)?.[1]
  if (path === undefined || !existsSync(join(REPO, path))) {
    return ''
  }
  return /^__version__\s*=\s*"([^"]+)"/mu.exec(readFileSync(join(REPO, path), 'utf8'))?.[1] ?? ''
}

function pyproject(): { pythonVersion: string; version: string } {
  const py = readFileSync(join(REPO, 'pyproject.toml'), 'utf8')
  return {
    pythonVersion: /requires-python\s*=\s*"([^"]+)"/u.exec(py)?.[1] ?? '',
    version: /^version\s*=\s*"([^"]+)"/mu.exec(py)?.[1] ?? hatchVersion(py),
  }
}

/** The leaderboard (home/benchmarks/index.md, through DataList.vue) from bench_runs/leaderboard.json, as on clawbio.ai/benchmarks.html. */
/** Statuses the docs' leaderboard shows with another status's pill. */
const DOCS_TONE: Partial<Record<Status, Status>> = { infra: 'p0', regressed: 'watch' }

function leaderboard(skillCount: number): Leaderboard {
  const data = JSON.parse(readFileSync(join(REPO, 'bench_runs/leaderboard.json'), 'utf8')) as BenchData
  const sum = totals(data)
  return {
    meta: [
      { label: 'Last Run', value: siteDates(data.date), href: '' },
      {
        label: 'Bench',
        value: `clawbio_bench v${data.suite}`,
        href: 'https://github.com/biostochastics/clawbio_bench',
      },
      { label: 'Bench Author', value: data.author, href: '' },
      { label: 'ClawBio Commit', value: data.commit, href: `${GH}/commit/${data.commit}` },
    ],
    headline: `${String(sum.pass)} / ${String(sum.total)} tests passing (${sum.rate}%)`,
    summary: siteDates(summaryText(data, skillCount)),
    rows: data.rows.map((r) => {
      const view = rowView(r)
      // A regression has no pill colour of its own on clawbio.ai; the docs show it as "watch".
      const tone = DOCS_TONE[r.status] ?? r.status
      return {
        skill: r.skill,
        page: skillSlug(r.folder),
        pass: view.passText,
        rate: view.rateText,
        findings: view.findings,
        status: STATUS_LABEL[r.status],
        tone,
      }
    }),
  }
}

function checkCatalog(): void {
  const listed = new Set(catalog.skills.map((s) => s.name))
  // skillNames already leaves out the folders scripts/generate_catalog.py skips on purpose.
  const missing = skillNames.filter((n) => !listed.has(n))
  const removed = [...listed].filter((n) => !skillNames.includes(n))
  if (missing.length > 0 || removed.length > 0 || catalog.skill_count !== catalog.skills.length) {
    problems.push(
      `skills/catalog.json is stale (missing: ${missing.join(', ') || '-'}; removed: ${removed.join(', ') || '-'}). ` +
        'Run: python scripts/generate_catalog.py',
    )
  }
}

function checkCoverage(rendered: Set<string>): { total: number; excluded: number } {
  const missing = tracked.filter(
    (f) => !rendered.has(f) && !excludedPaths.has(f) && !(f.startsWith('site/') && f !== 'site/README.md'),
  )
  if (missing.length > 0) {
    problems.push(`Markdown files with no page:\n  ${missing.join('\n  ')}`)
  }
  const stale = EXCLUDED.filter((e) => !tracked.includes(e.path) || !e.reason.trim())
  if (stale.length > 0) {
    problems.push(
      `md-coverage-exclude.jsonc entries that are not tracked files or have no reason:\n  ${stale.map((e) => e.path).join('\n  ')}`,
    )
  }
  return {
    total: tracked.filter((f) => !f.startsWith('site/') || f === 'site/README.md').length,
    excluded: EXCLUDED.length,
  }
}

function pageExists(route: string): boolean {
  const r = route.replace(/^\//u, '').replace(/#.*$/u, '')
  if (r === '' || r.endsWith('/')) {
    return existsSync(join(SITE, r, 'index.md'))
  }
  return (
    existsSync(join(SITE, `${r}.md`)) || existsSync(join(SITE, r, 'index.md')) || existsSync(join(SITE, 'public', r))
  )
}

function checkLegacyUrls(): number {
  const legacy = JSON.parse(readFileSync(join(SITE, '.vitepress/data/legacy-urls.json'), 'utf8')) as LegacyUrl[]
  const bad = legacy.filter(([, to]) => !pageExists(to))
  if (bad.length > 0) {
    problems.push(`docs.clawbio.ai URLs with no page:\n  ${bad.map((b) => b.join(' -> ')).join('\n  ')}`)
  }
  return legacy.length
}

/**
 * The root pages' URLs (data/root-urls.json): each old clawbio.ai URL lands on a page of home/
 * (its source file must exist) or on an https redirect target, and every page of home/ is listed.
 */
function checkRootUrls(
  urls = JSON.parse(readFileSync(join(SITE, '.vitepress/data/root-urls.json'), 'utf8')) as LegacyUrl[],
  pages = readdirSync(join(SITE, 'home'), { recursive: true, encoding: 'utf8' })
    .filter((f) => f.endsWith('.md') && !f.startsWith('.vitepress'))
    .map((f) => `home/${f}`),
): number {
  const bad = urls.filter(([, to, source]) =>
    source === 'redirect' ? !to.startsWith('https://') : !existsSync(join(SITE, source)),
  )
  if (bad.length > 0) {
    problems.push(`clawbio.ai root URLs with no page:\n  ${bad.map((b) => b.join(' -> ')).join('\n  ')}`)
  }
  const listed = new Set(urls.map((entry) => entry[2]))
  const unlisted = pages.filter((f) => !listed.has(f))
  if (unlisted.length > 0) {
    problems.push(`root pages missing from .vitepress/data/root-urls.json:\n  ${unlisted.join('\n  ')}`)
  }
  return urls.length
}

// ---------- repository links ----------
/** LICENSE as a page: its text, paragraph by paragraph. */
function licensePage(): string {
  const text = readFileSync(join(REPO, 'LICENSE'), 'utf8').trim()
  const [heading = 'License', ...rest] = text.split(/\n\s*\n/u)
  const paras = rest.map((p) => sanitize(p.replaceAll(/\s*\n\s*/gu, ' ').trim(), 'LICENSE', false))
  return `---\ntitle: License\ndescription: ${yamlStr(`ClawBio is released under the ${heading.trim()}.`)}\n---\n\n# License\n\nClawBio is released under the **${heading.trim()}**.\n\n${paras.join('\n\n')}\n`
}

/**
 * Repository path -> its page on this site (under /docs/), for every file and folder the site
 * renders: config.ts sends a link to github.com/ClawBio/ClawBio/(blob|tree)/... to that page, on
 * every page, hand-written or generated, and checks/repo-links.mts fails the build on one that
 * still leaves the site.
 */
function repoLinks(): Record<string, string> {
  const map: Record<string, string> = { LICENSE: '/docs/community/license', skills: '/docs/skills/' }
  for (const [src, route] of ROUTES) {
    map[src] = `/docs/${route}`
    if (src.endsWith('/README.md')) {
      map[src.slice(0, -'/README.md'.length)] = `/docs/${route}`
    }
  }
  for (const name of skillNames) {
    map[`skills/${name}`] = `/docs/skills/${name}`
  }
  // A folder with no README of its own: its section's first page.
  for (const src of ROUTES.keys()) {
    const dir = posix.dirname(src)
    if (dir !== '.' && map[dir] === undefined) {
      const [first] = [...ROUTES.keys()].filter((p) => posix.dirname(p) === dir).toSorted()
      if (first !== undefined) {
        map[dir] = map[first] ?? ''
      }
    }
  }
  return Object.fromEntries(Object.entries(map).toSorted(([a], [b]) => a.localeCompare(b)))
}

/** The generated sidebar groups (sidebar.json): every repository page with no hand-picked route. */
function sidebarJson(): Record<string, SidebarGroup[]> {
  return Object.fromEntries(
    [...groups].map(([k, g]) => [
      k,
      [...g].map(([text, items]) => ({
        text,
        collapsed: true,
        items: items.toSorted((a, b) => a.link.localeCompare(b.link)),
      })),
    ]),
  )
}

// ---------- decks from slides/ ----------
/** Icons and the logo that the docs already serve; a deck's other pictures go in its media/ folder. */
const DECK_ASSETS = new Set(['favicon.ico', 'favicon-32.png', 'favicon-96.png', 'clawbio-logo.jpeg'])
/** Links that work in the repository's folder but not at the published address. */
const DECK_LINKS: [string, string][] = [
  ['../docs/tutorial-roboterri-install.md', '../../tutorials/telegram-bot'],
  [
    '"https://github.com/ClawBio/ClawBio/tree/main/GENOMEBOOK" target="_blank">github.com/ClawBio/ClawBio/GENOMEBOOK<',
    '"../../guide/genomebook/readme">Genomebook docs<',
  ],
  ['"https://github.com/ClawBio/ClawBio/tree/main/GENOMEBOOK">Code<', '"../../guide/genomebook/readme">Docs<'],
  // 13-phylogeny.py writes these handlers with their quotes unescaped, which stops the page's script.
  ["showTip(event,'' + n.id + '')", String.raw`showTip(event,\'' + n.id + '\')`],
  ["focusLineage('' + n.id + '')", String.raw`focusLineage(\'' + n.id + '\')`],
]

/** Writes the decks of the repository's slides/ folder to public/presentations/ (gitignored). */
function publishDecks(): void {
  for (const [, to] of SLIDES) {
    rmSync(join(SITE, 'public', to), { recursive: true, force: true })
  }
  const files = readdirSync(join(REPO, 'slides'), { recursive: true, encoding: 'utf8' })
    .map((f) => `slides/${f.split('\\').join('/')}`)
    .filter((f) => /\.(?:html|jpg|pptx)$/u.test(f))
  for (const file of files) {
    const [from, to] = SLIDES.find(([f]) => file.startsWith(f)) as [string, string]
    const target = join(SITE, 'public', to, file.slice(from.length))
    mkdirSync(dirname(target), { recursive: true })
    if (!file.endsWith('.html')) {
      copyFileSync(join(REPO, file), target)
      continue
    }
    let deck = readFileSync(join(REPO, file), 'utf8')
    for (const [link, published] of DECK_LINKS) {
      deck = deck.replaceAll(link, published)
    }
    const html = deck.replaceAll(/(?<=src="|href=")(?:\.\.\/)+((?:img|skills)\/[^"]+)/gu, (_, picture: string) => {
      const name = posix.basename(picture)
      if (DECK_ASSETS.has(name)) {
        return `../../assets/${name}`
      }
      mkdirSync(join(dirname(target), 'media'), { recursive: true })
      copyFileSync(join(REPO, picture), join(dirname(target), 'media', name))
      return `media/${name}`
    })
    writeFileSync(target, html)
  }
}

// ---------- main ----------
function main(): void {
  for (const rel of previous) {
    rmSync(join(SITE, rel), { force: true })
  }
  const rendered = new Set<string>()
  // skill sub-pages first, so each skill page can list them
  const extrasBySkill = new Map<string, [string, string, string][]>()
  for (const [src, route] of ROUTES) {
    if (unpublished(src) !== undefined) {
      rendered.add(src)
      continue
    }
    const skillRoute = /^skills\/([^/]+)\/./u.exec(route)
    if (!(src.startsWith('skills/') || skillRoute) || /^skills\/[^/]+\/SKILL\.md$/u.test(src)) {
      continue
    }
    const title = genericPage(src, route)
    rendered.add(src)
    const skill = skillRoute?.[1] ?? ''
    if (skillNames.includes(skill)) {
      extrasBySkill.set(skill, [...(extrasBySkill.get(skill) ?? []), [title, route, src]])
    }
  }
  const skills = skillNames.map((n) => skillRecord(n))
  for (const s of skills) {
    skillTitles.set(s.name, s.title)
  }
  for (const s of skills) {
    out(`skills/${s.name}`, skillPage(s, extrasBySkill.get(s.name) ?? []))
    rendered.add(s.src)
  }
  for (const [src, route] of ROUTES) {
    if (src.startsWith('skills/') || rendered.has(src)) {
      continue
    }
    const merged = MERGED[src]
    if (merged) {
      if (merged.fragment !== undefined) {
        fragment(src, merged.fragment, merged.demote === true)
      }
      rendered.add(src)
      continue
    }
    const title = genericPage(src, route)
    addSidebar(src, route, title)
    rendered.add(src)
  }

  for (const [rel, name] of Object.entries(PARTS)) {
    partFragment(rel, name)
  }
  publishDecks()

  // The licence, as a page of its own, so no link leaves the site to read it.
  out('community/license', licensePage())
  writeFileSync(join(GEN, 'repo-links.json'), JSON.stringify(repoLinks(), null, 1))

  const index: SkillIndexEntry[] = skills.map(({ body: _b, evidence: _e, ...rest }) => rest)
  const py = pyproject()
  const facts: Facts = {
    skillCount: skills.length,
    catalogSkillCount: catalog.skill_count,
    mvpCount: skills.filter((s) => s.status === 'mvp').length,
    plannedCount: skills.filter((s) => s.status !== 'mvp').length,
    galaxyToolCount: catalog.galaxy_tool_count,
    pythonVersion: py.pythonVersion,
    pythonMin: py.pythonVersion.replace(/^[^\d]*/u, ''),
    version: py.version,
    installCommand: 'pip install clawbio',
    demoCommand: `clawbio run ${catalogByName.get('pharmgx-reporter')?.cli_alias ?? 'pharmgx'} --demo`,
    repo: GH,
  }
  const sidebar = sidebarJson()
  mkdirSync(GEN, { recursive: true })
  writeFileSync(join(GEN, 'skills.json'), JSON.stringify(index, null, 2))
  writeFileSync(join(GEN, 'facts.json'), JSON.stringify(facts, null, 2))
  writeFileSync(join(GEN, 'sidebar.json'), JSON.stringify(sidebar, null, 2))
  writeFileSync(join(GEN, 'leaderboard.json'), JSON.stringify(leaderboard(facts.skillCount), null, 2))
  writeFileSync(manifestFile, JSON.stringify(written.toSorted(), null, 1))
  // Repository files the deploy must not copy to the site root (scripts/build.mts, stage): each
  // Markdown file with a page (or merged into one), and the slides/ decks the docs serve.
  writeFileSync(join(GEN, 'unstaged.json'), JSON.stringify([...[...rendered].toSorted(), 'slides/'], null, 1))

  checkCatalog()
  const cov = checkCoverage(rendered)
  const legacy = checkLegacyUrls() + checkRootUrls()
  writeFileSync(
    join(GEN, 'coverage.json'),
    JSON.stringify({ total: cov.total, rendered: rendered.size, excluded: cov.excluded }, null, 2),
  )
  console.log(
    `[generate] ${written.length} pages from ${cov.total} Markdown files (${rendered.size} rendered, ${cov.excluded} excluded), ` +
      `${skills.length} skills, ${legacy} legacy URLs checked`,
  )
  if (problems.length > 0) {
    console.error(`\n[generate] ${problems.join('\n\n')}`)
    process.exit(1)
  }
}

export {
  EXCLUDED,
  ROUTES,
  checkCoverage,
  checkLegacyUrls,
  addSidebar,
  checkRootUrls,
  checkTitle,
  escapeTags,
  hatchVersion,
  liveFacts,
  main,
  mapLink,
  pageExists,
  parseText,
  problems,
  readableName,
  routeFor,
  sanitize,
  sidebarJson,
  skillTitle,
  slug,
  sources,
  unpublished,
}

// Run when executed (`node generate.mts`), not when imported by the unit tests.
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main()
}
