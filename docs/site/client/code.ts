// The code blocks' controls: the copy button, and the choice between the versions of a code group.
import { announce, start } from './dom.ts'

const COPIED_MS = 2000

/** The lines a reader wants: no removed lines of a diff, and no prompts of a shell session. */
export function codeText(block: Element): string {
  const code = document.createElement('div')
  code.innerHTML = block.querySelector('pre')?.innerHTML ?? ''
  for (const line of code.querySelectorAll('.vp-copy-ignore, .diff.remove')) {
    line.remove()
  }
  const text = code.textContent.replaceAll(/\n+/gu, '\n')
  const isShell = /\blanguage-(?:shellscript|shell|bash|sh|zsh)\b/u.test(block.className)
  return isShell ? text.replaceAll(/^ *[$>] /gmu, '').trim() : text
}

export function codeBlocks(): void {
  for (const button of document.querySelectorAll('div[class*="language-"] > button.copy')) {
    const show = (isCopied: boolean, text: string): void => {
      button.classList.toggle('copied', isCopied)
      announce(text)
    }
    const copy = async (): Promise<void> => {
      try {
        await navigator.clipboard.writeText(codeText(button.parentElement ?? button))
        show(true, 'Copied')
      } catch {
        show(false, 'The browser did not allow the copy')
      }
      setTimeout(show, COPIED_MS, false, '')
    }
    button.addEventListener('click', () => {
      start(copy)
    })
  }
  for (const group of document.querySelectorAll('.vp-code-group')) {
    const blocks = [...group.querySelectorAll('.blocks > *')]
    const inputs = [...group.querySelectorAll('.tabs input')]
    group.addEventListener('change', ({ target }) => {
      for (const [i, block] of blocks.entries()) {
        block.classList.toggle('active', inputs[i] === target)
      }
    })
  }
}
