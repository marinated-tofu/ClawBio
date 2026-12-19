// Generates every repository-sourced page of the docs site. Nothing here is hand-copied:
//
//  - every tracked *.md outside site/ (git ls-files)   -> one page each (routes below)
//  - skills/<name>/SKILL.md + skills/catalog.json      -> skills/<name>.md (+ docs.md merged in)
//  - skills/<name>/**/*.md (references, demos, evals)  -> skills/<name>/<path>.md sub-pages
//  - pyproject.toml, catalog.json, clawbio/cli.py       -> .vitepress/generated/facts.json
//  - benchmarks.html leaderboard table                  -> .vitepress/generated/leaderboard.json
//
// It then fails the build when:
//  - a tracked Markdown file has no page and is not listed in md-coverage-exclude.jsonc
//  - skills/catalog.json is missing a skill folder or lists a removed one (stale catalog)
//  - a docs.clawbio.ai (MkDocs) URL in data/legacy-urls.json has no page to land on
//
// Generated files are gitignored (see site/.gitignore) and listed in
// .vitepress/generated/manifest.json so the next run removes exactly them.
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, posix, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import matter from 'gray-matter'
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

const here = dirname(fileURLToPath(import.meta.url))
const SITE = resolve(here, '../..')
const REPO = resolve(SITE, '..')
const GEN = join(SITE, '.vitepress/generated')
const GH = 'https://github.com/ClawBio/ClawBio'
const GH_BLOB = `${GH}/blob/main/`
const GH_TREE = `${GH}/tree/main/`
const RAW = 'https://raw.githubusercontent.com/ClawBio/ClawBio/main/'

/** Hand-picked routes for the repo's narrative docs; everything else is routed by folder. */
const SYNCED: Record<string, string> = {
  'docs/usage.md': 'guide/usage',
  'docs/demo-genome.md': 'guide/demo-genome',
  'docs/architecture.md': 'guide/concepts/architecture',
  'docs/skill-lifecycle.md': 'guide/concepts/skill-lifecycle',
  'docs/skill-action-contract.md': 'guide/concepts/skill-action-contract',
  'docs/skill-intents.md': 'guide/concepts/skill-intents',
  'docs/data-handling.md': 'guide/concepts/data-handling',
  'docs/reproducibility.md': 'guide/concepts/reproducibility',
  'docs/reference-genome.md': 'guide/concepts/reference-genome',
  'docs/genomebook.md': 'guide/concepts/genomebook',
  'docs/tutorial-roboterri-install.md': 'guide/tutorials/telegram-adapter',
  'docs/conversational-interfaces.md': 'guide/how-to/conversational-interfaces',
  'docs/custom-domain-webchat.md': 'guide/how-to/custom-domain-webchat',
  'docs/benchmarking.md': 'guide/how-to/benchmarking',
  'docs/releasing.md': 'guide/how-to/releasing',
  'docs/skill-highlights.md': 'skills/highlights',
  'docs/atlas-benchmark-preflight.md': 'benchmarks/atlas-preflight',
  'docs/CLAWBIO-BRIEF.md': 'community/brief',
  'docs/talks/london-bioinformatics-meetup-2026.md': 'presentations/london-bioinformatics-meetup-2026',
  'README.md': 'guide/readme',
  'AGENTS.md': 'community/agents',
  'CONTRIBUTING.md': 'community/contributing',
  'GOVERNANCE.md': 'community/governance',
  'MAINTAINERS.md': 'community/maintainers',
  'SECURITY.md': 'community/security',
  'SECURITY-AUDIT.md': 'community/security-audit',
  'REMEDIATION-PLAN.md': 'community/remediation-plan',
  'CHANGELOG.md': 'community/changelog',
  'RETIRED.md': 'community/retired',
  'site/README.md': 'community/docs-site',
}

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
      .filter((f) => f.endsWith('.md') && !/(^|\/)(node_modules|\.git)\//.test(f))
  }
})()
const sources = tracked.filter((f) => !f.startsWith('site/') || f === 'site/README.md')

const skillsDir = join(REPO, 'skills')
const catalog = JSON.parse(readFileSync(join(skillsDir, 'catalog.json'), 'utf8')) as Catalog
const catalogByName = new Map<string, CatalogSkill>(catalog.skills.map((s) => [s.name, s]))
const skillNames = readdirSync(skillsDir)
  .filter((d) => existsSync(join(skillsDir, d, 'SKILL.md')))
  .toSorted()

const slug = (p: string): string =>
  p
    .split('/')
    .map((s) => s.toLowerCase().replace(/[^a-z0-9._-]+/g, '-'))
    .join('/')

/** The SECTIONS entry for a repo path (the last entry matches everything). */
const sectionOf = (path: string): (typeof SECTIONS)[number] =>
  SECTIONS.find((x) => path.startsWith(x.from)) ?? (SECTIONS.at(-1) as (typeof SECTIONS)[number])

/** repo path -> site route (no extension, no leading slash), or null for merged files */
function routeFor(path: string): string {
  if (SYNCED[path]) return SYNCED[path]
  let m = /^skills\/([^/]+)\/SKILL\.md$/.exec(path)
  if (m?.[1]) return `skills/${m[1]}`
  m = /^skills\/([^/]+)\/docs\.md$/.exec(path)
  if (m?.[1] && skillNames.includes(m[1])) return `skills/${m[1]}` // merged into the skill page
  m = /^skills\/([^/]+)\/(.+)\.md$/.exec(path)
  if (m?.[1] && m[2]) return `skills/${m[1]}/${slug(m[2])}`
  m = /^skills\/([^/]+)\.md$/.exec(path)
  if (m?.[1]) return `skills/repo-${slug(m[1])}`
  const s = sectionOf(path)
  return s.to + slug(path.slice(s.from.length).replace(/\.md$/, ''))
}
const ROUTES = new Map(sources.map((p) => [p, routeFor(p)]))

// ---------- output bookkeeping ----------
const written: string[] = []
function out(route: string, content: string): void {
  const rel = `${route}.md`
  const file = join(SITE, rel)
  if (existsSync(file) && !previous.has(rel)) throw new Error(`[generate] refusing to overwrite hand-written ${rel}`)
  mkdirSync(dirname(file), { recursive: true })
  writeFileSync(file, content)
  written.push(rel)
}
const manifestFile = join(GEN, 'manifest.json')
const previous = new Set<string>(
  existsSync(manifestFile) ? (JSON.parse(readFileSync(manifestFile, 'utf8')) as string[]) : [],
)

// ---------- markdown sanitising ----------
/** Map a repo-relative path (+ optional #hash) to a site link or a GitHub URL. */
function mapLink(repoPath: string, hash: string): string {
  const norm = posix.normalize(repoPath).replace(/\/$/, '')
  let target
  const md = ROUTES.get(norm) ?? ROUTES.get(`${norm}/README.md`)
  const skill = norm.match(/^skills\/([^/]+)$/)
  if (md) target = `/${md}`
  else if (skill?.[1] && skillNames.includes(skill[1])) target = `/skills/${skill[1]}`
  else if (norm === 'skills') target = '/skills/'
  else if (norm === '.' || norm === '') target = GH
  else {
    const abs = join(REPO, norm)
    const isDir = existsSync(abs) && statSync(abs).isDirectory()
    target = `${isDir ? GH_TREE : GH_BLOB}${norm}`
  }
  return target + (hash || '')
}

const LINK_RE = /(!?\[[^\]]*\]\()([^)\s]+)((?:\s+"[^"]*")?\))/g
const ATTR_RE = /\b(href|src)="([^"]+)"/g

function rewriteUrl(url: string, srcFile: string, isImage: boolean): string {
  if (/^(?:[a-z][a-z0-9+.-]*:|#|\/\/)/i.test(url)) return url
  const [pathPart, hash = ''] = url.split(/(?=#)/)
  const path = pathPart ?? ''
  const repoPath = url.startsWith('/') ? path.slice(1) : posix.join(posix.dirname(srcFile), path)
  if (isImage) return `${RAW}${posix.normalize(repoPath)}`
  return mapLink(decodeURI(repoPath), hash)
}

function escapeTags(line: string): string {
  // Leave autolinks (<https://...>) alone; escape unknown/placeholder tags.
  return line.replace(
    /<(\/?)([A-Za-z][\w:-]*)([^<>]*)(>?)/g,
    (all, slash: string, name: string, rest: string, close: string) => {
      if (/^(https?|mailto):?/i.test(name) && !slash) return all
      if (ALLOWED_TAGS.has(name.toLowerCase()) && close) return all
      return `&lt;${slash}${name}${rest}${close ? '&gt;' : ''}`
    },
  )
}

/** Rewrite links (unless rewrite=false) and make arbitrary GitHub markdown safe for VitePress/Vue. */
function sanitize(md: string, srcFile: string, rewrite = true): string {
  let fence: string | null = null
  const res: string[] = []
  for (let line of md.split('\n')) {
    const f = line.match(/^\s*(`{3,}|~{3,})/)
    if (f) {
      if (!fence) fence = f[1] ?? null
      else if (line.trim().startsWith(fence)) fence = null
      res.push(line)
      continue
    }
    if (fence) {
      res.push(line)
      continue
    }
    if (rewrite)
      line = line
        .replace(LINK_RE, (_, a: string, url: string, b: string) => a + rewriteUrl(url, srcFile, a.startsWith('!')) + b)
        .replace(ATTR_RE, (_, attr: string, url: string) => `${attr}="${rewriteUrl(url, srcFile, attr === 'src')}"`)
    // Escape prose outside inline code spans; mustaches would be evaluated by Vue.
    line = line
      .split(/(`+[^`]*`+)/)
      .map((part, i) =>
        i % 2 ? part : escapeTags(part).replace(/\{\{/g, '&#123;&#123;').replace(/\}\}/g, '&#125;&#125;'),
      )
      .join('')
    res.push(line)
  }
  // An unclosed fence would swallow the rest of the page; close it.
  if (fence) res.push(fence)
  return res.join('\n')
}

const stripFirstH1 = (md: string): string => md.replace(/^\s*#\s+(.+)\n/, '')
const firstH1 = (md: string): string | undefined => md.match(/^#\s+(.+)$/m)?.[1]?.trim()
const yamlStr = (s: string): string => JSON.stringify(s)
const editLink = (p: string): string => `${GH}/edit/main/${p}`
const cleanTitle = (t: unknown): string =>
  String(t)
    .replace(/^[^\p{L}\p{N}]+\s*/u, '')
    .replace(/[`*_]/g, '')
    .trim()

function parse(src: string): { content: string; data: Record<string, unknown> } {
  return parseText(readFileSync(join(REPO, src), 'utf8'), src)
}

/** Split frontmatter from the body; a file whose frontmatter won't parse keeps its body only. */
function parseText(raw: string, src: string): { content: string; data: Record<string, unknown> } {
  try {
    const { content, data } = matter(raw)
    return { content, data }
  } catch (err) {
    const e = err as { reason?: string; message?: string }
    console.warn(`[generate] ${src}: frontmatter not parseable (${e.reason ?? e.message}); body only`)
    return { content: raw.replace(/^---[\s\S]*?\n---\n/, ''), data: {} }
  }
}

// ---------- generic pages ----------
const groups = new Map<string, Map<string, SidebarLink[]>>() // sidebar key -> group -> items
function addSidebar(path: string, route: string, title: string): void {
  if (SYNCED[path]) return
  const s = sectionOf(path)
  const bySidebar = groups.get(s.sidebar) ?? new Map<string, SidebarLink[]>()
  const items = bySidebar.get(s.group) ?? []
  items.push({ text: title, link: `/${route}` })
  bySidebar.set(s.group, items)
  groups.set(s.sidebar, bySidebar)
}

function genericPage(src: string, route: string): string {
  const { content, data } = parse(src)
  const fallback = posix.basename(src, '.md').replace(/[-_]+/g, ' ')
  const title = cleanTitle(data.title || firstH1(content) || fallback) || fallback
  const body = sanitize(stripFirstH1(content), src).replace(/^# /gm, '## ')
  out(
    route,
    `---\ntitle: ${yamlStr(title)}\nsource: ${yamlStr(src)}\neditLink: ${yamlStr(editLink(src))}\n---\n\n# ${title}\n\n` +
      `<p class="source-note">Source: <a href="${GH_BLOB}${src}"><code>${src}</code></a></p>\n\n${body.trim() || '_This file is empty._'}\n`,
  )
  return title
}

// ---------- skills ----------
type SkillRecord = SkillIndexEntry & { evidence: NonNullable<CatalogSkill['maturity_evidence']>; body: string }

function skillRecord(name: string): SkillRecord {
  const src = `skills/${name}/SKILL.md`
  const { content, data } = parse(src)
  const fm = data as SkillFrontmatter
  const c: CatalogSkill = catalogByName.get(name) ?? { name }
  const meta = fm.metadata || {}
  const tags = c.tags?.length ? c.tags : meta.tags || []
  return {
    name,
    title: cleanTitle(firstH1(content) || name) || name,
    description: (c.description || fm.description || '').trim(),
    status: c.status || 'planned',
    tier: c.maturity_tier || 'spec-only',
    version: c.version || meta.version || '',
    alias: c.cli_alias || meta.runtime?.alias || '',
    demo: c.demo_command || '',
    license: c.license || fm.license || '',
    author: meta.author || '',
    tags,
    category: tags[0] || 'other',
    inCatalog: catalogByName.has(name),
    evidence: c.maturity_evidence || {},
    chaining: c.chaining_partners || [],
    src,
    body: content,
  }
}

const yesNo = (v: unknown): string => (v ? 'yes' : 'no')
const htmlText = (h: string): string =>
  h
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()

function skillPage(s: SkillRecord, extras: [string, string, string][]): string {
  const rows = [
    ['Status', s.status],
    ['Maturity tier', s.tier],
    ['Version', s.version && `\`${s.version}\``],
    ['CLI alias', s.alias && `\`${s.alias}\``],
    ['Demo', s.demo && `\`${s.demo}\``],
    ['License', s.license],
    ['Author', s.author],
    ['Tags', s.tags.map((t) => `\`${t}\``).join(' ')],
    ['Has tests / demo', s.inCatalog ? `${yesNo(s.evidence.has_tests)} / ${yesNo(s.evidence.has_demo)}` : ''],
    ['Chains with', s.chaining.map((n) => (skillNames.includes(n) ? `[${n}](/skills/${n})` : n)).join(', ')],
    ['Source', `[${s.src}](${GH_BLOB}${s.src})`],
  ].filter(([, v]) => v)
  const table = [
    '| Field | Value |',
    '| --- | --- |',
    ...rows.map(([k, v]) => `| ${k} | ${String(v).replace(/\|/g, '\\|')} |`),
  ].join('\n')
  const body = sanitize(stripFirstH1(s.body), s.src).replace(/^# /gm, '## ')
  // Prose ported from docs.clawbio.ai lives next to the skill as docs.md; its links are site routes already.
  const docsSrc = `skills/${s.name}/docs.md`
  const guide = existsSync(join(REPO, docsSrc))
    ? `## Guide\n\n<p class="source-note">Source: <a href="${GH_BLOB}${docsSrc}"><code>${docsSrc}</code></a></p>\n\n` +
      sanitize(stripFirstH1(matter(readFileSync(join(REPO, docsSrc), 'utf8')).content), docsSrc, false)
        .replace(/^(#{1,5}) /gm, '#$1 ')
        .trim() +
      '\n\n'
    : ''
  const more = extras.length
    ? `## More files\n\n${extras.map(([t, r, p]) => `- [${t}](/${r}) <code>${p.slice(s.src.length - 8)}</code>`).join('\n')}\n`
    : ''
  return `---
title: ${yamlStr(s.title)}
description: ${yamlStr(s.description)}
editLink: ${yamlStr(editLink(s.src))}
outline: [2, 3]
---

# ${s.title} <SkillStatus status="${s.status}" />

${s.description ? `> ${sanitize(s.description, s.src)}\n` : ''}
${table}

${s.inCatalog ? '' : '::: warning Not in catalog.json\nThis skill has a SKILL.md but is not listed in `skills/catalog.json` yet.\n:::\n'}
${guide}## Skill specification

${body.trim()}

${more}`
}

// ---------- facts ----------
function pyproject(): { pythonVersion: string; version: string } {
  const py = readFileSync(join(REPO, 'pyproject.toml'), 'utf8')
  return {
    pythonVersion: py.match(/requires-python\s*=\s*"([^"]+)"/)?.[1] ?? '',
    version: py.match(/^version\s*=\s*"([^"]+)"/m)?.[1] ?? '',
  }
}

/** Leaderboard from benchmarks.html, which scripts/generate_leaderboard.py writes between BENCH_* markers. */
function leaderboard(): Leaderboard {
  const html = readFileSync(join(REPO, 'benchmarks.html'), 'utf8')
  const between = (name: string): string =>
    html.match(new RegExp(`<!-- ${name}_START -->([\\s\\S]*?)<!-- ${name}_END -->`))?.[1] ?? ''
  const meta = [
    ...between('BENCH_META').matchAll(/meta-label">([\s\S]*?)<\/div>\s*<div class="meta-value">([\s\S]*?)<\/div>/g),
  ].map(([, label = '', value = '']) => ({
    label: htmlText(label),
    value: htmlText(value),
    href: /href="([^"]+)"/.exec(value)?.[1] ?? '',
  }))
  const summary = between('BENCH_SUMMARY')
  const tbody = html.match(/<table class="leaderboard">[\s\S]*?<tbody>([\s\S]*?)<\/tbody>/)?.[1] ?? ''
  const rows = [...tbody.matchAll(/<tr[^>]*>([\s\S]*?)<\/tr>/g)].map((r) =>
    [...(r[1] ?? '').matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)].map((c) => c[1] ?? ''),
  )
  return {
    meta,
    headline: htmlText(summary.match(/summary-headline">([\s\S]*?)<\/div>/)?.[1] ?? ''),
    summary: htmlText(summary.match(/summary-rest">([\s\S]*?)<\/div>/)?.[1] ?? ''),
    rows: rows
      .filter((r) => r.length >= 5)
      .map(([skill = '', pass = '', rate = '', findings = '', status = '']) => ({
        skill: htmlText(skill),
        pass: htmlText(pass),
        rate: htmlText(rate),
        findings: [...findings.matchAll(/finding-tag[^>]*>([^<]*)</g)].map((m) => (m[1] ?? '').trim()).filter(Boolean),
        status: htmlText(status),
        tone: status.match(/status-(clear|watch|p1|p0)/)?.[1] ?? 'watch',
      })),
  }
}

// ---------- checks ----------
const problems: string[] = []
function checkCatalog(): void {
  const listed = new Set(catalog.skills.map((s) => s.name))
  // scripts/generate_catalog.py leaves some folders out on purpose; read its list, don't copy it.
  const py = readFileSync(join(REPO, 'scripts/generate_catalog.py'), 'utf8')
  const skip = new Set(
    [...(py.match(/EXCLUDED_FOLDERS\s*=\s*\{([^}]*)\}/)?.[1] ?? '').matchAll(/"([^"]+)"/g)].map((m) => m[1]),
  )
  const missing = skillNames.filter((n) => !listed.has(n) && !skip.has(n))
  const removed = [...listed].filter((n) => !skillNames.includes(n))
  if (missing.length || removed.length || catalog.skill_count !== catalog.skills.length)
    problems.push(
      `skills/catalog.json is stale (missing: ${missing.join(', ') || '-'}; removed: ${removed.join(', ') || '-'}). ` +
        'Run: python scripts/generate_catalog.py',
    )
}

function checkCoverage(rendered: Set<string>): { total: number; excluded: number } {
  const { exclude: ex } = JSON.parse(
    readFileSync(join(SITE, 'md-coverage-exclude.jsonc'), 'utf8')
      .replace(/^\s*\/\/.*$/gm, '')
      .replace(/,(\s*[}\]])/g, '$1'),
  ) as { exclude: { path: string; reason: string }[] }
  const excluded = new Set(ex.map((e) => e.path))
  const missing = tracked.filter(
    (f) => !rendered.has(f) && !excluded.has(f) && !(f.startsWith('site/') && f !== 'site/README.md'),
  )
  if (missing.length) problems.push(`Markdown files with no page:\n  ${missing.join('\n  ')}`)
  return { total: tracked.filter((f) => !f.startsWith('site/') || f === 'site/README.md').length, excluded: ex.length }
}

function pageExists(route: string): boolean {
  const r = route.replace(/^\//, '').replace(/#.*$/, '')
  if (r === '' || r.endsWith('/')) return existsSync(join(SITE, r, 'index.md'))
  return (
    existsSync(join(SITE, `${r}.md`)) || existsSync(join(SITE, r, 'index.md')) || existsSync(join(SITE, 'public', r))
  )
}

function checkLegacyUrls(): number {
  const legacy = JSON.parse(readFileSync(join(SITE, '.vitepress/data/legacy-urls.json'), 'utf8')) as LegacyUrl[]
  const bad = legacy.filter(([, to]) => !pageExists(to))
  if (bad.length) problems.push(`docs.clawbio.ai URLs with no page:\n  ${bad.map((b) => b.join(' -> ')).join('\n  ')}`)
  return legacy.length
}

// ---------- main ----------
function main(): void {
  for (const rel of previous) rmSync(join(SITE, rel), { force: true })
  const rendered = new Set<string>()
  // skill sub-pages first, so each skill page can list them
  const extrasBySkill = new Map<string, [string, string, string][]>()
  for (const [src, route] of ROUTES) {
    if (!src.startsWith('skills/') || /^skills\/[^/]+\/SKILL\.md$/.test(src) || /^skills\/[^/]+\/docs\.md$/.test(src))
      continue
    const title = genericPage(src, route)
    rendered.add(src)
    const skill = src.split('/')[1] ?? ''
    if (skillNames.includes(skill)) extrasBySkill.set(skill, [...(extrasBySkill.get(skill) ?? []), [title, route, src]])
  }
  const skills = skillNames.map(skillRecord)
  for (const s of skills) {
    out(`skills/${s.name}`, skillPage(s, extrasBySkill.get(s.name) ?? []))
    rendered.add(s.src)
    if (existsSync(join(REPO, 'skills', s.name, 'docs.md'))) rendered.add(`skills/${s.name}/docs.md`)
  }
  for (const [src, route] of ROUTES) {
    if (src.startsWith('skills/')) continue
    const title = genericPage(src, route)
    addSidebar(src, route, title)
    rendered.add(src)
  }

  const index: SkillIndexEntry[] = skills.map(({ body: _b, evidence: _e, ...rest }) => rest)
  const py = pyproject()
  const facts: Facts = {
    skillCount: skills.length,
    catalogSkillCount: catalog.skill_count,
    mvpCount: skills.filter((s) => s.status === 'mvp').length,
    plannedCount: skills.filter((s) => s.status !== 'mvp').length,
    galaxyToolCount: catalog.galaxy_tool_count,
    pythonVersion: py.pythonVersion,
    pythonMin: py.pythonVersion.replace(/^[^\d]*/, ''),
    version: py.version,
    installCommand: 'pip install clawbio',
    demoCommand: `clawbio run ${catalogByName.get('pharmgx-reporter')?.cli_alias ?? 'pharmgx'} --demo`,
    repo: GH,
  }
  const sidebar: Record<string, SidebarGroup[]> = Object.fromEntries(
    [...groups].map(([k, g]) => [
      k,
      [...g].map(([text, items]) => ({
        text,
        collapsed: true,
        items: items.toSorted((a, b) => a.link.localeCompare(b.link)),
      })),
    ]),
  )
  mkdirSync(GEN, { recursive: true })
  writeFileSync(join(GEN, 'skills.json'), JSON.stringify(index, null, 2))
  writeFileSync(join(GEN, 'facts.json'), JSON.stringify(facts, null, 2))
  writeFileSync(join(GEN, 'sidebar.json'), JSON.stringify(sidebar, null, 2))
  writeFileSync(join(GEN, 'leaderboard.json'), JSON.stringify(leaderboard(), null, 2))
  writeFileSync(manifestFile, JSON.stringify(written.toSorted(), null, 1))

  checkCatalog()
  const cov = checkCoverage(rendered)
  const legacy = checkLegacyUrls()
  writeFileSync(
    join(GEN, 'coverage.json'),
    JSON.stringify({ total: cov.total, rendered: rendered.size, excluded: cov.excluded }, null, 2),
  )
  console.log(
    `[generate] ${written.length} pages from ${cov.total} Markdown files (${rendered.size} rendered, ${cov.excluded} excluded), ` +
      `${skills.length} skills, ${legacy} legacy URLs checked`,
  )
  if (problems.length) {
    console.error(`\n[generate] ${problems.join('\n\n')}`)
    process.exit(1)
  }
}

export {
  checkCoverage,
  checkLegacyUrls,
  escapeTags,
  mapLink,
  pageExists,
  parseText,
  problems,
  routeFor,
  sanitize,
  slug,
  sources,
}

// Run when executed (`node generate.mts`), not when imported by the unit tests.
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main()
