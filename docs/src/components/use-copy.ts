import { onBeforeUnmount, ref } from 'vue'
import type { Ref } from 'vue'

export function useCopy(ms: number): { copied: Ref<boolean>; copy: (text: string) => Promise<boolean> } {
  const copied = ref(false)
  let timer: ReturnType<typeof setTimeout> | undefined
  onBeforeUnmount(() => {
    clearTimeout(timer)
  })
  async function copy(text: string): Promise<boolean> {
    try {
      await navigator.clipboard.writeText(text)
    } catch {
      return false
    }
    copied.value = true
    clearTimeout(timer)
    timer = setTimeout(() => {
      copied.value = false
    }, ms)
    return true
  }
  return { copied, copy }
}
