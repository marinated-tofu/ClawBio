import { around, start } from './dom.ts'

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

document.addEventListener('click', (event) => {
  const button = around(event, '[data-copies]')
  if (button instanceof HTMLButtonElement) {
    start(() => copy(button))
  }
})
