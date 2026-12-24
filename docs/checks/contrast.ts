// Contrast on the real pages (`npm run test:contrast`), measured from what the browser paints, so text over
// pictures, gradients and pseudo-elements is measured too, where axe-core and IBM's checker only say "needs review".
//   - Text (WCAG 2.2, 1.4.6): 7:1, and 4.5:1 when large (24px, or 18.66px bold), against the pixels behind it: the
//     page is painted once with its text made clear, and the least contrasting 1% of the pixels in a text's box decides.
//   - Focus (2.4.13): moving the focus to a link, button or field changes at least as many pixels, by 3:1 or more, as
//     a 2px ring around it holds.
// Text of disabled controls is left out, as in WCAG. There are no exceptions to add to.
//   npm run build:quick && npm run test:contrast      (CONTRAST_SKILLS=n changes the sample of skill pages, default 12)
/* oxlint-disable unicorn/consistent-function-scoping -- page.evaluate ships only the source of the function it is given, so its helpers stay inside */
import process from 'node:process'
import { chromium } from 'playwright-core'
import type { Page } from 'playwright-core'
import { homePages, launchOptions, localOnly, pageSets, sample, serve, writeReport } from './lib.ts'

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
  const read = (node: Node): Run[] => {
    const el = node.parentElement
    const text = node.textContent?.trim() ?? ''
    if (
      !el ||
      text === '' ||
      el.closest('script, style, noscript, template, :disabled, [aria-disabled="true"]') ||
      !el.checkVisibility({ visibilityProperty: true, opacityProperty: true })
    ) {
      return []
    }
    const style = getComputedStyle(el)
    const around = ancestors(el).map((e) => ({ e, s: getComputedStyle(e) }))
    // What a scrolling box around it cuts off is not in view
    const clips = around
      .filter(({ e, s }) => e !== document.body && s.overflowX !== 'visible')
      .map(({ e }) => e.getBoundingClientRect())
    const [left, right, top, bottom] = [
      Math.max(...clips.map((r) => r.left), -Infinity),
      Math.min(...clips.map((r) => r.right), Infinity),
      Math.max(...clips.map((r) => r.top), -Infinity),
      Math.min(...clips.map((r) => r.bottom), Infinity),
    ]
    const range = document.createRange()
    range.selectNodeContents(node)
    const boxes = [...range.getClientRects()].flatMap((r): Box[] => {
      // A pixel off each side, which may show a neighbour's edge
      const x = Math.max(r.left, left) + 1
      const y = Math.max(r.top, top)
      const width = Math.min(r.right, right) - 1 - x
      const height = Math.min(r.bottom, bottom) - y
      return width >= 1 && height > 4 ? [[x + scrollX, y + scrollY, width, height]] : []
    })
    if (boxes.length === 0 || around.some(({ s }) => s.clipPath.startsWith('inset(50%'))) {
      return []
    }
    const size = px(style.fontSize)
    const isLarge = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700)
    const drawn = el.closest('svg') !== null
    const outlined =
      drawn && style.stroke !== 'none' && style.paintOrder.startsWith('stroke') && px(style.strokeWidth) >= 3
    return [
      {
        selector: describe(el),
        text: text.slice(0, 40),
        colour: drawn ? style.fill : style.color,
        halo: outlined ? style.stroke : '',
        opacity: opacityOf(around.map(({ s }) => Number(s.opacity))),
        target: isLarge ? large : small,
        pinned:
          around.some(({ s }) => s.position === 'fixed' || s.position === 'sticky') &&
          boxes.every(([, y, , height]) => y + height <= innerHeight),
        boxes,
      },
    ]
  }
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  const nodes: Node[] = []
  while (walker.nextNode()) {
    nodes.push(walker.currentNode)
  }
  return nodes.flatMap((node) => read(node))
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
      for (let i = 0; i < data.length; i += 4) {
        if (data[i + 3] === 255) {
          const key = `${String(data[i])},${String(data[i + 1])},${String(data[i + 2])}`
          counts.set(key, (counts.get(key) ?? 0) + 1)
        }
      }
    }
    return counts
  }
  return runs.flatMap((run) => {
    const ink = rgba(run.colour)
    const alpha = ((ink[3] ?? 255) / 255) * run.opacity
    const counts = behind(run)
    let total = 0
    for (const count of counts.values()) {
      total += count
    }
    const ratios = [...counts]
      .map(([key, count]) => {
        const ground = key.split(',').map(Number)
        const a = luminance(ground.map((v, i) => (ink[i] ?? 0) * alpha + v * (1 - alpha)))
        const b = luminance(ground)
        return { ground, count, ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) }
      })
      .toSorted((a, b) => a.ratio - b.ratio)
    let seen = 0
    const worst = ratios.find((r) => {
      seen += r.count
      return seen >= total * 0.01
    })
    return worst && worst.ratio < run.target
      ? [
          {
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
  const findings = await page.evaluate(compare, [whole.toString('base64'), first.toString('base64'), runs] as const)
  for (const tag of [clear, still]) {
    await tag.evaluate((el) => {
      if (el instanceof Element) {
        el.remove()
      }
    })
  }
  return findings
}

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

/** What the focus changes around the element marked with an id; null when it takes no focus or is out of view. */
async function focusChange(page: Page, id: string): Promise<{ pixels: number; needed: number } | null> {
  const box = await page.evaluate((n) => {
    const el = document.querySelector<HTMLElement>(`[data-focus-kind="${n}"]`)
    const field = el?.matches('.vp-code-group input') === true ? el.nextElementSibling : el
    el?.scrollIntoView({ block: 'center' })
    if (document.activeElement instanceof HTMLElement) {
      document.activeElement.blur()
    }
    const r = field?.getBoundingClientRect()
    if (!field || !r) {
      return null
    }
    // The length of its edges in view: of each line, for a link that wraps, less what the screen or a box cuts off.
    const lines = [...field.getClientRects()]
    let edges = 0
    for (const [i, line] of lines.entries()) {
      const across = Math.max(0, Math.min(line.right, innerWidth) - Math.max(line.left, 0))
      const down = Math.max(0, Math.min(line.bottom, innerHeight) - Math.max(line.top, 0))
      const sides = [line.left >= 0, line.right <= innerWidth].filter(Boolean).length
      const ends = [line.top >= 0, line.bottom <= innerHeight].filter(Boolean).length
      // Where two lines of a link touch, the ring has no edge
      const above = lines[i - 1]
      const shared = above ? Math.max(0, Math.min(above.right, line.right) - Math.max(above.left, line.left)) : 0
      edges += across * ends + down * sides - 2 * shared
    }
    return { x: r.x, y: r.y, width: r.width, height: r.height, edges }
  }, id)
  const size = page.viewportSize()
  if (!box || !size || box.width < 4 || box.height < 4) {
    return null
  }
  const x = Math.max(0, Math.floor(box.x) - 10)
  const y = Math.max(0, Math.floor(box.y) - 10)
  const clip = {
    x,
    y,
    width: Math.min(size.width, Math.ceil(box.x + box.width) + 10) - x,
    height: Math.min(size.height, Math.ceil(box.y + box.height) + 10) - y,
  }
  if (clip.width < 5 || clip.height < 5) {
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
    const all = document.querySelectorAll('a[href], button, input, select, textarea, summary, [tabindex="0"]')
    return [...all].flatMap((el, i) => {
      const own = (e: Element | null): string => (e ? [e.localName, ...e.classList].join('.') : '')
      const kind = `${own(el.parentElement)} > ${own(el)}`
      if (
        seen.has(kind) ||
        el.matches(':disabled') ||
        !el.checkVisibility({ visibilityProperty: true, opacityProperty: true })
      ) {
        return []
      }
      seen.add(kind)
      if (el instanceof HTMLElement || el instanceof SVGElement) {
        el.dataset['focusKind'] = String(i)
      }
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
  await still.evaluate((el) => {
    if (el instanceof Element) {
      el.remove()
    }
  })
  return out
}

if (process.argv[1] === import.meta.filename) {
  const { handWritten, skills } = pageSets()
  const pages = [...handWritten, ...homePages(), ...sample(skills, Number(process.env['CONTRAST_SKILLS'] ?? 12))]
  const { origin, server } = await serve()
  const browser = await chromium.launch(launchOptions())
  const problems: string[] = []
  // Eight browser windows side by side: each width and scheme, with half of the pages each.
  const combos = [390, 1280].flatMap((width) =>
    (['light', 'dark'] as const).flatMap((scheme) => [0, 1].map((half) => ({ width, scheme, half }))),
  )
  try {
    await Promise.all(
      combos.map(async ({ width, scheme, half }) => {
        const context = await browser.newContext({
          viewport: { width, height: 900 },
          reducedMotion: 'reduce',
          colorScheme: scheme,
        })
        await context.addInitScript((s) => {
          localStorage.setItem('vitepress-theme-appearance', s)
        }, scheme)
        await localOnly(context, origin)
        const page = await context.newPage()
        for (const path of pages.filter((_, i) => i % 2 === half)) {
          await page.goto(origin + path, { waitUntil: 'load' })
          await page.evaluate(async () => {
            await document.fonts.ready
          })
          await page.waitForTimeout(300)
          const where = `${path} ${String(width)}px ${scheme}`
          for (const f of await textContrast(page)) {
            problems.push(
              `${where}: ${f.selector} "${f.text}" ${f.colour} on ${f.behind} is ${f.ratio.toFixed(2)}:1 < ${String(f.target)}:1`,
            )
          }
          if (width === 1280) {
            for (const f of await focusContrast(page)) {
              problems.push(`${where}: focus on ${f.selector} changes ${String(f.pixels)} px < ${String(f.needed)} px`)
            }
          }
        }
        await context.close()
      }),
    )
  } finally {
    await browser.close()
    server.close()
  }
  const file = writeReport('contrast.json', { pages, problems })
  console.log(
    `contrast: ${String(pages.length)} pages, light and dark, phone and desktop: ${String(problems.length)} problems. Report: ${file}`,
  )
  for (const p of problems) {
    console.log(`  ${p}`)
  }
  process.exit(problems.length > 0 ? 1 : 0)
}
