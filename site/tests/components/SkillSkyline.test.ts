// Component test for SkillSkyline: a tower for each theme, a square for each skill.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import SkillSkyline from '../../.vitepress/theme/components/SkillSkyline.vue'
import { violations } from './browser.ts'

const towers = [
  { id: 'risk', name: 'Risk', skills: 2, demo: 2 },
  { id: 'lab', name: 'Lab', skills: 5, demo: 4 },
  { id: 'cancer', name: 'Cancer', skills: 3, demo: 3 },
]
const labels = { summary: '10 skills in 3 themes', demo: 'Has demo data', none: 'No demo data' }

describe('skill skyline', () => {
  it('stands the tallest in the middle with the rex on it, and outlines the skills without demo data', () => {
    const w = mount(SkillSkyline, { props: { towers, labels } })

    expect(w.findAll('.tower').map((t) => t.get('span').text())).toStrictEqual(['Cancer', 'Lab', 'Risk'])
    expect(w.findAll('.squares i')).toHaveLength(10)
    expect(w.findAll('.squares .none')).toHaveLength(1)
    expect(w.findAll('.rex-seat')).toHaveLength(1)
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    await expect(
      violations(mount(SkillSkyline, { props: { towers, labels }, attachTo: document.body })),
    ).resolves.toStrictEqual([])
  })
})
