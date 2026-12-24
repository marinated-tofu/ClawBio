// Component test for DesignSample: the buttons, the checked field, the switches and the cards.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import DesignSample from '../../.vitepress/theme/components/DesignSample.vue'
import type { Sample } from '../../.vitepress/theme/components/DesignSample.vue'
import { violations } from './browser.ts'

const sample = (s: Sample): ReturnType<typeof mount> =>
  mount(DesignSample, { props: { sample: s }, attachTo: document.body })

describe('design sample', () => {
  it('shows buttons in their looks', () => {
    const w = sample({
      kind: 'button',
      items: [
        { text: 'Run', look: 'primary', small: true },
        { text: 'Stop', look: 'danger', disabled: true },
      ],
    })

    expect(w.findAll('button').map((b) => b.classes())).toStrictEqual([['primary', 'small'], ['danger']])
    expect(w.findAll('button')[1]?.attributes()).toHaveProperty('disabled')
  })

  it('swaps the hint for the fix while the text is wrong', async () => {
    expect.hasAssertions()

    const w = sample({
      kind: 'field',
      label: 'ID',
      hint: 'On the tube.',
      fix: 'Starts with A.',
      value: 'B',
      pattern: '^A',
    })

    expect(w.find('small').text()).toBe('Starts with A.')

    await w.find('input').setValue('A1')

    expect(w.find('small').text()).toBe('On the tube.')
    await expect(violations(w)).resolves.toStrictEqual([])
  })

  it('tells a switch from a checkbox', async () => {
    expect.hasAssertions()

    const w = sample({
      kind: 'choice',
      name: 'Run settings',
      items: [
        { text: 'Auto-run', look: 'switch', on: true },
        { text: 'VCF', look: 'checkbox', on: false },
      ],
    })

    expect(w.findAll('input').map((i) => i.attributes('role'))).toStrictEqual(['switch', undefined])
    await expect(violations(w)).resolves.toStrictEqual([])
  })

  it('marks the chosen card', () => {
    const card = { type: 'Skill', text: 'What it does.', status: 'Passed' }
    const w = sample({
      kind: 'card',
      items: [
        { ...card, name: 'One' },
        { ...card, name: 'Two', chosen: true },
      ],
    })

    expect(w.find('.chosen b').text()).toBe('Two')
  })
})
