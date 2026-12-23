// Whether the visitor paused the landing page's moving parts (the first screen's pause button): the
// helix, the typed examples, the evidence sources and the herd's wandering. What a visitor starts
// themselves, such as feeding the herd, still moves. WCAG 2.2.2 asks for it; reduced motion needs no button.
import { ref } from 'vue'

export const paused = ref(false)
