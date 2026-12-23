// The skill pages' script (.vitepress/scripts/generate.mts). Importing it reads the repository but
// writes nothing: it only writes when it is run.
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { pageOf } from '../../.vitepress/one-site.ts'
import { forVue, titleOf } from '../../.vitepress/scripts/generate.mts'
import type { LegacyUrl } from '../../.vitepress/types.ts'

const SITE = join(import.meta.dirname, '../..')

describe('a SKILL.md made safe for Vue', () => {
  it('escapes mustaches and unknown tags outside code', () => {
    expect(forVue('Hello {{ name }}')).toBe('Hello &#123;&#123; name }}')
    expect(forVue('<sample-id> and <Foo bar="1">')).toBe('&lt;sample-id> and &lt;Foo bar="1">')
  })

  it('keeps HTML, links in angle brackets and code as written', () => {
    for (const text of [
      '<b>bold</b> <br>',
      '<https://example.org>',
      'Use `{{ x }}`',
      '```\n# {{ raw }} <Unknown>\n```',
    ]) {
      expect(forVue(text)).toBe(text)
    }
  })

  it('makes a second top heading a section', () => {
    expect(forVue('# Notes\n\n## More')).toBe('## Notes\n\n## More')
  })
})

describe('skill titles', () => {
  it('is the heading, without its marks', () => {
    expect(titleOf('🧬 `VCF` Annotator', 'vcf-annotator')).toBe('VCF Annotator')
  })

  it("is the folder's name when the heading is missing or template text", () => {
    for (const heading of ['', 'Skill Name', 'Why This Exists', 'Overview']) {
      expect(titleOf(heading, 'ncbi-datasets')).toBe('Ncbi datasets')
    }
  })
})

describe('the page of a repository file', () => {
  it('is its path for a file in docs/, and its skill for a SKILL.md', () => {
    expect(pageOf('docs/usage.md')).toBe('/docs/usage')
    expect(pageOf('docs/tutorials/index.md')).toBe('/docs/tutorials/')
    expect(pageOf('docs/tutorials')).toBe('/docs/tutorials/')
    expect(pageOf('docs')).toBe('/docs/')
    expect(pageOf('skills')).toBe('/docs/skills/')
    expect(pageOf('skills/pharmgx-reporter/SKILL.md')).toBe('/docs/skills/pharmgx-reporter')
    expect(pageOf('CONTRIBUTING.md')).toBe('/docs/contributing/')
  })

  it('is none for a file the site does not build', () => {
    for (const file of [
      'CHANGELOG.md',
      'docs/genomebook.md',
      'docs/talks',
      'docs/no-such.md',
      'skills/pharmgx-reporter/x.md',
    ]) {
      expect(pageOf(file)).toBeUndefined()
    }
  })
})

describe('old docs.clawbio.ai addresses', () => {
  const legacy = JSON.parse(readFileSync(join(SITE, '.vitepress/data/legacy-urls.json'), 'utf8')) as LegacyUrl[]
  const moved = JSON.parse(readFileSync(join(SITE, 'redirects/docs.json'), 'utf8')) as Record<string, string>
  const answers = (to: string): boolean => {
    const path = to.replace(/#.*$/u, '')
    const file = path.slice(1)
    return (
      Object.hasOwn(moved, `/docs${path}`) ||
      [`${file}.md`, `${file}index.md`, `public/${file}`].some((f) => existsSync(join(SITE, f)))
    )
  }

  it('each lead to a page, or to an address that does', () => {
    expect(legacy.filter(([, to]) => !answers(to))).toStrictEqual([])
    expect(answers('/no/such/page')).toBe(false)
  })
})
