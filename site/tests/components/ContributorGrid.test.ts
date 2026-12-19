// Component test for the contributor grid (community/contributors.md).
import { mount } from '@vue/test-utils'
import axe from 'axe-core'
import { describe, expect, it } from 'vitest'
import ContributorGrid from '../../.vitepress/theme/components/ContributorGrid.vue'

const contributors = [
  { login: 'ada', avatar_url: 'https://avatars.example/1', html_url: 'https://github.com/ada', contributions: 12 },
  { login: 'bob', avatar_url: 'https://avatars.example/2', html_url: 'https://github.com/bob', contributions: 1 },
]

describe('contributorGrid', () => {
  it('links each contributor with a sized, lazy avatar and their count', () => {
    const w = mount(ContributorGrid, { props: { contributors } })
    const cards = w.findAll('li')

    expect(cards).toHaveLength(2)

    const img = w.get('img')

    expect(img.attributes()).toMatchObject({ alt: 'ada', width: '48', height: '48', loading: 'lazy' })
    expect(img.attributes('src')).toBe('https://avatars.example/1?s=96')
    expect(w.get('a').attributes('href')).toBe('https://github.com/ada')
    expect(cards[0]?.text()).toContain('12 commits')
    expect(cards[1]?.text()).toContain('1 commit')
    expect(cards[1]?.text()).not.toContain('commits')
  })

  it('has no axe violations', async () => {
    expect.hasAssertions()

    const w = mount(ContributorGrid, { props: { contributors }, attachTo: document.body })
    const res = await axe.run(w.element as Element, { rules: { 'color-contrast': { enabled: false } } })

    expect(res.violations).toStrictEqual([])

    w.unmount()
  })
})
