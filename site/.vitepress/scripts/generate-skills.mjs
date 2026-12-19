// Generates the reference + synced pages of the docs site from the repository sources.
// Pattern follows Vitest/Rolldown: generated content is derived from source, never hand-copied.
//
//  - skills/catalog.json + skills/*/SKILL.md  -> skills/<name>.md, generated/skills.json
//  - docs/*.md and root community files       -> guide/**, community/**, benchmarks/**
//  - pyproject.toml / catalog                  -> generated/facts.json (single source of truth)
//
// Everything written here is gitignored (see site/.gitignore) and rebuilt on every
// `npm run dev|build|lint`.
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, posix, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import matter from 'gray-matter'

const here = dirname(fileURLToPath(import.meta.url))
const SITE = resolve(here, '../..')
const REPO = resolve(SITE, '..')
const GH = 'https://github.com/ClawBio/ClawBio'
const GH_BLOB = `${GH}/blob/main/`
const GH_TREE = `${GH}/tree/main/`

/** Repo-relative source -> site route (no extension) for synced markdown. */
const SYNCED = {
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
  'CONTRIBUTING.md': 'community/contributing',
  'GOVERNANCE.md': 'community/governance',
  'MAINTAINERS.md': 'community/maintainers',
  'SECURITY.md': 'community/security',
  'CHANGELOG.md': 'community/changelog',
  'RETIRED.md': 'community/retired',
}

const GENERATED_DIRS = [
  'guide/concepts',
  'guide/usage.md',
  'guide/demo-genome.md',
  'guide/tutorials/telegram-adapter.md',
  'guide/how-to',
  'community',
  'benchmarks/atlas-preflight.md',
  'skills',
  '.vitepress/generated',
]
const KEEP = new Set(['skills/index.md', 'community/index.md'])

// HTML tags we let through from source markdown. Anything else that looks like a tag
// (`<output_dir>`, `<sample>`, `<input file>`) is a placeholder and gets escaped so the
// Vue template compiler does not choke on it.
const ALLOWED_TAGS = new Set([
  'a',
  'img',
  'br',
  'p',
  'div',
  'span',
  'details',
  'summary',
  'sub',
  'sup',
  'kbd',
  'b',
  'i',
  'em',
  'strong',
  'code',
  'pre',
  'table',
  'thead',
  'tbody',
  'tr',
  'td',
  'th',
  'picture',
  'source',
  'hr',
  'ul',
  'ol',
  'li',
  'h1',
  'h2',
  'h3',
  'h4',
  'blockquote',
])

const skillsDir = join(REPO, 'skills')
const catalog = JSON.parse(readFileSync(join(skillsDir, 'catalog.json'), 'utf8'))
const catalogByName = new Map(catalog.skills.map((s) => [s.name, s]))
const skillNames = readdirSync(skillsDir)
  .filter((d) => existsSync(join(skillsDir, d, 'SKILL.md')))
  .toSorted()

function out(route, content) {
  const file = join(SITE, `${route}.md`)
  mkdirSync(dirname(file), { recursive: true })
  writeFileSync(file, content)
}

function clean() {
  for (const p of GENERATED_DIRS) {
    const abs = join(SITE, p)
    if (!existsSync(abs)) continue
    if (statSync(abs).isDirectory()) {
      for (const f of readdirSync(abs, { recursive: true })) {
        const rel = posix.join(p, String(f).split('\\').join('/'))
        if (KEEP.has(rel)) continue
        const full = join(SITE, rel)
        if (statSync(full).isFile()) rmSync(full)
      }
    } else rmSync(abs)
  }
}

/** Map a repo-relative path (+ optional #hash) to a site link or a GitHub URL. */
// Absolute site links (/guide/...) are resolved against `base` by VitePress.
function mapLink(repoPath, hash) {
  const norm = posix.normalize(repoPath).replace(/\/$/, '')
  let target
  if (SYNCED[norm]) target = `/${SYNCED[norm]}`
  else {
    const m = norm.match(/^skills\/([^/]+)(?:\/SKILL\.md)?$/)
    if (m && skillNames.includes(m[1])) target = `/skills/${m[1]}`
    else if (norm === 'skills' || norm === 'skills/catalog.json')
      target = norm === 'skills' ? '/skills/' : `${GH_BLOB}${norm}`
    else if (norm === 'README.md' || norm === '.' || norm === '') target = GH
    else {
      const abs = join(REPO, norm)
      const isDir = existsSync(abs) && statSync(abs).isDirectory()
      target = `${isDir ? GH_TREE : GH_BLOB}${norm}`
    }
  }
  return target + (hash || '')
}

const LINK_RE = /(!?\[[^\]]*\]\()([^)\s]+)((?:\s+"[^"]*")?\))/g
const ATTR_RE = /\b(href|src)="([^"]+)"/g

function rewriteUrl(url, srcFile, isImage) {
  if (/^(?:[a-z][a-z0-9+.-]*:|#|\/\/)/i.test(url)) return url
  const [pathPart, hash = ''] = url.split(/(?=#)/)
  const repoPath = url.startsWith('/') ? pathPart.slice(1) : posix.join(posix.dirname(srcFile), pathPart)
  if (isImage) return `https://raw.githubusercontent.com/ClawBio/ClawBio/main/${posix.normalize(repoPath)}`
  return mapLink(decodeURI(repoPath), hash)
}

function escapeTags(line) {
  // Leave autolinks (<https://...>) and comments alone; escape unknown/placeholder tags.
  return line.replace(/<(\/?)([A-Za-z][\w:-]*)([^<>]*)(>?)/g, (all, slash, name, rest, close) => {
    if (/^(https?|mailto):?/i.test(name) && !slash) return all
    if (ALLOWED_TAGS.has(name.toLowerCase()) && close) return all
    return `&lt;${slash}${name}${rest}${close ? '&gt;' : ''}`
  })
}

/** Rewrite links and make arbitrary GitHub markdown safe for VitePress/Vue. */
function sanitize(md, srcFile) {
  const lines = md.split('\n')
  let fence = null
  const res = []
  for (let line of lines) {
    const f = line.match(/^\s*(`{3,}|~{3,})/)
    if (f) {
      if (!fence) fence = f[1]
      else if (line.trim().startsWith(fence)) fence = null
      res.push(line)
      continue
    }
    if (fence) {
      res.push(line)
      continue
    }
    // split by inline code spans so we only touch prose
    // Links first (their text may itself contain `code`), then escape prose outside code spans.
    line = line
      .replace(LINK_RE, (_, a, url, b) => a + rewriteUrl(url, srcFile, a.startsWith('!')) + b)
      .replace(ATTR_RE, (_, attr, url) => `${attr}="${rewriteUrl(url, srcFile, attr === 'src')}"`)
      .split(/(`+[^`]*`+)/)
      .map((part, i) => {
        if (i % 2 === 1) return part
        const p = escapeTags(part)
        // mustache-like text would be evaluated by Vue outside v-pre blocks
        return p.replace(/\{\{/g, '&#123;&#123;').replace(/\}\}/g, '&#125;&#125;')
      })
      .join('')
    res.push(line)
  }
  return res.join('\n')
}

function stripFirstH1(md) {
  return md.replace(/^\s*#\s+(.+)\n/, '')
}

function firstH1(md) {
  return md.match(/^#\s+(.+)$/m)?.[1]?.trim()
}

function yamlStr(s) {
  return JSON.stringify(String(s ?? ''))
}

const editLink = (p) => `${GH}/edit/main/${p}`

// ---------- synced docs ----------
function syncDocs() {
  for (const [src, route] of Object.entries(SYNCED)) {
    const raw = readFileSync(join(REPO, src), 'utf8')
    const { content, data } = matter(raw)
    const title = (data.title || firstH1(content) || route).replace(/^[^\w]+\s*/u, '')
    const body = sanitize(stripFirstH1(content), src)
    out(
      route,
      `---\ntitle: ${yamlStr(title)}\nsource: ${yamlStr(src)}\neditLink: ${yamlStr(editLink(src))}\n---\n\n# ${title}\n\n${body.trim()}\n`,
    )
  }
}

// ---------- skills ----------
function skillRecord(name) {
  const src = `skills/${name}/SKILL.md`
  const raw = readFileSync(join(REPO, src), 'utf8')
  let fm = {}
  let content
  try {
    const parsed = matter(raw)
    fm = parsed.data
    content = parsed.content
  } catch (err) {
    console.warn(`[generate] ${src}: frontmatter not parseable (${err.reason || err.message}); rendering body only`)
    content = raw.replace(/^---[\s\S]*?\n---\n/, '')
  }
  const c = catalogByName.get(name) || {}
  const meta = fm.metadata || {}
  const status = c.status || 'planned'
  const tags = c.tags?.length ? c.tags : meta.tags || []
  return {
    name,
    title: firstH1(content)?.replace(/^[^\w]+\s*/u, '') || name,
    description: String(c.description || fm.description || '').trim(),
    status,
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

const check = (v) => (v ? 'yes' : 'no')
const htmlText = (h) =>
  h
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()

function skillPage(s) {
  const rows = [
    ['Status', s.status],
    ['Maturity tier', s.tier],
    ['Version', s.version && `\`${s.version}\``],
    ['CLI alias', s.alias && `\`${s.alias}\``],
    ['Demo', s.demo && `\`${s.demo}\``],
    ['License', s.license],
    ['Author', s.author],
    ['Tags', s.tags.map((t) => `\`${t}\``).join(' ')],
    ['Has tests / demo', s.inCatalog ? `${check(s.evidence.has_tests)} / ${check(s.evidence.has_demo)}` : ''],
    ['Chains with', s.chaining.map((n) => (skillNames.includes(n) ? `[${n}](/skills/${n})` : n)).join(', ')],
    ['Source', `[${s.src}](${GH_BLOB}${s.src})`],
  ].filter(([, v]) => v)
  const table = [
    '| Field | Value |',
    '| --- | --- |',
    ...rows.map(([k, v]) => `| ${k} | ${String(v).replace(/\|/g, '\\|')} |`),
  ].join('\n')
  const body = sanitize(stripFirstH1(s.body), s.src)
    // demote any further H1s so each page has exactly one
    .replace(/^# /gm, '## ')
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
## Skill specification

${body.trim()}
`
}

function pythonVersion() {
  const py = readFileSync(join(REPO, 'pyproject.toml'), 'utf8')
  return py.match(/requires-python\s*=\s*"([^"]+)"/)?.[1] ?? '>=3.12'
}

/** Port the leaderboard rows from the legacy benchmarks.html (still its source of truth). */
function leaderboard() {
  const html = readFileSync(join(REPO, 'benchmarks.html'), 'utf8')
  const tbody = html.match(/<table class="leaderboard">[\s\S]*?<tbody>([\s\S]*?)<\/tbody>/)?.[1] ?? ''
  const rows = [...tbody.matchAll(/<tr[^>]*>([\s\S]*?)<\/tr>/g)].map((r) =>
    [...r[1].matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)].map((c) => htmlText(c[1])),
  )
  return {
    rows: rows
      .filter((r) => r.length >= 5)
      .map(([skill, pass, rate, findings, status]) => ({ skill, pass, rate, findings, status })),
  }
}

function main() {
  clean()
  syncDocs()
  const skills = skillNames.map(skillRecord)
  for (const s of skills) out(`skills/${s.name}`, skillPage(s))
  const index = skills.map(({ body: _b, evidence: _e, ...rest }) => rest)
  const facts = {
    skillCount: skills.length,
    catalogSkillCount: catalog.skill_count,
    mvpCount: skills.filter((s) => s.status === 'mvp').length,
    plannedCount: skills.filter((s) => s.status !== 'mvp').length,
    galaxyToolCount: catalog.galaxy_tool_count,
    pythonVersion: pythonVersion(),
    pythonMin: pythonVersion().replace(/^[^\d]*/, ''),
    installCommand: 'pip install clawbio',
    demoCommand: 'clawbio run pharmgx --demo',
    repo: GH,
  }
  mkdirSync(join(SITE, '.vitepress/generated'), { recursive: true })
  writeFileSync(join(SITE, '.vitepress/generated/skills.json'), JSON.stringify(index, null, 2))
  writeFileSync(join(SITE, '.vitepress/generated/facts.json'), JSON.stringify(facts, null, 2))
  const lb = leaderboard()
  writeFileSync(join(SITE, '.vitepress/generated/leaderboard.json'), JSON.stringify(lb, null, 2))
  console.log(
    `[generate] ${skills.length} skill pages, ${Object.keys(SYNCED).length} synced docs (python ${facts.pythonVersion})`,
  )
}

main()
