// Clips written as Markdown images (.vitepress/md-clips.ts).
import { describe, expect, it } from 'vitest'
import { createMarkdownRenderer } from 'vitepress'
import { clips } from '../../.vitepress/md-clips.ts'

const md = await createMarkdownRenderer('.')
md.use(clips({ repo: '..', site: '.' }))

describe('clips', () => {
  it('turns an .mp4 image into a video with its poster and size', () => {
    const html = md.render('![A "helix"](/assets/design-system/dither-field.mp4)')

    expect(html).toContain('<video src="/assets/design-system/dither-field.mp4"')
    expect(html).toContain('poster="/assets/design-system/dither-field.webp" width="480" height="480"')
    expect(html).toContain('aria-label="A &quot;helix&quot;" preload="none" controls loop muted playsinline')
  })

  it('leaves other images as they are', () => {
    expect(md.render('![A logo](/logo.png)')).toContain('<img')
  })

  it('fails on a clip without a poster', () => {
    expect(() => md.render('![A clip](/assets/no-such-clip.mp4)')).toThrow('needs a poster')
  })
})
