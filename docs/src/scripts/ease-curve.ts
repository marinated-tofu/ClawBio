import { start } from './dom.ts'

const PLAY_MS = 600

/** The square of an easing curve (components/EaseCurve.astro) crosses its track, or comes back, at a press. */
function playCurves(): void {
  for (const button of document.querySelectorAll<HTMLButtonElement>('[data-ease]')) {
    let isAcross = false
    button.addEventListener('click', () => {
      isAcross = !isAcross
      button.querySelector('i')?.animate(
        { insetInlineStart: isAcross ? ['0%', '70%'] : ['70%', '0%'] },
        {
          duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : PLAY_MS,
          easing: button.value,
          fill: 'forwards',
        },
      )
    })
  }
}

start(playCurves)
