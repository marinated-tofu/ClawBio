// Post-build: writes the crawler and agent discovery files into .vitepress/dist.
//   robots.txt                                   allow all, point at the sitemap (scripts/site/finish.ts)
//   docs/.well-known/agent-skills/index.json     Agent Skills discovery index built from skills/catalog.json
//   docs/.well-known/agent-skills/<name>/SKILL.md each skill's SKILL.md, with its sha256 digest in the index
// The agent-files step of the one build (scripts/build.mts), separate from generate.mts, so it only touches dist.
import { createHash } from 'node:crypto'
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = fileURLToPath(new URL('../../../', import.meta.url))
const DIST = fileURLToPath(new URL('../dist/', import.meta.url))
const base = (process.env['DOCS_BASE'] ?? '/docs/').replace(/\/?$/u, '/')
/** The site's base: the docs' without docs/ (the one site serves both). */
const siteBase = base.replace(/docs\/$/u, '')
const origin = 'https://clawbio.ai'

interface Skill {
  name: string
  description?: string
}

/** Copies each catalogued skill's SKILL.md into the build and writes their index; how many there are. */
function writeSkills(): number {
  const catalog = JSON.parse(readFileSync(join(ROOT, 'skills/catalog.json'), 'utf8')) as { skills: Skill[] }
  const out = join(DIST, 'docs/.well-known/agent-skills')
  const source = (name: string): string => join(ROOT, 'skills', name, 'SKILL.md')
  const listed = catalog.skills.filter((s) => /^[a-z0-9][a-z0-9-]*$/u.test(s.name) && existsSync(source(s.name)))
  const skills = listed.map((s) => {
    mkdirSync(join(out, s.name), { recursive: true })
    copyFileSync(source(s.name), join(out, s.name, 'SKILL.md'))
    return {
      name: s.name,
      type: 'skill-md',
      description: (s.description ?? '').trim(),
      url: `${base}.well-known/agent-skills/${s.name}/SKILL.md`,
      digest: `sha256:${createHash('sha256')
        .update(readFileSync(source(s.name)))
        .digest('hex')}`,
    }
  })
  writeFileSync(
    join(out, 'index.json'),
    `${JSON.stringify({ $schema: 'https://schemas.agentskills.io/discovery/0.2.0/schema.json', skills }, null, 2)}\n`,
  )
  return skills.length
}

if (import.meta.main) {
  writeFileSync(
    join(DIST, 'robots.txt'),
    `User-agent: *\nAllow: ${siteBase}\n\nSitemap: ${origin}${siteBase}sitemap.xml\n`,
  )
  console.log(`agent-files: robots.txt, agent-skills index with ${String(writeSkills())} skills`)
}
