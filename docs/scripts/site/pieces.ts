// The parts of a page's source: text that stays as it is written, and code of the Astro page.
import { posix } from 'node:path'

export interface Piece {
  readonly code: boolean
  readonly text: string
}
/** Elements without content end without a slash in HTML. */
const VOID = /(<(?:br|col|hr|img|input|source|track|wbr)\b[^<>]*?)\s*\/>/gu
export const raw = (text: string): Piece => ({ code: false, text: text.replaceAll(VOID, '$1>') })
export const code = (text: string): Piece => ({ code: true, text })

/** A picture beside the page (`src="../x.png"`) is a file of the build: its address comes from an import. */
export function placePictures(
  pieces: readonly Piece[],
  from: string,
  to: string,
): { readonly pieces: Piece[]; readonly imports: string[] } {
  const imports: string[] = []
  const place = (piece: Piece): Piece[] => {
    if (piece.code) {
      return [piece]
    }
    return piece.text.split(/(?<=\ssrc=")(\.{1,2}\/[^"]+)(?=")/u).map((text, i) => {
      if (i % 2 === 0) {
        return raw(text)
      }
      const name = `picture${String(imports.length)}`
      imports.push(`import ${name} from '${posix.relative(to, posix.join(from, text))}?url'`)
      return code(`{${name}}`)
    })
  }
  return { pieces: pieces.flatMap((piece) => place(piece)), imports }
}
