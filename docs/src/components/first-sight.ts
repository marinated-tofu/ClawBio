import { onBeforeUnmount, onMounted } from 'vue'
import type { Ref } from 'vue'

/** Runs once, when an element of a component comes on the screen, or a part of it (`threshold`, 0 to 1). */
export function onFirstSight(element: Readonly<Ref<Element | null>>, run: () => void, threshold = 0): void {
  let seen: IntersectionObserver | undefined
  onMounted(() => {
    seen = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          seen?.disconnect()
          run()
        }
      },
      { threshold },
    )
    if (element.value) {
      seen.observe(element.value)
    }
  })
  onBeforeUnmount(() => {
    seen?.disconnect()
  })
}
