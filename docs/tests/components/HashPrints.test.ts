// Component test for HashPrints: a checksum as pixels, and whether two runs' files are the same.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import replay from '../../.vitepress/data/replay.json' with { type: 'json' }
import HashPrints from '../../.vitepress/theme/components/HashPrints.vue'
import { bits } from '../../.vitepress/theme/components/story/print.ts'
import { violations } from './browser.ts'

const labels = { first: 'First run', replay: 'Replay', same: 'identical', differs: 'different' }

describe('hash prints', () => {
  it('draws a pixel for each bit that is 1', () => {
    expect(bits(`8${'0'.repeat(62)}1`)).toBe('M0 0h1v1h-1zM15 15h1v1h-1z')
    expect(bits('f'.repeat(64)).match(/M/gu)).toHaveLength(256)
  })

  it('says which files are the same in both runs', () => {
    const files = [
      { name: 'a.csv', first: 'a1', replay: 'a1' },
      { name: 'b.csv', first: 'a1', replay: 'a2' },
    ]
    const w = mount(HashPrints, { props: { files, labels } })

    expect(w.findAll('li').map((li) => li.classes('same'))).toStrictEqual([true, false])
    expect(w.findAll('.visually-hidden').map((s) => s.text())).toStrictEqual(['identical', 'different'])
  })

  it("shows the recorded runs' nine files, all the same, without accessibility violations", async () => {
    expect.hasAssertions()

    const w = mount(HashPrints, { props: { files: replay.files, labels }, attachTo: document.body })

    expect(w.findAll('li.same')).toHaveLength(9)
    await expect(violations(w)).resolves.toStrictEqual([])
  })
})
