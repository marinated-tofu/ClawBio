// Whether the visitor paused a page's moving parts (the pause button on the landing, Events and
// community pages): the helix, the typed examples, the evidence sources, the hopping dinosaurs and the
// herd's wandering. What a visitor starts
// themselves, such as feeding the herd, still moves. WCAG 2.2.2 asks for it; reduced motion needs no button.
import { h, ref } from 'vue'
import type { FunctionalComponent } from 'vue'

export const paused = ref(false)

interface Names {
  pause?: string | undefined
  play?: string | undefined
}

/** The pause button, given its two names: it says what a press does, as its text (read out) and its tooltip. */
export const PauseButton: FunctionalComponent<Names> = ({ pause, play }) => {
  const name = (paused.value ? play : pause) ?? ''
  const press = (): void => {
    paused.value = !paused.value
  }
  // Two bars, or a triangle while paused
  const icon = h('path', { d: paused.value ? 'M2 0l9 6-9 6z' : 'M1 0h3v12H1zM8 0h3v12H8z' })
  const svg = { viewBox: '0 0 12 12', width: 12, height: 12, fill: 'currentColor', 'aria-hidden': 'true' }
  return h('button', { type: 'button', 'data-pause': '', title: name, onClick: press }, [
    h('span', { class: 'visually-hidden' }, name),
    h('svg', svg, [icon]),
  ])
}
PauseButton.props = ['pause', 'play']
