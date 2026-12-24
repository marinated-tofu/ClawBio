// The headings of a page (site/theme/outline.ts).
import { describe, expect, it } from 'vitest'
import { outlineOf } from '../../site/theme/outline.ts'

const HTML =
  '<h1 id="t">T</h1><h2 id="a">A &amp; <code>b</code> &odd; <a class="header-anchor" href="#a">#</a></h2><h3 id="b">B <span class="VPBadge tip">New</span></h3><h4 id="c">C</h4><h2 id="d">D</h2><h2>None</h2>'
const links = (outline: unknown): unknown =>
  outlineOf(HTML, outline).map(({ link, children }) => [link, children.map((child) => child.link)])

describe('the list of headings', () => {
  it('is a tree with their text, without permalinks and badges', () => {
    expect(outlineOf(HTML, [2, 3])).toStrictEqual([
      { level: 2, title: 'A & b &odd;', link: '#a', children: [{ level: 3, title: 'B', link: '#b', children: [] }] },
      { level: 2, title: 'D', link: '#d', children: [] },
    ])
  })

  it.each([
    [
      'a level',
      2,
      [
        ['#a', []],
        ['#d', []],
      ],
    ],
    ['two levels', [3, 4], [['#b', ['#c']]]],
    [
      'deep',
      'deep',
      [
        ['#a', ['#b']],
        ['#d', []],
      ],
    ],
    ['an object', { level: 3 }, [['#b', []]]],
    [
      'nothing',
      undefined,
      [
        ['#a', []],
        ['#d', []],
      ],
    ],
    ['false', false, []],
  ])('has the levels of %s', (_, outline, result) => {
    expect(links(outline)).toStrictEqual(result)
  })
})
