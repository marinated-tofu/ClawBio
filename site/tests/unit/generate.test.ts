// Unit tests for the pure parts of .vitepress/scripts/generate.mts. Importing the module
// reads the repository (git ls-files, the catalog) but does not write anything: main()
// only runs when the file is executed directly.
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import {
  EXCLUDED,
  addSidebar,
  checkCoverage,
  checkLegacyUrls,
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
} from '../../.vitepress/scripts/generate.mts'
import type { LegacyUrl } from '../../.vitepress/types.ts'

const GH = 'https://github.com/ClawBio/ClawBio'
const RAW = 'https://raw.githubusercontent.com/ClawBio/ClawBio/main/'

describe('frontmatter parsing', () => {
  it('splits YAML frontmatter from the body', () => {
    const { data, content } = parseText('---\nname: demo\ntags: [a, b]\n---\n# Demo\n', 'x.md')

    expect(data).toStrictEqual({ name: 'demo', tags: ['a', 'b'] })
    expect(content.trim()).toBe('# Demo')
  })

  it('keeps the body when the frontmatter is not valid YAML', () => {
    const { data, content } = parseText('---\nname: [unclosed\n---\nBody text\n', 'broken.md')

    expect(data).toStrictEqual({})
    expect(content).toBe('Body text\n')
  })

  it('treats a file without frontmatter as all body', () => {
    expect(parseText('Just text', 'plain.md')).toStrictEqual({ data: {}, content: 'Just text' })
  })
})

describe('slug and routes', () => {
  it('lower-cases and hyphenates each path segment', () => {
    expect(slug('Docs/My File (v2)')).toBe('docs/my-file-v2-')
    expect(slug('CHANGELOG')).toBe('changelog')
  })

  it('routes hand-picked docs, skill pages and other folders', () => {
    expect(routeFor('docs/usage.md')).toBe('guide/usage')
    expect(routeFor('README.md')).toBe('guide/')
    expect(routeFor('SECURITY.md')).toBe('reference/security')
    expect(routeFor('skills/pharmgx-reporter/SKILL.md')).toBe('skills/pharmgx-reporter')
    expect(routeFor('skills/pharmgx-reporter/docs.md')).toBe('skills/pharmgx-reporter')
    expect(routeFor('skills/pharmgx-reporter/Notes On Use.md')).toBe('skills/pharmgx-reporter/notes-on-use')
    expect(routeFor('skills/Top Level.md')).toBe('skills/repo-top-level')
    expect(routeFor('docs/some-note.md')).toBe('guide/notes/some-note')
    expect(routeFor('.github/PULL_REQUEST_TEMPLATE.md')).toBe('contributing/')
    expect(routeFor('GENOMEBOOK/DATA/SOULS/crick.soul.md')).toBe('guide/genomebook/data/souls/crick.soul')
    expect(routeFor('commands/analyse.md')).toBe('reference/commands/analyse')
    expect(routeFor('odd/place.md')).toBe('community/repo/odd/place')
  })

  it('sends unpublished files to the page that replaces them', () => {
    expect(routeFor('AGENTS.md')).toBe('contributing/')
    expect(routeFor('skills/galaxy-bridge/galaxy_skills/align-sequences.md')).toBe('skills/galaxy-bridge')
    expect(routeFor('skills/pharmgx-reporter/evals/x/scenario-0/task.md')).toBe('skills/pharmgx-reporter')
    expect(routeFor('skills/clawpathy-autoresearch/prompts/judge.md')).toBe('skills/clawpathy-autoresearch')
    expect(routeFor('skills/wes-clinical-report-es/SKILL.md')).toBe('skills/')
    expect(mapLink('AGENTS.md', '#tests')).toBe('/contributing/')
  })
})

describe('link rewriting', () => {
  it('maps Markdown files to site routes and keeps the hash', () => {
    expect(mapLink('docs/usage.md', '#install')).toBe('/guide/usage#install')
    expect(mapLink('skills/pharmgx-reporter', '')).toBe('/skills/pharmgx-reporter')
    expect(mapLink('skills', '')).toBe('/skills/')
    expect(mapLink('.', '')).toBe(GH)
  })

  it('sends non-Markdown files and folders to GitHub', () => {
    expect(mapLink('pyproject.toml', '')).toBe(`${GH}/blob/main/pyproject.toml`)
    expect(mapLink('scripts', '')).toBe(`${GH}/tree/main/scripts`)
  })

  it('rewrites relative links and images, leaving absolute URLs and anchors alone', () => {
    const md = [
      '[usage](usage.md#run) [site](https://example.org) [top](#top)',
      '![logo](img/logo.png)',
      '<a href="../README.md">readme</a>',
    ].join('\n')
    const out = sanitize(md, 'docs/index.md').split('\n')

    expect(out[0]).toBe('[usage](/guide/usage#run) [site](https://example.org) [top](#top)')
    expect(out[1]).toBe(`![logo](${RAW}docs/img/logo.png)`)
    expect(out[2]).toBe('<a href="/guide/">readme</a>')
  })

  it('sends GitHub links to rendered files and old slides/ URLs to their site page', () => {
    expect(sanitize(`[a](${GH}/blob/main/GOVERNANCE.md#tests)`, 'x.md')).toBe('[a](/community/governance#tests)')
    expect(sanitize(`[a](${GH}/blob/main/GOVERNANCE.md#L10)`, 'x.md')).toBe(`[a](${GH}/blob/main/GOVERNANCE.md#L10)`)
    expect(sanitize(`[a](${GH}/blob/main/pyproject.toml)`, 'x.md')).toBe(`[a](${GH}/blob/main/pyproject.toml)`)
    expect(sanitize('[a](https://clawbio.github.io/ClawBio/slides/)', 'x.md')).toBe(
      '[a](/presentations/top-1-percent-ai-user/index.html)',
    )
    expect(sanitize('[a](https://clawbio.ai/slides/genomebook/demo.html)', 'x.md')).toBe(
      '[a](/presentations/genomebook/demo.html)',
    )
  })

  it('leaves links as written when rewrite is off', () => {
    expect(sanitize('[a](b.md)', 'docs/x.md', false)).toBe('[a](b.md)')
  })
})

describe('sanitising for Vue', () => {
  it('escapes mustaches outside code', () => {
    expect(sanitize('Hello {{ name }}', 'x.md', false)).toBe('Hello &#123;&#123; name &#125;&#125;')
  })

  it('leaves inline code and fenced blocks untouched', () => {
    expect(sanitize('Use `{{ x }}` <T>', 'x.md', false)).toBe('Use `{{ x }}` &lt;T&gt;')

    const fenced = '```\n{{ raw }} <Unknown>\n```'

    expect(sanitize(fenced, 'x.md', false)).toBe(fenced)
  })

  it('closes an unclosed fence so it cannot swallow the page', () => {
    expect(sanitize('~~~\ncode', 'x.md', false)).toBe('~~~\ncode\n~~~')
  })

  it('escapes unknown tags and keeps allowed ones and autolinks', () => {
    expect(escapeTags('<sample-id> and <Foo bar="1">')).toBe('&lt;sample-id&gt; and &lt;Foo bar="1"&gt;')
    expect(escapeTags('<b>bold</b> <br>')).toBe('<b>bold</b> <br>')
    expect(escapeTags('<https://example.org>')).toBe('<https://example.org>')
    expect(escapeTags('a <b unterminated')).toBe('a &lt;b unterminated')
  })
})

describe('live numbers and versions', () => {
  it('binds fact markers to the build data and loads it from the page folder', () => {
    const { body, script } = liveFacts('**<!--fact:stars-->767<!--/fact--> stars**', 'community/brief', 'b.md')

    expect(body).toBe("**{{ live.stars.toLocaleString('en-GB') }} stars**")
    expect(script).toContain("from '../.vitepress/data/site-facts.data.ts'")
    expect(liveFacts('<!--fact:forks-->1<!--/fact-->', 'top', 'b.md').script).toContain("from './.vitepress/")
  })

  it('leaves text without markers alone and fails on an unknown fact', () => {
    expect(liveFacts('plain', 'a/b', 'b.md')).toStrictEqual({ body: 'plain', script: '' })
    expect(() => liveFacts('<!--fact:nope-->1<!--/fact-->', 'a/b', 'b.md')).toThrow(/unknown fact "nope"/u)
  })

  it('reads a dynamic version from the file [tool.hatch.version] names', () => {
    expect(hatchVersion('[tool.hatch.version]\npath = "clawbio/__init__.py"\n')).toMatch(/^\d+\.\d+\.\d+/u)
    expect(hatchVersion('[project]\nname = "x"\n')).toBe('')
    expect(hatchVersion('[tool.hatch.version]\npath = "no/such/file.py"\n')).toBe('')
  })

  it('knows published from unpublished files', () => {
    expect(unpublished('docs/usage.md')).toBeUndefined()
    expect(unpublished('skills/polars-bio/references/file_io.md')).toBeUndefined()
    expect(unpublished('corpas-30x/README.md')).toBeUndefined()
    expect(unpublished('SECURITY-AUDIT.md')).toBe('community/changelog')
  })
})

describe('coverage check', () => {
  it('passes when every tracked Markdown file has a page', () => {
    problems.length = 0
    const result = checkCoverage(new Set(sources))

    expect(problems).toStrictEqual([])
    expect(result.total).toBe(sources.length + EXCLUDED.length)
    expect(result.excluded).toBe(EXCLUDED.length)
  })

  it('gives the excluded internal files no page', () => {
    expect(EXCLUDED.length).toBeGreaterThan(0)
    expect(sources.filter((s) => EXCLUDED.some((e) => e.path === s))).toStrictEqual([])
  })

  it('lists the files that have no page', () => {
    problems.length = 0
    checkCoverage(new Set(sources.filter((s) => s !== 'docs/usage.md')))

    expect(problems).toHaveLength(1)
    expect(problems[0]).toContain('docs/usage.md')

    problems.length = 0
  })
})

describe('placeholder titles', () => {
  it("takes a skill's readable name when its heading is template text or a section heading, and fails when the name is template text too", () => {
    problems.length = 0

    expect(skillTitle('Skill Name', 'ncbi-datasets', 'skills/ncbi-datasets/SKILL.md')).toBe('Ncbi datasets')
    expect(skillTitle(undefined, 'vcf-annotator', 'x')).toBe('Vcf annotator')
    expect(skillTitle('VCF annotator', 'vcf-annotator', 'x')).toBe('VCF annotator')
    expect(skillTitle('Why This Exists', 'omics-target-evidence-mapper', 'x')).toBe('Omics target evidence mapper')
    expect(skillTitle('Overview', 'gwas-lookup', 'x')).toBe('Gwas lookup')
    expect(skillTitle('Introduction', 'gwas-lookup', 'x')).toBe('Gwas lookup')
    expect(readableName('omics_target-evidence')).toBe('Omics target evidence')
    expect(problems).toStrictEqual([])

    skillTitle('TODO', 'skill-name', 'skills/skill-name/SKILL.md')

    expect(problems).toHaveLength(1)

    problems.length = 0
  })

  it('fails a page titled with template text, except a template', () => {
    problems.length = 0
    checkTitle('Lorem ipsum', 'docs/x.md')
    checkTitle('Skill Name', 'templates/SKILL-TEMPLATE.md')
    checkTitle('Getting started', 'docs/y.md')

    expect(problems).toStrictEqual(['docs/x.md: placeholder title "Lorem ipsum"'])

    problems.length = 0
  })
})

describe('redirect mapping (docs.clawbio.ai URLs)', () => {
  const legacy = JSON.parse(
    readFileSync(new URL('../../.vitepress/data/legacy-urls.json', import.meta.url), 'utf8'),
  ) as LegacyUrl[]

  it('maps every old URL to a page that exists', () => {
    problems.length = 0

    expect(checkLegacyUrls()).toBe(legacy.length)
    expect(problems).toStrictEqual([])

    for (const [from, to] of legacy) {
      expect(pageExists(to), `${from} -> ${to}`).toBe(true)
    }
  })

  it('reports a route with no page', () => {
    expect(pageExists('/no/such/page')).toBe(false)
    expect(pageExists('/')).toBe(true)
    expect(pageExists('/skills/#anchor')).toBe(true)
  })
})

describe('main', () => {
  it('writes every page, the skill index, facts, sidebars and the manifest (what `npm run generate` does)', () => {
    main()
    const manifest = JSON.parse(readFileSync('.vitepress/generated/manifest.json', 'utf8')) as string[]
    const skills = JSON.parse(readFileSync('.vitepress/generated/skills.json', 'utf8')) as { name: string }[]
    const facts = JSON.parse(readFileSync('.vitepress/generated/facts.json', 'utf8')) as { skillCount: number }

    expect(facts.skillCount).toBe(skills.length)
    expect(manifest).toContain('skills/pharmgx-reporter.md')
    expect(manifest.length).toBeGreaterThan(skills.length)
    expect(readFileSync('skills/pharmgx-reporter.md', 'utf8')).toMatch(/^---\ntitle: /u)
    expect(problems).toStrictEqual([])
  })
})

// After main(), so the extra pages below never reach the sidebar.json it writes.
describe('generated sidebar groups', () => {
  it('puts a repository page with no hand-picked route in its folder group, sorted', () => {
    addSidebar('docs/z-note.md', 'guide/notes/z-note', 'Z note')
    addSidebar('docs/a-note.md', 'guide/notes/a-note', 'A note')
    addSidebar('docs/usage.md', 'guide/usage', 'Using ClawBio')

    expect(sidebarJson()['/guide/']?.filter((g) => g.text === 'More notes')).toStrictEqual([
      {
        text: 'More notes',
        collapsed: true,
        items: [
          { text: 'A note', link: '/guide/notes/a-note' },
          { text: 'Z note', link: '/guide/notes/z-note' },
        ],
      },
    ])
  })
})
