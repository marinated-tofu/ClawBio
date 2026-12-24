// What the build writes for a page: an Astro page (scripts/site/compile.ts).
import { describe, expect, it } from 'vitest'
import { astroPage } from '../../scripts/site/compile.ts'
import type { Page } from '../../scripts/site/pages.ts'

const page = (html: string, more: Partial<Page> = {}): Page => ({
  path: 'docs/a/index',
  address: 'docs/a/',
  file: 'a/index.md',
  source: 'docs/a/index.md',
  title: 'A',
  heading: 'A | ClawBio',
  description: '',
  lang: 'en-GB',
  frontmatter: {},
  searched: true,
  head: [],
  headers: [],
  markdown: 'docs/a.md',
  html,
  script: '',
  ...more,
})
/** The Astro page made from a page. */
const astro = (html: string, more?: Partial<Page>): string => astroPage(page(html, more))
/** What is in its layout, after its tags for the <head>. */
const body = (html: string, more?: Partial<Page>): string =>
  (/<\/Fragment>(.*)<\/Layout>/su.exec(astro(html, more))?.[1] ?? '').replaceAll('<Fragment set:html={""} />', '')

describe('the text of a page', () => {
  it('stays as it is written, in one piece', () => {
    expect(body('<h1>A</h1> <code v-pre>{{ x }} &amp; <br></code>')).toBe(
      String.raw`<Fragment set:html={"<h1>A</h1> <code>{{ x }} &amp; <br></code>"} />`,
    )
  })

  it('takes the values of its script and front matter', () => {
    expect(body('<p>{{ n }} of {{ $frontmatter.all }}</p>')).toBe(
      '<Fragment set:html={"<p>"} />{ n }<Fragment set:html={" of "} />{ page.frontmatter.all }<Fragment set:html={"</p>"} />',
    )
  })

  it('has its tags for the <head>, with their values escaped', () => {
    const text = astro('', {
      head: [
        ['meta', { name: 'a', content: 'x "y"' }],
        ['script', {}, 'go()'],
      ],
    })

    expect(text).toContain(JSON.stringify('<meta name="a" content="x &quot;y&quot;">\n<script>go()</script>'))
  })

  it('draws badges as VitePress does', () => {
    expect(body('<Badge type="info" text="MVP" />')).toContain(
      JSON.stringify('<span class="VPBadge info" dir="auto">MVP</span>'),
    )
  })
})

describe('tabs', () => {
  const tabs =
    '<PluginTabs sharedStateKey="agent"><PluginTabsTab label="A b">One</PluginTabsTab><PluginTabsTab label="C">Two</PluginTabsTab></PluginTabs>'

  it('follow the WAI-ARIA pattern, with the first one open', () => {
    const html = body(tabs).replaceAll('\\', '')

    expect(html).toContain('<div class="plugin-tabs" data-key="agent">')
    expect(html).toContain('id="tab-1-0" aria-controls="panel-1-0" aria-selected="true" tabindex="0">A b</button>')
    expect(html).toContain('id="tab-1-1" aria-controls="panel-1-1" aria-selected="false" tabindex="-1">C</button>')
    expect(html).toContain('id="panel-1-1" aria-labelledby="tab-1-1" tabindex="0" hidden>Two</div>')
  })

  it('need no key', () => {
    const html = body('<PluginTabs ><PluginTabsTab label="A">One</PluginTabsTab></PluginTabs>').replaceAll('\\', '')

    expect(html).toContain('<div class="plugin-tabs">')
  })
})

describe('components', () => {
  it('are drawn in the build, with the attributes they have in Markdown', () => {
    const script = `import Card from '../.vitepress/theme/components/Card.vue'`
    const text = astro(
      '<Card big title="A" :key="1" :rows="$frontmatter.rows" client:load client:visible="{ a: 1 }" />',
      {
        script,
      },
    )

    expect(text).toContain(`import Card from '../../../../.vitepress/theme/components/Card.vue'`)
    expect(text).toContain('<Card big title="A" rows={page.frontmatter.rows} client:load client:visible={{ a: 1 }} />')
  })

  it('of the site need no import, and load their code near the screen when they react', () => {
    const text = astro('<StepVideo name="setup"><p>Step</p></StepVideo><DataList />')

    expect(text).toContain(`import StepVideo from '../../../../.vitepress/theme/components/StepVideo.vue'`)
    expect(text).toContain(
      `<StepVideo client:visible={{ rootMargin: '600px' }} name="setup"><Fragment set:html={"<p>Step</p>"} /></StepVideo>`,
    )
    expect(text).toContain('<DataList />')
  })

  it('fill named slots and repeat over a list', () => {
    const script = `import Card from '../Card.vue'\nconst cards = [1]`

    expect(body('<Card><template #top><b>T</b></template></Card>', { script })).toBe(
      '<Card><Fragment slot="top"><Fragment set:html={"<b>T</b>"} /></Fragment></Card>',
    )
    expect(body('<Card v-for="c in cards" :n="c" />', { script })).toBe('{cards.map((c) => (<Card n={c} />))}')
  })

  it('may not have what only Vue understands', () => {
    expect(() => astro('<DataList v-if="x" />')).toThrow('An Astro page cannot have <DataList v-if="x" />')
    expect(() => astro('<DataList><template v-if="x">A</template></DataList>')).toThrow('cannot have <template v-if')
  })
})
