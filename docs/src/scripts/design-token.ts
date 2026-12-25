import { start } from './dom.ts'

const SAID_MS = 1400

async function copy(button: HTMLButtonElement): Promise<void> {
  try {
    await navigator.clipboard.writeText(button.value)
  } catch {
    return
  }
  const said = button.nextElementSibling
  said?.replaceChildren('Copied')
  setTimeout(() => said?.replaceChildren(), SAID_MS)
}

/** A press on a colour of the design system (components/DesignToken.astro) copies its value. */
function copyTokens(): void {
  for (const button of document.querySelectorAll<HTMLButtonElement>('[data-copies]')) {
    button.addEventListener('click', () => {
      start(() => copy(button))
    })
  }
}

start(copyTokens)
