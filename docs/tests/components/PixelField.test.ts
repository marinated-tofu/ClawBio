// Component test for PixelField: a thousand squares shared out over a study's counts.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import PixelField from '../../.vitepress/theme/components/PixelField.vue'
import { SQUARES, groupsOf, pathsOf } from '../../.vitepress/theme/components/story/field.ts'

const counts = [22_578, 15_817, 10_388, 1203, 879]
const labels = { scale: 'About 23', lost: 'Lost' }
const classes = (step: number): (string | undefined)[] =>
  mount(PixelField, { props: { counts, labels, step } })
    .findAll('path')
    .map((p) => p.attributes('class'))

describe('pixel field', () => {
  it('shares the squares out in proportion, each used once', () => {
    expect(groupsOf(counts)).toStrictEqual([299, 241, 407, 14, 39])

    const squares = pathsOf(counts)
      .join('')
      .match(/M\d+ \d+/gu)

    expect(new Set(squares).size).toBe(SQUARES)
  })

  it('marks what a step loses, fades what went before and keeps the last group green', () => {
    expect(classes(0)).toStrictEqual(['here', 'here', 'here', 'here', 'here'])
    expect(classes(2)).toStrictEqual(['gone', 'lost', 'here', 'here', 'here'])
    expect(classes(4)).toStrictEqual(['gone', 'gone', 'gone', 'lost', 'here'])
  })
})
