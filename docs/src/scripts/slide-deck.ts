import { start } from './dom.ts'

// The workshop slide decks (components/deck/SlideDeck.astro): one slide at a time, moved by the Prev and Next
// buttons, the arrow keys and Space, Home and End, or a swipe.

/** A swipe moves a slide when the finger travels further than this, in CSS pixels. */
const SWIPE = 50

/** A key the browser or a control acts on itself: a shortcut (Alt+Left goes back), any in the search or the menu, or Space on a button. */
const isTaken = ({ altKey, ctrlKey, metaKey, key, target }: KeyboardEvent): boolean =>
  altKey ||
  ctrlKey ||
  metaKey ||
  (target instanceof Element && target.closest(key === ' ' ? 'button, dialog' : 'dialog') !== null)

function playDeck(): void {
  const slides = [...document.querySelectorAll('.cb-deck .slide')]
  const [previous, next] = document.querySelectorAll<HTMLButtonElement>('.cb-deck .controls button')
  const last = slides.length - 1
  let at = 0

  function show(slide: number): void {
    at = Math.max(0, Math.min(last, slide))
    for (const [i, each] of slides.entries()) {
      each.classList.toggle('active', i === at)
    }
    const [place, share] = [`${String(at + 1)} / ${String(slides.length)}`, ((at + 1) / slides.length) * 100]
    document.querySelector('.cb-deck .counter')?.replaceChildren(place)
    document.querySelector('.cb-deck .progress rect')?.setAttribute('width', `${String(share)}%`)
    previous?.toggleAttribute('disabled', at === 0)
    next?.toggleAttribute('disabled', at === last)
  }

  previous?.addEventListener('click', () => {
    show(at - 1)
  })
  next?.addEventListener('click', () => {
    show(at + 1)
  })
  document.addEventListener('keydown', (event) => {
    const to = { ArrowRight: at + 1, ' ': at + 1, ArrowLeft: at - 1, Home: 0, End: last }[event.key]
    if (to !== undefined && !isTaken(event)) {
      event.preventDefault()
      show(to)
    }
  })
  let touched = 0
  document.addEventListener('touchstart', ({ touches: [touch] }) => {
    touched = touch?.clientX ?? 0
  })
  document.addEventListener('touchend', ({ changedTouches: [touch] }) => {
    const moved = (touch?.clientX ?? touched) - touched
    if (Math.abs(moved) > SWIPE) {
      show(moved < 0 ? at + 1 : at - 1)
    }
  })
}

start(playDeck)
