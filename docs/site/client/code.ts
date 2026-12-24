// The code blocks' controls: the copy button, and the choice between the versions of a code group.
import { announce, start } from './dom.ts'

const COPIED_MS = 2000

/** The lines a reader wants: no removed lines of a diff, and no prompts of a shell session. */
export function codeText(block: Element): string {
  const code = block.querySelector('pre')?.cloneNode(true)
  if (!(code instanceof Element)) {
    return ''
  }
  for (const line of code.querySelectorAll('.vp-copy-ignore, .diff.remove')) {
    line.remove()
  }
  const text = code.textContent.replaceAll(/\n+/gu, '\n')
  const isShell = /\blanguage-(?:shellscript|shell|bash|sh|zsh)\b/u.test(block.className)
  return isShell ? text.replaceAll(/^ *[$>] /gmu, '').trim() : text
}

async function copy(button: HTMLElement, block: Element): Promise<void> {
  try {
    await navigator.clipboard.writeText(codeText(block))
  } catch {
    announce('The browser did not allow the copy')
    return
  }
  button.classList.add('copied')
  announce('Copied')
  setTimeout(() => {
    button.classList.remove('copied')
    announce('')
  }, COPIED_MS)
}

export function copyButtons(): void {
  document.addEventListener('click', ({ target }) => {
    const button =
      target instanceof Element ? target.closest<HTMLElement>('div[class*="language-"] > button.copy') : null
    const block = button?.parentElement
    if (button && block) {
      start(() => copy(button, block))
    }
  })
}

export function codeGroups(): void {
  document.addEventListener('change', ({ target }) => {
    const input = target instanceof HTMLInputElement ? target : null
    const group = input?.closest('.vp-code-group')
    if (input && group) {
      const chosen = [...group.querySelectorAll<HTMLInputElement>('.tabs input')].indexOf(input)
      for (const [i, block] of [...group.querySelectorAll('.blocks > *')].entries()) {
        block.classList.toggle('active', i === chosen)
      }
    }
  })
}
