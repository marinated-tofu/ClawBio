// The data behind the pages' cards and lists, and the files that the build writes for machines.
import { createHash } from 'node:crypto'
import { existsSync } from 'node:fs'
import type { GetStaticPaths, GetStaticPathsItem } from 'astro'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { baseline, benchItems, itemsOf, meta, tests } from '../../src/data/benchmarks.ts'
import { built, crowd, events, faces, hatchery, trail, workshops } from '../../src/data/community.ts'
import { open, showcase } from '../../src/data/home.ts'
import { pages } from '../../src/data/pages.ts'
import { items as library } from '../../src/data/skill-list.ts'
import { moved } from '../../src/redirects.ts'

const addresses = new Set(pages.map(({ address }) => address))
/** The addresses of this site in some data that lead to no page and no file of public/. */
const dead = (data: unknown): string[] =>
  [...JSON.stringify(data).matchAll(/"(?:href|link|image)":"(\/[^"#]*)/gu)]
    .map(([, address = '']) => address)
    .filter((address) => !addresses.has(address) && !existsSync(`public${address}`))

/** What an endpoint of src/pages answers. */
async function answer(page: { GET: unknown }, props: object = {}): Promise<string> {
  const endpoint = page.GET as (context: { props: object }) => Promise<Response> | Response
  const response = await endpoint({ props })
  return response.text()
}

/** The pages that an endpoint writes. */
async function pathsOf({ getStaticPaths }: { getStaticPaths: GetStaticPaths }): Promise<GetStaticPathsItem[]> {
  const paths = await getStaticPaths({ paginate: () => [], routePattern: '' })
  return paths.flat()
}

describe('the cards and lists', () => {
  it('link only what there is', () => {
    expect(
      dead([trail, events, crowd, workshops, built, faces, hatchery, open, showcase, benchItems, meta, library]),
    ).toStrictEqual([])
  })

  it('give each row of the leaderboard its own id, and a square to each of its tests', () => {
    expect(new Set(benchItems.map(({ id }) => id)).size).toBe(benchItems.length)
    expect(tests.filter(({ pass, total }) => !(pass <= total))).toStrictEqual([])
    expect(baseline.pass).toBeLessThanOrEqual(baseline.total)
  })
})

describe('a row of the leaderboard', () => {
  const row = {
    skill: 'a',
    folder: 'a',
    pass: 9,
    evaluated: 10,
    harnessErrors: 0,
    findings: ['x (2)'],
    status: 'clear',
  } as const

  it('shows its rate, its findings and its page', () => {
    expect(itemsOf([{ ...row, findings: ['x (2)'] }])).toMatchObject([
      {
        id: 'a',
        link: '/docs/skills/a',
        badge: { text: 'Clear', type: 'tip' },
        tags: ['x (2)'],
        cells: { pass: '9 / 10', rate: '90.0%' },
      },
    ])
  })

  it('says when the harness failed, and has an id of its own for a second harness', () => {
    const failed = {
      ...row,
      folder: 'nutrigx-advisor',
      evaluated: 0,
      harnessErrors: 3,
      findings: [],
      status: 'infra',
    } as const
    const [first, second] = itemsOf([
      { ...failed, findings: [] },
      { ...failed, findings: [] },
    ])

    expect(first).toMatchObject({ id: 'nutrigx', tags: ['none'], cells: { pass: '0 / 0 (3 infra)', rate: 'infra' } })
    expect(second?.id).toBe('nutrigx-1')
  })
})

describe('a new benchmark run', () => {
  it('takes nothing over from what was said about the last one', async () => {
    expect.hasAssertions()

    const { bench } = await import('../../src/data/site-facts.ts')
    vi.resetModules()
    vi.doMock('../../../bench_runs/leaderboard.json', () => ({ default: { ...bench, note: '', rows: [] } }))
    const { note } = await import('../../src/data/benchmarks.ts')
    const { open: cards } = await import('../../src/data/home.ts')
    vi.doUnmock('../../../bench_runs/leaderboard.json')

    expect(note).toBe('Every skill of this run is in the list')
    expect(JSON.stringify(cards)).not.toContain('regressed')
  })
})

describe('the numbers of the related projects', () => {
  it('are the snapshot’s, or GitHub’s', async () => {
    expect.hasAssertions()

    const { countedFrom, forks, stars } = await import('../../src/data/related-projects.ts')

    expect(countedFrom).toMatch(/^snapshot of/u)
    expect([stars('no/such'), forks('no/such')]).toStrictEqual(['?', '?'])

    vi.stubEnv('SITE_LIVE_NUMBERS', '1')
    vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ stargazers_count: 1234, forks_count: 5 })))
    vi.resetModules()
    const live = await import('../../src/data/related-projects.ts')

    expect([live.stars('GPTomics/bioSkills'), live.countedFrom]).toStrictEqual([
      '1,234',
      expect.stringMatching(/^GitHub API/u),
    ])
  })
})

describe('the events', () => {
  it('are asked of Luma only with a key', async () => {
    expect.hasAssertions()

    const warn = vi.spyOn(console, 'warn').mockReturnValue()
    const ask = vi.fn<typeof fetch>(() => Promise.resolve(new Response('', { status: 500 })))
    vi.stubGlobal('fetch', ask)
    vi.stubEnv('SITE_LIVE_NUMBERS', '1')
    vi.stubEnv('LUMA_API_KEY', '')
    vi.resetModules()
    const { luma } = await import('../../src/data/luma-events.ts')

    expect(ask).not.toHaveBeenCalled()

    vi.stubEnv('LUMA_API_KEY', 'k')
    vi.resetModules()
    const asked = await import('../../src/data/luma-events.ts')

    expect(asked.luma.past).toStrictEqual(luma.past)
    expect(warn).toHaveBeenCalledExactlyOnceWith(expect.stringContaining('using the sample events'))
  })
})

describe('the files for machines', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('name every page that a search may list', async () => {
    expect.hasAssertions()

    const listed = pages.filter(({ search }) => search)
    const sitemap = await answer(await import('../../src/pages/sitemap.xml.ts'))
    const llms = await answer(await import('../../src/pages/llms.txt.ts'))
    const full = await answer(await import('../../src/pages/llms-full.txt.ts'))
    const inside = listed.filter(({ address }) => address !== '/').map(({ markdown }) => markdown)

    expect(
      [...sitemap.matchAll(/<loc>https:\/\/clawbio\.ai(.*?)<\/loc>/gu)].map(([, address]) => address),
    ).toStrictEqual(listed.map(({ address }) => address))
    expect(inside.filter((file) => llms.split(`(https://clawbio.ai${file})`).length !== 2)).toStrictEqual([])
    expect(inside.filter((file) => !full.includes(`url: https://clawbio.ai${file}\n`))).toStrictEqual([])
  })

  it('are a page’s Markdown, and a page at each old address', async () => {
    expect.hasAssertions()

    const markdown = await import('../../src/pages/[...page].md.ts')
    const old = await import('../../src/pages/[...moved].html.ts')
    const files = await pathsOf(markdown)
    const usage = files.find(({ params }) => params['page'] === 'docs/usage')
    const redirects = await pathsOf(old)
    const join = redirects.find(({ params }) => params['moved'] === 'join/slack/index')
    const skills = redirects.find(({ params }) => params['moved'] === 'skills')

    await expect(answer(markdown, usage?.props)).resolves.toMatch(
      /^---\nurl: https:\/\/clawbio\.ai\/docs\/usage\.md\n/u,
    )
    await expect(answer(old, join?.props)).resolves.toContain('url=https://join.slack.com/')
    expect(skills?.props).toStrictEqual({ to: '/preview/docs/skills/' })
    expect(redirects).toHaveLength(Object.keys(moved).length)
  })

  it('are each skill’s own file, listed with its checksum', async () => {
    expect.hasAssertions()

    const own = await import('../../src/pages/docs/.well-known/agent-skills/[...file].ts')
    const index = await import('../../src/pages/docs/.well-known/agent-skills/index.json.ts')
    const { skills } = JSON.parse(await answer(index)) as { skills: Record<'digest' | 'name' | 'url', string>[] }
    const files = await pathsOf(own)
    const digests = await Promise.all(
      files.map(async ({ props }) =>
        createHash('sha256')
          .update(await answer(own, props))
          .digest('hex'),
      ),
    )

    expect(
      files.map(({ params }, i) => ({
        url: `/preview/docs/.well-known/agent-skills/${String(params['file'])}`,
        digest: `sha256:${String(digests[i])}`,
      })),
    ).toStrictEqual(skills.map(({ url, digest }) => ({ url, digest })))
  })

  it('say which build this is', async () => {
    expect.hasAssertions()

    const { id, commit } = JSON.parse(await answer(await import('../../src/pages/build.json.ts'))) as Record<
      string,
      string
    >

    expect(commit).toMatch(/^[\da-f]{40}$/u)
    expect(id).toMatch(new RegExp(`^${String(commit)}-\\d+$`, 'u'))
  })
})
