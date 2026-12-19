// The landing page's narrow-screen menu (below 60em the nav links fold behind a Menu button):
// the button toggles it, choosing a link or pressing Escape closes it (Escape returns focus to
// the button), and widening the window past 60em closes it.
import { onBeforeUnmount, onMounted, ref } from 'vue'
import type { Ref } from 'vue'

export interface NavMenu {
  open: Ref<boolean>
  toggle: () => void
  close: () => void
}

const WIDE = '(min-width: 60.0625em)'

/** The menu state for a nav whose toggle button is `button` (a template ref). */
export function useNavMenu(button: Readonly<Ref<HTMLButtonElement | null>>): NavMenu {
  const open = ref(false)
  const close = (): void => {
    open.value = false
  }
  const toggle = (): void => {
    open.value = !open.value
  }
  const onKey = (event: KeyboardEvent): void => {
    if (event.key === 'Escape' && open.value) {
      close()
      button.value?.focus()
    }
  }
  const onWide = (event: MediaQueryListEvent): void => {
    if (event.matches) {
      close()
    }
  }
  let wide: MediaQueryList | undefined
  onMounted(() => {
    document.addEventListener('keydown', onKey)
    wide = matchMedia(WIDE)
    wide.addEventListener('change', onWide)
  })
  onBeforeUnmount(() => {
    document.removeEventListener('keydown', onKey)
    wide?.removeEventListener('change', onWide)
  })
  return { open, toggle, close }
}
