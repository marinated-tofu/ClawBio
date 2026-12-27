import { around, calm } from './dom.ts'

const PLAY_MS = 600

document.addEventListener('click', (event) => {
  const button = around(event, '[data-ease]')
  if (button instanceof HTMLButtonElement) {
    const isAcross = button.classList.toggle('across')
    button.querySelector('i')?.animate(
      { insetInlineStart: isAcross ? ['0%', '70%'] : ['70%', '0%'] },
      {
        duration: calm() ? 0 : PLAY_MS,
        easing: button.value,
        fill: 'forwards',
      },
    )
  }
})
