/** What the first paint needs. Its text goes into the page (components/page/Head.astro), so it can use nothing else here. */
export function beforePaint(): void {
  const { classList } = document.documentElement
  let chosen: string | null
  try {
    chosen = localStorage.getItem('theme')
  } catch {
    chosen = null
  }
  classList.add('js')
  classList.toggle('dark', chosen !== 'light')
  classList.toggle('mac', /Mac|iPhone|iPod|iPad/iu.test(navigator.platform))
}
