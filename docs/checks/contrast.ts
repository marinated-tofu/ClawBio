// Contrast on the real pages (`npm run test:contrast`), measured from what the browser paints, so text over
// pictures, gradients and pseudo-elements is measured too, where axe-core and IBM's checker only say "needs review".
//   - Text (WCAG 2.2, 1.4.6): 7:1, and 4.5:1 when large (24px, or 18.66px bold), against the pixels behind it: the
//     page is painted once with its text made clear, and the least contrasting 1% of the pixels in a text's box decides.
//   - Focus (2.4.13): moving the focus to a link, button or field changes at least as many pixels, by 3:1 or more, as
//     a 2px ring around it holds.
// Text of disabled controls is left out, as in WCAG. There are no exceptions to add to.
//   npm run build:quick && npm run test:contrast      (A11Y_ONLY and A11Y_SHARD: see a11y-pages.ts)
/* oxlint-disable unicorn/consistent-function-scoping -- page.evaluate ships only the source of the function it is given, so its helpers stay inside */
import process from 'node:process'
import type { ElementHandle, Page } from 'playwright-core'
import { everyPage, scanPages } from './a11y-pages.ts'
import { revealAll, startAll } from './a11y-verify.ts'
import { writeReport } from './lib.ts'

const TEXT = 7
const LARGE_TEXT = 4.5
const CHANGE = 3
/** A ring's width, in px. */
const RING = 2
/** A ring may lose this much to rounded corners and to the edge of the screen. */
const RING_KEPT = 0.85
const STILL =
  '*, *::before, *::after { transition: none !important; animation: none !important; content-visibility: visible !important; }'
const CLEAR = `*, *::before, *::after {
  color: transparent !important; -webkit-text-fill-color: transparent !important; caret-color: transparent !important;
  text-shadow: none !important; text-decoration-color: transparent !important; }
  svg :is(text, tspan) { fill: transparent !important; }`

type Box = readonly [x: number, y: number, width: number, height: number]

interface Run {
  /** The element's number, by which it is found again. */
  mark: string
  selector: string
  text: string
  colour: string
  /** The outline drawn around a drawing's label, which is then its background. */
  halo: string
  opacity: number
  target: number
  /** Fixed or sticky and on the first screen: measured there, as a picture of the whole page moves it. */
  pinned: boolean
  boxes: Box[]
}

export interface Finding {
  mark: string
  selector: string
  text: string
  colour: string
  behind: string
  ratio: number
  target: number
}

/** Every piece of text in view on the page, with its colour and the boxes of its lines. */
function readText([small, large]: readonly [number, number]): Run[] {
  const describe = (el: Element): string => {
    const own = (e: Element): string => [e.localName, ...[...e.classList].slice(0, 2)].join('.')
    return [...(el.parentElement ? [own(el.parentElement)] : []), own(el)].join(' > ')
  }
  const ancestors = (el: Element): Element[] => {
    const out: Element[] = []
    for (let e: Element | null = el; e; e = e.parentElement) {
      out.push(e)
    }
    return out
  }
  const px = (length: string): number => Number(length.replace('px', ''))
  const opacityOf = (all: number[]): number => {
    let product = 1
    for (const n of all) {
      product *= n
    }
    return product
  }
  interface Around {
    e: Element
    s: CSSStyleDeclaration
  }
  /** The part of the window that no scrolling box around it cuts off: left, right, top and bottom. */
  const openTo = (around: Around[]): readonly [number, number, number, number] => {
    const clips = around
      .filter(({ e, s }) => e !== document.body && s.overflowX !== 'visible')
      .map(({ e }) => e.getBoundingClientRect())
    return [
      Math.max(...clips.map((r) => r.left), -Infinity),
      Math.min(...clips.map((r) => r.right), Infinity),
      Math.max(...clips.map((r) => r.top), -Infinity),
      Math.min(...clips.map((r) => r.bottom), Infinity),
    ]
  }
  const linesOf = (node: Node, [left, right, top, bottom]: ReturnType<typeof openTo>): Box[] => {
    const range = document.createRange()
    range.selectNodeContents(node)
    return [...range.getClientRects()].flatMap((r): Box[] => {
      // A pixel off each side, which may show a neighbour's edge
      const x = Math.max(r.left, left) + 1
      const y = Math.max(r.top, top)
      const width = Math.min(r.right, right) - 1 - x
      const height = Math.min(r.bottom, bottom) - y
      return width >= 1 && height > 4 ? [[x + scrollX, y + scrollY, width, height]] : []
    })
  }
  const targetFor = (s: CSSStyleDeclaration): number => {
    const size = px(s.fontSize)
    return size >= 24 || (size >= 18.66 && Number(s.fontWeight) >= 700) ? large : small
  }
  const inks = (el: Element, s: CSSStyleDeclaration): { colour: string; halo: string } => {
    if (el.closest('svg') === null) {
      return { colour: s.color, halo: '' }
    }
    const outlined = [s.stroke !== 'none', s.paintOrder.startsWith('stroke'), px(s.strokeWidth) >= 3]
    return { colour: s.fill, halo: outlined.includes(false) ? '' : s.stroke }
  }
  const isPinned = (around: Around[], boxes: Box[]): boolean =>
    around.some(({ s }) => ['fixed', 'sticky'].includes(s.position)) &&
    boxes.every(([, y, , height]) => y + height <= innerHeight)
  const SKIP = 'script, style, noscript, template, :disabled, [aria-disabled="true"]'
  const isShown = (el: Element): boolean =>
    el.closest(SKIP) === null && el.checkVisibility({ visibilityProperty: true, opacityProperty: true })
  const read = (node: Node, el: HTMLElement): Run[] => {
    const style = getComputedStyle(el)
    const around = ancestors(el).map((e) => ({ e, s: getComputedStyle(e) }))
    const boxes = linesOf(node, openTo(around))
    if (boxes.length === 0 || around.some(({ s }) => s.clipPath.startsWith('inset(50%'))) {
      return []
    }
    el.dataset['contrast'] ??= String(document.querySelectorAll('[data-contrast]').length)
    return [
      {
        mark: el.dataset['contrast'],
        selector: describe(el),
        text: String(node.textContent).trim().slice(0, 40),
        ...inks(el, style),
        opacity: opacityOf(around.map(({ s }) => Number(s.opacity))),
        target: targetFor(style),
        pinned: isPinned(around, boxes),
        boxes,
      },
    ]
  }
  // What an open menu or dialog covers is out of use.
  const modal = document.querySelector('dialog:modal') ?? document.body
  const walker = document.createTreeWalker(modal, NodeFilter.SHOW_TEXT)
  const nodes: Node[] = []
  while (walker.nextNode()) {
    if (!walker.currentNode.parentElement?.closest('[inert]')) {
      nodes.push(walker.currentNode)
    }
  }
  return nodes
    .filter((node) => node.textContent?.trim() !== '')
    .flatMap((node) => (node.parentElement && isShown(node.parentElement) ? read(node, node.parentElement) : []))
}

/** Compares each text's colour with the pixels in its boxes; returns those below their target. */
async function compare([whole, first, runs]: readonly [string, string, Run[]]): Promise<Finding[]> {
  const load = async (png: string): Promise<OffscreenCanvasRenderingContext2D> => {
    const image = new Image()
    image.src = `data:image/png;base64,${png}`
    await image.decode()
    const context = new OffscreenCanvas(image.width, image.height).getContext('2d', { willReadFrequently: true })
    if (!context) {
      throw new Error('no canvas')
    }
    context.drawImage(image, 0, 0)
    return context
  }
  const swatch = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true })
  const rgba = (colour: string): number[] => {
    swatch?.clearRect(0, 0, 1, 1)
    if (swatch) {
      swatch.fillStyle = colour
      swatch.fillRect(0, 0, 1, 1)
    }
    return [...(swatch?.getImageData(0, 0, 1, 1).data ?? [])]
  }
  const linear = (v: number): number => (v <= 10.31 ? v / 3294.6 : ((v / 255 + 0.055) / 1.055) ** 2.4)
  const luminance = ([r = 0, g = 0, b = 0]: readonly number[]): number =>
    0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)
  const hex = (c: readonly number[]): string =>
    `#${c
      .slice(0, 3)
      .map((v) => Math.round(v).toString(16).padStart(2, '0'))
      .join('')}`
  const pictures = { whole: await load(whole), first: await load(first) }
  const count = (data: Uint8ClampedArray, counts: Map<string, number>): void => {
    for (let i = 0; i < data.length; i += 4) {
      if (data[i + 3] === 255) {
        const key = data.slice(i, i + 3).join(',')
        counts.set(key, (counts.get(key) ?? 0) + 1)
      }
    }
  }
  const sum = (all: Iterable<number>): number => {
    let total = 0
    for (const n of all) {
      total += n
    }
    return total
  }
  /** The colours behind a text and how many pixels each has. */
  const behind = (run: Run): Map<string, number> => {
    const counts = new Map<string, number>()
    if (run.halo !== '') {
      return counts.set(rgba(run.halo).slice(0, 3).join(','), 1)
    }
    const picture = run.pinned ? pictures.first : pictures.whole
    for (const [x, y, width, height] of run.boxes) {
      // The line's own height, without the room above and below its letters
      const top = Math.round(y + height * 0.12)
      const { data } = picture.getImageData(
        Math.round(x),
        top,
        Math.max(1, Math.round(width)),
        Math.max(1, Math.round(height * 0.76)),
      )
      count(data, counts)
    }
    return counts
  }
  return runs.flatMap((run) => {
    const ink = rgba(run.colour)
    const alpha = ((ink[3] ?? 255) / 255) * run.opacity
    const counts = behind(run)
    const total = sum(counts.values())
    const ratios = [...counts]
      .map(([key, pixels]) => {
        const ground = key.split(',').map(Number)
        const a = luminance(ground.map((v, i) => (ink[i] ?? 0) * alpha + v * (1 - alpha)))
        const b = luminance(ground)
        return { ground, pixels, ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) }
      })
      .toSorted((a, b) => a.ratio - b.ratio)
    let seen = 0
    const worst = ratios.find((r) => {
      seen += r.pixels
      return seen >= total * 0.01
    })
    return worst && worst.ratio < run.target
      ? [
          {
            mark: run.mark,
            selector: run.selector,
            text: run.text,
            colour: hex(ink),
            behind: hex(worst.ground),
            ratio: worst.ratio,
            target: run.target,
          },
        ]
      : []
  })
}

/** Takes a style the measurement put on the page off again. */
async function drop(tag: ElementHandle): Promise<void> {
  await tag.evaluate((el) => {
    if (el instanceof Element) {
      el.remove()
    }
  })
}

/**
 * A finding, measured again with its text scrolled into view. A picture of the whole page is taken in a
 * window as tall as the page, where a box sized by the window, or held to its edge, may cover other text.
 */
async function inView(page: Page, finding: Finding): Promise<Finding[]> {
  const { mark, text } = finding
  await page.evaluate((n) => {
    document.querySelector(`[data-contrast="${n}"]`)?.scrollIntoView({ block: 'center', behavior: 'instant' })
  }, mark)
  const runs = await page.evaluate(readText, [TEXT, LARGE_TEXT] as const)
  const again = runs.filter((r) => r.mark === mark && r.text === text)
  const at = await page.evaluate(() => [scrollX, scrollY, innerHeight] as const)
  for (const run of again) {
    run.pinned = true
    run.boxes = run.boxes.map(([x, y, w, h]) => [x - at[0], y - at[1], w, h])
  }
  if (again.length === 0 || again.some((r) => r.boxes.some(([, y, , h]) => y < 0 || y + h > at[2]))) {
    // Not all of it fits on the screen: the first measurement stands
    return [finding]
  }
  const clear = await page.addStyleTag({ content: CLEAR })
  const shot = await page.screenshot()
  await drop(clear)
  const png = shot.toString('base64')
  return page.evaluate(compare, [png, png, again] as const)
}

/** Text on the page, as it is now, that has less contrast than WCAG 2.2 asks at level AAA. */
export async function textContrast(page: Page): Promise<Finding[]> {
  const still = await page.addStyleTag({ content: STILL })
  await page.evaluate(() => {
    scrollTo(0, 0)
  })
  await page.waitForTimeout(100)
  const runs = await page.evaluate(readText, [TEXT, LARGE_TEXT] as const)
  const clear = await page.addStyleTag({ content: CLEAR })
  const first = await page.screenshot()
  const whole = await page.screenshot({ fullPage: true })
  const low = await page.evaluate(compare, [whole.toString('base64'), first.toString('base64'), runs] as const)
  await drop(clear)
  const findings: Finding[] = []
  for (const f of low) {
    findings.push(...(await inView(page, f)))
  }
  await drop(still)
  return findings
}

/** A finding in words: "Read more" #777777 on #ffffff is 4.48:1 < 7:1 */
export const contrastWords = (f: Finding): string =>
  `"${f.text}" ${f.colour} on ${f.behind} is ${f.ratio.toFixed(2)}:1 < ${String(f.target)}:1`

/** Pixels that differ between two pictures of the same size by CHANGE:1 or more. */
async function changed([before, after, ratio]: readonly [string, string, number]): Promise<number> {
  const read = async (png: string): Promise<Uint8ClampedArray> => {
    const image = new Image()
    image.src = `data:image/png;base64,${png}`
    await image.decode()
    const context = new OffscreenCanvas(image.width, image.height).getContext('2d')
    context?.drawImage(image, 0, 0)
    return context?.getImageData(0, 0, image.width, image.height).data ?? new Uint8ClampedArray()
  }
  const [a, b] = [await read(before), await read(after)]
  const linear = (v = 0): number => (v <= 10.31 ? v / 3294.6 : ((v / 255 + 0.055) / 1.055) ** 2.4)
  const luminance = (d: Uint8ClampedArray, i: number): number =>
    0.2126 * linear(d[i]) + 0.7152 * linear(d[i + 1]) + 0.0722 * linear(d[i + 2])
  let count = 0
  for (let i = 0; i < a.length; i += 4) {
    const [x, y] = [luminance(a, i), luminance(b, i)]
    if ((Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05) >= ratio) {
      count += 1
    }
  }
  return count
}

/** Where the element marked with an id is, and how long its edges in view are; null when it is too small to see. */
async function edgesOf(
  page: Page,
  id: string,
): Promise<Record<'x' | 'y' | 'width' | 'height' | 'edges', number> | null> {
  const box = await page.evaluate(async (n) => {
    const release = (): void => {
      if (document.activeElement instanceof HTMLElement || document.activeElement instanceof SVGElement) {
        document.activeElement.blur()
      }
    }
    const inWindow = (from: number, to: number, end: number): number =>
      Math.max(0, Math.min(to, end) - Math.max(from, 0))
    const shared = (a: DOMRect | undefined, b: DOMRect): number =>
      a ? Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) : 0
    // Of each line, for a link that wraps, less what the screen or a box cuts off
    const edges = (line: DOMRect, i: number, lines: DOMRect[]): number => {
      const sides = [line.left >= 0, line.right <= innerWidth].filter(Boolean).length
      const ends = [line.top >= 0, line.bottom <= innerHeight].filter(Boolean).length
      const across = inWindow(line.left, line.right, innerWidth) * ends
      const down = inWindow(line.top, line.bottom, innerHeight) * sides
      // Where two lines of a link touch, the ring has no edge
      return across + down - 2 * shared(lines[i - 1], line)
    }
    const el = document.querySelector(`[data-focus-kind="${n}"]`)
    if (!el) {
      return null
    }
    const settle = async (block: ScrollLogicalPosition): Promise<DOMRect> => {
      el.scrollIntoView({ block })
      await new Promise((resolve) => {
        requestAnimationFrame(resolve)
      })
      return el.getBoundingClientRect()
    }
    // What stays beside the text is measured at the top of the page: further down, "On this page" scrolls
    // its list after the page, which takes the parts above it out of view.
    scrollTo(0, 0)
    await settle('nearest')
    const { top, bottom } = await settle('nearest')
    if (top < 100 || bottom > innerHeight - 10) {
      await settle('center')
      await settle('center')
    }
    release()
    const { x, y, width, height } = el.getBoundingClientRect()
    let total = 0
    for (const length of [...el.getClientRects()].map((line, i, lines) => edges(line, i, lines))) {
      total += length
    }
    return { x, y, width, height, edges: total }
  }, id)
  return box && Math.min(box.width, box.height) >= 4 ? box : null
}

type Clip = Record<'x' | 'y' | 'width' | 'height', number>

/** The part of the window around a box, with room for a ring; null when it is out of the window. */
async function roomAround(page: Page, box: Clip): Promise<Clip | null> {
  const [right, bottom] = await page.evaluate(() => [innerWidth, innerHeight] as const)
  const x = Math.max(0, Math.floor(box.x) - 10)
  const y = Math.max(0, Math.floor(box.y) - 10)
  const width = Math.min(right, Math.ceil(box.x + box.width) + 10) - x
  const height = Math.min(bottom, Math.ceil(box.y + box.height) + 10) - y
  return Math.min(width, height) < 5 ? null : { x, y, width, height }
}

/** What the focus changes around the element marked with an id; null when it takes no focus or is out of view. */
async function focusChange(page: Page, id: string): Promise<{ pixels: number; needed: number } | null> {
  const box = await edgesOf(page, id)
  const clip = box && (await roomAround(page, box))
  if (!clip) {
    return null
  }
  const before = await page.screenshot({ clip })
  const focused = await page.evaluate((n) => {
    const el = document.querySelector<HTMLElement>(`[data-focus-kind="${n}"]`)
    el?.focus({ preventScroll: true, focusVisible: true })
    return document.activeElement === el
  }, id)
  if (!focused) {
    return null
  }
  const after = await page.screenshot({ clip })
  const pixels = await page.evaluate(changed, [before.toString('base64'), after.toString('base64'), CHANGE] as const)
  return { pixels, needed: Math.round(RING * box.edges * RING_KEPT) }
}

/** Links, buttons and fields, one of each kind, whose focus shows less than WCAG 2.2 asks at level AAA (2.4.13). */
export async function focusContrast(page: Page): Promise<{ selector: string; pixels: number; needed: number }[]> {
  const still = await page.addStyleTag({ content: STILL })
  const kinds = await page.evaluate(() => {
    const seen = new Set<string>()
    const own = (e: Element | null): string => (e ? [e.localName, ...e.classList].join('.') : '')
    const takesFocus = (el: Element): boolean =>
      !el.matches(':disabled') && el.checkVisibility({ visibilityProperty: true, opacityProperty: true })
    const all = document.querySelectorAll<HTMLElement>(
      ':is(a[href], button, input, select, textarea, summary, [tabindex="0"])',
    )
    return [...all].flatMap((el, i) => {
      const kind = `${own(el.parentElement)} > ${own(el)}`
      if (seen.has(kind) || !takesFocus(el)) {
        return []
      }
      seen.add(kind)
      el.dataset['focusKind'] = String(i)
      return [{ kind, id: String(i) }]
    })
  })
  const out: { selector: string; pixels: number; needed: number }[] = []
  for (const { kind, id } of kinds) {
    // One at a time: only one element of a page holds the focus
    const seen = await focusChange(page, id)
    if (seen && seen.pixels < seen.needed) {
      out.push({ selector: kind, ...seen })
    }
  }
  await drop(still)
  await page.evaluate(() => {
    // The last ring would lie over the text beside it.
    ;(document.activeElement as HTMLElement | null)?.blur()
  })
  return out
}

if (process.argv[1] === import.meta.filename) {
  const pages = everyPage()
  const problems: string[] = []
  await scanPages(
    pages,
    async (page, path, view) => {
      await startAll(page)
      for (const f of await focusContrast(page)) {
        problems.push(
          `${path} ${view.name}: focus on ${f.selector} changes ${String(f.pixels)} px < ${String(f.needed)} px`,
        )
      }
      // Every slide of a deck, every step of a video and what else the page keeps for later
      await revealAll(page)
      for (const f of await textContrast(page)) {
        problems.push(`${path} ${view.name}: ${f.selector} ${contrastWords(f)}`)
      }
    },
    (path, view, message) => {
      problems.push(`${path} ${view.name}: ${message}`)
    },
  )
  const file = writeReport('contrast.json', { pages, problems })
  console.log(
    `contrast: ${String(pages.length)} pages, light and dark, phone and desktop: ${String(problems.length)} problems. Report: ${file}`,
  )
  for (const p of problems) {
    console.log(`  ${p}`)
  }
  process.exit(problems.length > 0 ? 1 : 0)
}
