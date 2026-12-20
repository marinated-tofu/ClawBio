// Component tests for the skill catalog (skills/index.md): rendering, filters, the
// keyboard path through the controls, and an axe-core scan of the rendered DOM.
import { mount } from '@vue/test-utils'
import axe from 'axe-core'
import { nextTick } from 'vue'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import SkillCatalog from '../../.vitepress/theme/components/SkillCatalog.vue'
import SkillStatus from '../../.vitepress/theme/components/SkillStatus.vue'

// The site's base is / (the docs are at docs/ under it).
vi.mock('vitepress', () => ({ withBase: (path: string) => path }))

vi.mock('../../.vitepress/generated/skills.json', () => ({
  default: [
    {
      name: 'pharmgx-reporter',
      title: 'PharmGx Reporter',
      description: 'Pharmacogenomic report from consumer genetic data',
      status: 'mvp',
      tier: 'production',
      tags: ['pharmacogenomics', 'genomics'],
      category: 'clinical',
      alias: 'pharmgx',
      version: 'v0.2.0',
      license: 'MIT',
    },
    {
      name: 'rnaseq-de',
      title: 'RNA-seq DE',
      description: 'Differential expression for bulk RNA-seq',
      status: 'mvp',
      tier: 'production',
      tags: ['transcriptomics', 'genomics'],
      category: 'omics',
      alias: 'rnaseq',
      version: '',
      license: '',
    },
    {
      name: 'proteomics-qc',
      title: 'Proteomics QC',
      description: 'Quality control for mass-spec runs',
      status: 'planned',
      tier: 'spec-only',
      tags: ['proteomics', 'transcriptomics'],
      category: 'omics',
      alias: 'protqc',
      version: '0.1.0',
      license: 'Apache-2.0',
    },
  ],
}))

const render = (): ReturnType<typeof mount<typeof SkillCatalog>> =>
  mount(SkillCatalog, { attachTo: document.body, global: { components: { SkillStatus } } })

const names = (w: ReturnType<typeof render>): string[] => w.findAll('h2.name').map((h) => h.text())

/** Type into the search box and let the 120 ms debounce run. */
async function search(w: ReturnType<typeof render>, text: string): Promise<void> {
  await w.get('#skill-q').setValue(text)
  vi.advanceTimersByTime(150)
  await nextTick()
}

describe('skillCatalog', () => {
  beforeEach(() => vi.useFakeTimers())

  afterEach(() => vi.useRealTimers())

  it('renders every skill with its link, version and status', () => {
    const w = render()

    expect(names(w)).toStrictEqual(['pharmgx-reporter', 'rnaseq-de', 'proteomics-qc'])
    expect(w.get('#count').text()).toBe('3 of 3 skills')

    const first = w.get('#pharmgx-reporter')

    expect(first.get('a').attributes('href')).toBe('/docs/skills/pharmgx-reporter')
    expect(first.text()).toContain('v0.2.0')
    expect(first.text()).toContain('Licence: MIT')
    expect(w.get('#proteomics-qc').text()).toContain('Planned')

    w.unmount()
  })

  it('debounces the search so typing does not re-filter on every key', async () => {
    expect.hasAssertions()

    const w = render()
    await w.get('#skill-q').setValue('rnaseq')

    expect(names(w)).toHaveLength(3)

    vi.advanceTimersByTime(150)
    await nextTick()

    expect(names(w)).toStrictEqual(['rnaseq-de'])

    w.unmount()
  })

  it('offers only tags shared by more than one skill, most used first', () => {
    const w = render()
    const options = w.findAll('#skill-tag option').map((o) => o.text())

    expect(options).toStrictEqual(['All tags', 'genomics (2)', 'transcriptomics (2)'])

    w.unmount()
  })

  it('filters by search text, status and tag, and resets', async () => {
    expect.hasAssertions()

    const w = render()
    await search(w, '  PROTEOMICS ')

    expect(names(w)).toStrictEqual(['proteomics-qc'])

    await search(w, 'pharmgx')

    expect(names(w)).toStrictEqual(['pharmgx-reporter'])

    await search(w, '')
    await w.get('#skill-status').setValue('planned')

    expect(names(w)).toStrictEqual(['proteomics-qc'])

    await w.get('#skill-status').setValue('all')
    await w.get('#skill-tag').setValue('genomics')

    expect(names(w)).toStrictEqual(['pharmgx-reporter', 'rnaseq-de'])
    expect(w.get('#count').text()).toBe('2 of 3 skills')

    await search(w, 'nothing matches this')

    expect(names(w)).toStrictEqual([])
    expect(w.get('#count').text()).toBe('0 of 3 skills')

    await w.get('button.reset').trigger('click')

    expect(names(w)).toHaveLength(3)
    expect((w.get('#skill-q').element as HTMLInputElement).value).toBe('')

    w.unmount()
  })

  it('has a keyboard path: native controls in source order, Enter does not navigate', async () => {
    expect.hasAssertions()

    const w = render()
    const focusable = w.findAll('input, select, button, a[href]').map((e) => e.element as HTMLElement)
    // Every control is natively focusable and none jumps the tab order.
    for (const el of focusable) {
      expect(el.tabIndex).toBeGreaterThanOrEqual(0)
    }

    expect(w.findAll('[tabindex]').filter((e) => Number(e.attributes('tabindex')) > 0)).toHaveLength(0)
    expect(focusable.slice(0, 4).map((e) => e.id + e.className)).toStrictEqual([
      'skill-q',
      'skill-status',
      'skill-tag',
      'reset',
    ])

    // Typing then pressing Enter keeps the filter (the form's submit is prevented).
    const input = w.get('#skill-q')
    ;(input.element as HTMLInputElement).focus()

    expect(document.activeElement).toBe(input.element)

    await search(w, 'rnaseq')
    const submit = new Event('submit', { cancelable: true })
    w.get('form').element.dispatchEvent(submit)

    expect(submit.defaultPrevented).toBe(true)
    expect(names(w)).toStrictEqual(['rnaseq-de'])

    // The Reset control is a real <button type="button">, so Enter and Space activate it.
    const reset = w.get('button.reset')

    expect(reset.attributes('type')).toBe('button')

    await reset.trigger('click')

    expect(names(w)).toHaveLength(3)
    // The result count is announced politely.
    expect(w.get('#count').attributes()).toMatchObject({ role: 'status', 'aria-live': 'polite' })

    w.unmount()
  })

  it('has no axe-core violations', async () => {
    expect.hasAssertions()

    // axe-core schedules its own timers.
    vi.useRealTimers()
    const w = render()
    const result = await axe.run(w.element as Element, {
      rules: {
        // Contrast needs real layout and computed colours; the browser audit runs it on the built site.
        'color-contrast': { enabled: false },
        // A component on its own is not a page, so page-level landmark rules do not apply.
        region: { enabled: false },
      },
    })

    expect(result.violations.map((v) => `${v.id}: ${v.help}`)).toStrictEqual([])

    w.unmount()
  })
})
