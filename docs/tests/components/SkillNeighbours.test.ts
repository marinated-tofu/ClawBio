import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import SkillNeighbours from '../../src/components/SkillNeighbours.vue'

describe('skill neighbours', () => {
  it('links every skill this one works with', () => {
    const w = mount(SkillNeighbours, {
      props: {
        title: 'Works with',
        skill: { name: 'a', title: 'Skill A', theme: 'medicines' },
        neighbours: [
          { name: 'b', title: 'Skill B', theme: 'risk' },
          { name: 'c', title: 'A skill with a very long name indeed', theme: 'lab' },
        ],
      },
    })
    const links = w.findAll('a')

    expect(w.text()).toContain('Works with')
    expect(links.map((a) => a.attributes('href'))).toStrictEqual(['/preview/docs/skills/b', '/preview/docs/skills/c'])
    expect(links[1]?.attributes('aria-label')).toBe('A skill with a very long name indeed')
    expect(links[1]?.text()).toContain('A skill with a very…')
    expect(w.findAll('line')).toHaveLength(2)
  })
})
