import { h, ref } from 'vue'
import type { FunctionalComponent } from 'vue'

export const paused = ref(false)

interface Names {
  pause?: string | undefined
  play?: string | undefined
}

export const PauseButton: FunctionalComponent<Names> = ({ pause, play }) => {
  const name = (paused.value ? play : pause) ?? ''
  const press = (): void => {
    paused.value = !paused.value
  }
  const icon = h('path', { d: paused.value ? 'M2 0l9 6-9 6z' : 'M1 0h3v12H1zM8 0h3v12H8z' })
  const svg = { viewBox: '0 0 12 12', width: 12, height: 12, fill: 'currentColor', 'aria-hidden': 'true' }
  return h('button', { type: 'button', 'data-pause': '', title: name, onClick: press }, [
    h('span', { class: 'visually-hidden' }, name),
    h('svg', svg, [icon]),
  ])
}
PauseButton.props = ['pause', 'play']
