import { around } from './dom.ts'

const SWIPE = 50

const isTaken = (event: KeyboardEvent): boolean =>
  event.altKey ||
  event.ctrlKey ||
  event.metaKey ||
  around(event, event.key === ' ' ? 'button, dialog' : 'dialog') !== null

/** Shows the slide that `to` picks from the one that is shown now. False on a page without slides. */
function show(to: (at: number, last: number) => number): boolean {
  const slides = [...document.querySelectorAll('.cb-deck .slide')]
  const last = slides.length - 1
  const shown = slides.findIndex((slide) => slide.classList.contains('active'))
  const at = Math.max(0, Math.min(last, to(shown, last)))
  for (const [i, slide] of slides.entries()) {
    slide.classList.toggle('active', i === at)
  }
  const [place, share] = [`${String(at + 1)} / ${String(slides.length)}`, ((at + 1) / slides.length) * 100]
  document.querySelector('.cb-deck .counter')?.replaceChildren(place)
  document.querySelector('.cb-deck .progress rect')?.setAttribute('width', `${String(share)}%`)
  const [previous, next] = document.querySelectorAll('.cb-deck .controls button')
  previous?.toggleAttribute('disabled', at === 0)
  next?.toggleAttribute('disabled', at === last)
  return slides.length > 0
}
const move = (by: number): boolean => show((at) => at + by)

document.addEventListener('click', (event) => {
  const button = around(event, '.cb-deck .controls button')
  if (button) {
    move(button.nextElementSibling ? -1 : 1)
  }
})
document.addEventListener('keydown', (event) => {
  const turn = {
    ArrowRight: () => move(1),
    ' ': () => move(1),
    ArrowLeft: () => move(-1),
    Home: () => show(() => 0),
    End: () => show((_, last) => last),
  }[event.key]
  if (turn && !isTaken(event) && turn()) {
    event.preventDefault()
  }
})
let touched = 0
document.addEventListener('touchstart', ({ touches: [touch] }) => {
  touched = touch?.clientX ?? 0
})
document.addEventListener('touchend', ({ changedTouches: [touch] }) => {
  const moved = (touch?.clientX ?? touched) - touched
  if (Math.abs(moved) > SWIPE) {
    move(moved < 0 ? 1 : -1)
  }
})
