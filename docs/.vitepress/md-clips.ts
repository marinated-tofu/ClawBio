// A short silent clip, written as an image: `![What it shows](/assets/clip.mp4)` becomes a looping
// video with the browser's controls. It never starts by itself, and its file loads when it is played:
// until then it shows its poster, the .webp of the same name, which also gives it its size.
import { readFileSync } from 'node:fs'
import type { MarkdownRenderer } from 'vitepress'
import { imageFile, imageSize } from './md-images.ts'

/** A markdown-it plugin: Markdown images whose file is an .mp4. */
export function clips(roots: { repo: string; site: string }): (md: MarkdownRenderer) => void {
  return (md) => {
    const { image } = md.renderer.rules
    md.renderer.rules['image'] = (tokens, idx, opts, env, self) => {
      const { [idx]: token } = tokens
      const src = String(token?.attrGet('src') ?? '')
      if (!token || !src.endsWith('.mp4')) {
        return image ? image(tokens, idx, opts, env, self) : self.renderToken(tokens, idx, opts)
      }
      const poster = src.replace(/mp4$/u, 'webp')
      const file = imageFile(poster, 'index.md', roots)
      const size = file === undefined ? undefined : imageSize(readFileSync(file))
      if (!size) {
        throw new Error(`${src}: a clip needs a poster, ${poster}`)
      }
      const captions = `<track kind="captions" srclang="en" label="English" src="${src.slice(0, src.indexOf('/assets/'))}/assets/silent.vtt">`
      const attrs = { src, poster, width: size.width, height: size.height, 'aria-label': token.content }
      const text = Object.entries(attrs).map(([k, v]) => `${k}="${md.utils.escapeHtml(String(v))}"`)
      return `<video ${text.join(' ')} preload="none" controls loop muted playsinline>${captions}</video>`
    }
  }
}
