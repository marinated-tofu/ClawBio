// What the build writes for a page: an Astro page, and a Vue component for each part that is live as a
// whole (scripts/site/template.ts, live.ts).
import { describe, expect, it } from 'vitest'
import type { Page } from '../../scripts/site/pages.ts'
import { pageOutput } from '../../scripts/site/template.ts'

const page = (html: string, more: Partial<Page> = {}): Page => ({
  path: 'docs/a/index',
  file: 'a/index.md',
  source: 'docs/a/index.md',
  title: 'A',
  heading: 'A | ClawBio',
  description: '',
  lang: 'en-GB',
  frontmatter: {},
  searched: true,
  head: [],
  italic: false,
  markdown: 'docs/a.md',
  html,
  script: '',
  ...more,
})
/** The Astro page made from a page. */
const astro = (html: string, more?: Partial<Page>): string => pageOutput(page(html, more)).at(-1)?.text ?? ''
/** What is in its layout, after its tags for the <head>. */
const body = (html: string, more?: Partial<Page>): string =>
  /set:html=\{"[^\n]*?"\} \/>(?<body>[\s\S]*)<\/Layout>/u.exec(astro(html, more))?.groups?.['body'] ?? ''

describe('the text of a page', () => {
  it('stays as it is written, in one piece', () => {
    expect(body('<h1>A</h1> <p v-pre>{{ x }} &amp; <br></p>')).toBe(
      String.raw`<Fragment set:html={"<h1>A</h1> <p>{{ x }} &amp; <br></p>"} />`,
    )
  })

  it('takes the values of its script and front matter', () => {
    expect(body('<p>{{ n }} of {{ $frontmatter.all }}</p>')).toBe(
      '<Fragment set:html={"<p>"} />{n}<Fragment set:html={" of "} />{frontmatter.all}<Fragment set:html={"</p>"} />',
    )
  })

  it('imports a picture that is beside it', () => {
    const text = astro('<img src="../x.png" alt="">')

    expect(text).toContain(`import picture0 from '../../../../x.png?url'`)
    expect(text).toContain(String.raw`<Fragment set:html={"<img src=\""} />{picture0}`)
  })

  it('has its tags for the <head>, with their values escaped', () => {
    const text = astro('', {
      head: [
        ['meta', { name: 'a', content: 'x "y" & z' }],
        ['script', {}, 'go()'],
      ],
    })

    expect(text).toContain(JSON.stringify('<meta name="a" content="x &quot;y&quot; &amp; z">\n<script>go()</script>'))
  })

  it('draws badges as VitePress does', () => {
    expect(body('<Badge type="info" text="MVP" />')).toContain(
      JSON.stringify('<span class="VPBadge info" dir="auto">MVP</span>'),
    )
    expect(body('<Badge>x</Badge>')).toContain(JSON.stringify('<span class="VPBadge tip" dir="auto">x</span>'))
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

  it('need no key and no names', () => {
    const html = body('<PluginTabs><PluginTabsTab>One</PluginTabsTab></PluginTabs>').replaceAll('\\', '')

    expect(html).toContain('<div class="plugin-tabs">')
    expect(html).toContain('tabindex="0"></button>')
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
    expect(text).toContain(
      '<Card big title={"A"} rows={frontmatter.rows} client:load client:visible={{ a: 1 }}></Card>',
    )
  })

  it('of the site need no import, and load their code near the screen when they react', () => {
    const text = astro('<StepVideo name="setup"><p>Step</p></StepVideo><DataList />')

    expect(text).toContain(`import StepVideo from '../../../../.vitepress/theme/components/StepVideo.vue'`)
    expect(text).toContain(
      `<StepVideo client:visible={{ rootMargin: '600px' }} name={"setup"}><Fragment set:html={"<p>Step</p>"} /></StepVideo>`,
    )
    expect(text).toContain('<DataList></DataList>')
  })

  it('fill named slots and repeat over a list', () => {
    const script = `import Card from '../Card.vue'\nconst cards = [1]`

    expect(body('<Card><template #top><b>T</b></template></Card>', { script })).toBe(
      '<Card><Fragment slot="top"><Fragment set:html={"<b>T</b>"} /></Fragment></Card>',
    )
    expect(body('<Card v-for="c in cards" :n="c" />', { script })).toBe('{cards.map((c) => (<Card n={c}></Card>))}')
  })

  it('must be known, and may not have what only Vue understands', () => {
    expect(() => pageOutput(page('<Nope />'))).toThrow('Unknown component <Nope>')
    expect(() => pageOutput(page('<DataList v-if="x" />'))).toThrow('An Astro page cannot have v-if="x"')
    expect(() => pageOutput(page('<DataList><template v-if="x">A</template></DataList>'))).toThrow(
      'An Astro page cannot have <template v-if',
    )
    expect(() => pageOutput(page('<p>'))).toThrow('a/index.md: ')
  })
})

describe('live parts', () => {
  const script = `import Scene from '../Scene.vue'\nimport Field from '../Field.vue'\nconst data = { a: 1, b: 2 }\nconst whole = [1]\nconst other = 3`

  it('are one Vue component, with the script and the front matter that they read', () => {
    const html =
      '<Scene client:visible :of="data.a" v-slot="{ step }"><Field :step="step" :l="$frontmatter.l" /><Badge type="tip" text="New" /></Scene>'
    const [part, text] = pageOutput(page(html, { script, frontmatter: { l: 1, big: 2 } }))

    expect(part?.path).toBe('site/generated/docs-a-index-0.vue')
    expect(part?.text).toContain(
      `import Scene from '../../Scene.vue'\nimport Field from '../../Field.vue'\nconst data =`,
    )
    expect(part?.text).toContain('const other = 3\nconst frontmatter = {"l":1}\n</script>')
    expect(part?.text).toContain(
      '<Field :step="step" :l="frontmatter.l" /><span class="VPBadge tip" dir="auto">New</span></Scene>',
    )
    expect(text?.text).toContain(`import Part0 from '../../../generated/docs-a-index-0.vue'`)
    expect(text?.text).toContain('<Part0 client:visible />')
  })

  it('load nothing of a page script that they do not read', () => {
    const [part] = pageOutput(page('<Scene v-slot="{ step }"><Field :step="step" /></Scene>', { script }))

    expect(part?.text).toContain(
      `<script setup lang="ts">\nimport Scene from '../../Scene.vue'\nimport Field from '../../Field.vue'\n</script>`,
    )
  })

  it('may use the components of the site, in a page without a script', () => {
    const html =
      '<DataList><template #above="list"><SkillGraph :list="list" /></template><p>{{ $frontmatter.x }}</p></DataList>'
    const [part, text] = pageOutput(page(html, { frontmatter: { x: 1 } }))

    expect(part?.text).toContain('components/DataList.vue')
    expect(part?.text).toContain('components/SkillGraph.vue')
    expect(part?.text).toContain('const frontmatter = {"x":1}')
    expect(text?.text).toContain('<Part0 client:load />')
  })

  it('may not have a badge that would be missing in the browser', () => {
    const html = '<Scene v-slot="{ step }"><Badge>{{ step }}</Badge></Scene>'

    expect(() => pageOutput(page(html, { script }))).toThrow(
      '<Badge> in a live part must be <Badge type="…" text="…" />',
    )
  })

  it('are the whole page when it holds state that its components change', () => {
    const html = '<div><StepVideo @done="n = 1" /></div><Badge type="tip" text="A" />'
    const [whole, text] = pageOutput(page(html, { script: 'const n = ref(0)', frontmatter: { a: 1 } }))

    expect(whole?.path).toBe('site/generated/docs-a-index.vue')
    expect(whole?.text).toContain('const n = ref(0)\nconst frontmatter = {"a":1}')
    expect(whole?.text).toContain('<template><div><div><StepVideo @done="n = 1" /></div><span class="VPBadge tip"')
    expect(text?.text).toContain('<Body client:load />')
  })
})
