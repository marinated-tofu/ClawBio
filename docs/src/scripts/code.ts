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

async function copy(button: Element): Promise<void> {
  const show = (isCopied: boolean, text: string): void => {
    button.classList.toggle('copied', isCopied)
    announce(text)
  }
  try {
    await navigator.clipboard.writeText(codeText(button.parentElement ?? button))
    show(true, 'Copied')
  } catch {
    show(false, 'The browser did not allow the copy')
  }
  setTimeout(show, COPIED_MS, false, '')
}

/** Listens on the page, because a live part writes its code blocks anew when its JavaScript arrives. */
export function codeBlocks(): void {
  document.addEventListener('click', ({ target }) => {
    const button = target instanceof Element ? target.closest('div[class*="language-"] > button.copy') : null
    if (button) {
      start(() => copy(button))
    }
  })
  document.addEventListener('change', ({ target }) => {
    const group = target instanceof Element ? target.closest('.vp-code-group') : null
    const inputs = [...(group?.querySelectorAll('.tabs input') ?? [])]
    for (const [i, block] of [...(group?.querySelectorAll('.blocks > *') ?? [])].entries()) {
      block.classList.toggle('active', inputs[i] === target)
    }
  })
}
