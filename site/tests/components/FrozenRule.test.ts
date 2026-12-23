// Component test for FrozenRule: the expert, the code and the agents, one after another, and that
// the code it shows is the skill's own.
import { readFileSync } from 'node:fs'
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import FrozenRule from '../../.vitepress/theme/components/FrozenRule.vue'

const rule = { says: 'Avoid it', file: 'a.py', code: ['x = {', '}'], agents: ['One', 'Two'], answer: 'avoid' }
const hidden = (step: number): number => mount(FrozenRule, { props: { rule, step } }).findAll('.off').length

describe('frozen rule', () => {
  it('adds a part at each step', () => {
    expect([hidden(0), hidden(1), hidden(2)]).toStrictEqual([2, 1, 0])
  })

  it('gives every agent the same answer', () => {
    const w = mount(FrozenRule, { props: { rule, step: 2 } })

    expect(w.findAll('.agents p').map((p) => p.text())).toStrictEqual(['Oneavoid', 'Twoavoid'])
  })

  it("shows a rule that is in the skill's code", () => {
    const skill = readFileSync('../skills/pharmgx-reporter/pharmgx_reporter.py', 'utf8')

    expect(skill).toMatch(/"CYP2C19": \{[\s\S]*?"Poor Metabolizer": +\["\*2\/\*2"/u)
    expect(skill).toMatch(/"Clopidogrel": \{[^}]*"poor_metabolizer": "avoid"/u)
  })
})
