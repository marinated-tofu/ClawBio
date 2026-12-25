// Answers the questions the accessibility checkers ask. IBM Equal Access and axe-core report some
// things as "check this yourself": is the focus ring visible, can the video be used from the keyboard?
// Nothing is waived: each such question is either gone from the page's markup or answered here, by a
// test of that very element. A question with no test here, or whose test fails, fails the run
// (checks/a11y.ts, checks/a11y-visual.ts).
/* oxlint-disable unicorn/consistent-function-scoping -- page.evaluate ships only the source of the function it is given, so its helpers stay inside */
import type { ElementHandle, Page } from 'playwright-core'

/** Asks one rule's question of one element: '' when the page is right, else what is wrong. */
export type Answer = (el: Element) => string | Promise<string>

declare global {
  var a11yAnswers: Record<string, Answer>
}

/** Starts every live part, which gets its script when it comes near the screen. */
export async function startAll(page: Page): Promise<void> {
  await page.evaluate(async () => {
    for (const part of document.querySelectorAll('astro-island[ssr]')) {
      while (part.hasAttribute('ssr') && part.firstElementChild?.checkVisibility() === true) {
        part.firstElementChild.scrollIntoView()
        await new Promise((resolve) => {
          setTimeout(resolve, 20)
        })
      }
    }
    scrollTo(0, 0)
  })
}

/** Show what a page keeps for later, so it is scanned too: closed details, a code group's other versions, a video's other steps, a deck's other slides, and what is off screen. */
export async function revealAll(page: Page): Promise<void> {
  // The language's name in a tutorial video's steps is hidden, as its copy button is in that corner: here it gets its own line.
  await page.addStyleTag({
    content: `* { content-visibility: visible !important }
      .vp-code-group .blocks > div[class*='language-'], .step-video .steps ol > li, .install .line p, .lang, .VPFooter, .replay,
      #skill-empty, [data-nosnippet], #skill-graph-full, button.copy .word,
      [data-pause], .VPDocAsideOutline { display: block !important; visibility: visible !important }
      .vp-code-group .blocks > div[class*='language-'] { position: relative !important }
      /* the room the box keeps for its wide copy button, here in each of its versions */
      .cb-editor .vp-code-group:has(+ p) .blocks > div[class*='language-'] { padding-bottom: 64px !important }
      #skill-graph-full, .step-video .steps .lang { position: static !important }
      .step-video .steps ol > li { grid-area: auto !important; visibility: visible !important }
      :root:has(.cb-deck), :root:has(.cb-deck) :is(body, #app, .vp-raw, .cb-deck, .deck, div:has(> .cb-deck, > div > .cb-deck))
      { height: auto !important; overflow: visible !important }
      @media (width >= 60rem) { .VPSocialLinks { display: flex !important } }
      .cb-deck .slide { position: static !important; opacity: 1 !important; visibility: visible !important }`,
  })
  await page.evaluate(() => {
    for (const details of document.querySelectorAll('details')) {
      details.open = true
    }
    // The theme hides these with a rule in a layer, which no style above can undo.
    for (const el of document.querySelectorAll<HTMLElement>('[data-nosnippet][hidden], [role="tabpanel"][hidden]')) {
      el.hidden = false
    }
  })
  await startAll(page)
  // What scrolled and now fits leaves the tab order (site/client/scrollers.ts) when the page is drawn again.
  await page.waitForTimeout(200)
}

/** Puts the answers on the page, as globalThis.a11yAnswers, by IBM rule. */
export async function installAnswers(page: Page): Promise<void> {
  await page.evaluate(() => {
    const focus = (el: Element): void => {
      ;(el as HTMLElement).focus({ focusVisible: true })
    }
    // What does not take focus is no stop for the Tab key, so there is nothing to see; it must be there, though.
    const notReached = (el: Element): string => (el.isConnected ? '' : 'left the page before it was tested')
    const nextFrame = async (): Promise<void> => {
      await new Promise<void>((resolve) => {
        requestAnimationFrame(() => {
          resolve()
        })
      })
    }
    const onScreen = (r: DOMRect): boolean =>
      [r.width, r.height, r.bottom, r.right, innerHeight - r.top, innerWidth - r.left].every((n) => n > 0)

    const inPx = (length: string): number => Number(length.replace(/px$/u, ''))

    // WCAG 2.4.7: the focused element (or the label drawn in its place) has an outline of 2 px or more.
    const ring: Answer = (el) => {
      focus(el)
      if (document.activeElement !== el) {
        return notReached(el)
      }
      const ringed = [el, el.nextElementSibling, el.closest('label')].some((x) => {
        const s = x ? getComputedStyle(x) : null
        return s !== null && s.outlineStyle !== 'none' && inPx(s.outlineWidth) >= 2
      })
      return ringed ? '' : 'has no focus ring of 2 px or more'
    }

    const partOf = (hit: Element, el: Element): boolean =>
      el.contains(hit) || hit.contains(el) || hit.closest('label')?.control === el

    // WCAG 2.4.11 and 2.4.12: nothing covers the focused element's middle or its edges.
    const uncovered: Answer = async (el) => {
      focus(el)
      // A menu closes when the focus leaves it.
      await Promise.all(
        document.getAnimations().map(async (animation) => {
          await animation.finished
        }),
      )
      if (document.activeElement !== el) {
        return notReached(el)
      }
      const boxes = [...el.getClientRects()].filter((r) => r.width > 4 && r.height > 4)
      const points = boxes.flatMap((r) => [
        [r.left + r.width / 2, r.top + r.height / 2],
        [r.left + 2, r.top + r.height / 2],
        [r.right - 2, r.top + r.height / 2],
        [r.left + r.width / 2, r.top + 2],
        [r.left + r.width / 2, r.bottom - 2],
      ])
      const inView = points.filter(([x = -1, y = -1]) => x >= 0 && y >= 0 && x < innerWidth && y < innerHeight)
      if (inView.length === 0) {
        return 'is not on screen when it has focus'
      }
      const covering = inView
        .map(([x = 0, y = 0]) => document.elementFromPoint(x, y))
        .find((hit) => hit !== null && !partOf(hit, el))
      return covering ? `is covered by ${covering.localName}.${covering.className} when it has focus` : ''
    }

    const shown: Answer = (el) => {
      focus(el)
      if (document.activeElement !== el) {
        return notReached(el)
      }
      return onScreen(el.getBoundingClientRect()) ? '' : 'is not visible when it has focus'
    }

    // WCAG 2.1.1: the browser's own controls, or a button beside the video that plays or pauses it.
    const playButtons = (el: Element): HTMLButtonElement[] =>
      [...(el.closest('section')?.querySelectorAll('button') ?? [])].filter(
        (b) => b.tabIndex >= 0 && /^(?:play|pause)$/iu.test(b.textContent.trim()),
      )
    const playable: Answer = async (el) => {
      if ((el as HTMLVideoElement).controls) {
        return ''
      }
      const own = Object.getOwnPropertyDescriptors(HTMLMediaElement.prototype)
      const calls: string[] = []
      HTMLMediaElement.prototype.play = async () => {
        calls.push('play')
        await Promise.resolve()
      }
      HTMLMediaElement.prototype.pause = () => {
        calls.push('pause')
      }
      for (const b of playButtons(el)) {
        b.click()
        await nextFrame()
      }
      Object.defineProperties(HTMLMediaElement.prototype, { play: own.play, pause: own.pause })
      return calls.length > 0 ? '' : 'has no controls and no button that plays or pauses it'
    }

    // WAI-ARIA: the arrow keys move through tabs and radio buttons. The browser does it for radio buttons of one name.
    const radios: Answer = (el) => {
      const names = new Set([...el.querySelectorAll<HTMLInputElement>('input[type="radio"]')].map((r) => r.name))
      return names.size === 1 && !names.has('')
        ? ''
        : 'has no native radio buttons of one name, which the arrow keys need'
    }
    const tabs: Answer = async (el) => {
      const all = [...el.querySelectorAll<HTMLElement>('[role="tab"]')]
      const start = all.find((t) => t.ariaSelected === 'true')
      if (!start) {
        return 'has no chosen tab'
      }
      start.focus()
      start.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true, cancelable: true }))
      await nextFrame()
      await nextFrame()
      const moved = all.some((t) => t !== start && t === document.activeElement)
      start.click()
      await nextFrame()
      return moved || all.length === 1 ? '' : 'does not move with the arrow keys'
    }
    const arrows: Answer = async (el) => {
      const answers: Record<string, Answer> = { ...globalThis.a11yAnswers, radiogroup: radios }
      const said = await (answers[el.role ?? ''] ?? tabs)(el)
      return said
    }

    // WCAG 1.3.3 is about instructions: a sentence that tells the reader to use something must not
    // find it by place, shape or size alone.
    const instruction: Answer = (el) => {
      const own = [...el.childNodes].map((n) => (n.nodeType === Node.TEXT_NODE ? n.textContent : ' ')).join('')
      const tells = /\b(?:click|press|tap|select|choose|pick|drag|swipe|scroll|open|use|see|find|go to|look at)\b/iu
      const thing =
        /\b(?:button|link|menu|icon|box|panel|tab|field|switch|checkbox|sidebar|column|bar|arrow|image|picture)s?\b/iu
      const place =
        /\b(?:on the (?:right|left)|(?:right|left)-hand|(?:top|bottom)(?: (?:right|left))? (?:of|corner)|in the corner|above|below|beside|round|square|(?:large|small|big)(?:er|est)?)\b/iu
      const found = own.split(/(?<=[.!?:;])\s/u).find((s) => tells.test(s) && thing.test(s) && place.test(s))
      return found === undefined
        ? ''
        : `tells the reader where or what shape something is: "${found.trim().slice(0, 160)}"`
    }

    // WCAG 1.1.1: a background may be a wash of colour, which says nothing. A picture is an <img> with its words.
    const background: Answer = (el) =>
      getComputedStyle(el).backgroundImage.includes('url(') ? 'has a picture as its background: make it an image' : ''

    // WCAG 2.1.1: the browser's own link, which Enter follows; no script takes the key or the click over.
    const download: Answer = (el) => {
      focus(el)
      if (document.activeElement !== el) {
        return notReached(el)
      }
      const taken: boolean[] = []
      const stop = (event: Event): void => {
        taken.push(event.defaultPrevented)
        event.preventDefault()
      }
      addEventListener('click', stop, { once: true })
      const enter = el.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
      ;(el as HTMLElement).click()
      removeEventListener('click', stop)
      return enter && taken.join(' ') === 'false' ? '' : 'does not open with the Enter key'
    }

    // What an open menu covers is out of use until it closes: no key reaches it, and nothing is read out.
    const outOfUse: Answer = (el) => (el.closest('[inert]') ? '' : 'has no way to reach it with the Tab key')

    globalThis.a11yAnswers = {
      widget_tabbable_exists: outOfUse,
      img_alt_background: background,
      download_keyboard_controllable: download,
      style_focus_visible: ring,
      element_tabbable_unobscured: uncovered,
      element_tabbable_visible: shown,
      media_keyboard_controllable: playable,
      aria_keyboard_handler_exists: arrows,
      text_sensory_misuse: instruction,
    }
  })
}

/** Puts the answer for a search field on the page: the arrow keys move through what it finds. */
export async function installSearchAnswer(page: Page): Promise<void> {
  await page.evaluate(() => {
    const nextFrame = async (): Promise<void> => {
      await new Promise<void>((resolve) => {
        requestAnimationFrame(() => {
          resolve()
        })
      })
    }
    globalThis.a11yAnswers['combobox'] = async (el) => {
      const field = el as HTMLInputElement
      const options = (): Element[] => [...document.querySelectorAll('[role="option"]')]
      const chosen = (): number => options().findIndex((o) => o.id === el.getAttribute('aria-activedescendant'))
      const search = async (words: string, done: () => boolean): Promise<void> => {
        field.value = words
        field.dispatchEvent(new Event('input', { bubbles: true }))
        for (let frame = 0; frame < 300 && !done(); frame += 1) {
          await nextFrame()
        }
      }
      await search('skill', () => options().length > 1)
      const before = chosen()
      field.focus()
      el.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true, cancelable: true }))
      await nextFrame()
      const moved = chosen() > before
      await search('', () => options().length === 0)
      return moved ? '' : 'does not move through its results with the arrow keys'
    }
  })
}

/** WCAG 1.4.4: text sized by the window's width still doubles when the page is zoomed (to 400%). */
export async function zoomedText(page: Page): Promise<string> {
  const view = page.viewportSize() ?? { width: 1280, height: 800 }
  const sizes = async (): Promise<Record<string, number>> => {
    const read = await page.evaluate(() => {
      const out: Record<string, number> = {}
      for (const [i, el] of [...document.querySelectorAll('h1, h2, h3, p, li, a, button, span, b, strong')].entries()) {
        if (el.checkVisibility() && el.textContent.trim() !== '') {
          out[`${String(i)} ${el.localName}.${el.className}`] = Number(
            getComputedStyle(el).fontSize.replace(/px$/u, ''),
          )
        }
      }
      return out
    })
    return read
  }
  const before = await sizes()
  const ZOOM = 4
  await page.setViewportSize({ width: Math.round(view.width / ZOOM), height: Math.round(view.height / ZOOM) })
  const after = await sizes()
  await page.setViewportSize(view)
  const small = Object.entries(before).find(([el, px]) => (after[el] ?? px) * ZOOM < px * 2)
  return small ? `text does not double when zoomed to 400%: ${small[0]}` : ''
}

/**
 * Whether a control's picture shows inside its edge (5 px, for a border and the focus ring): it has two
 * clearly different colours, or one that is not the page's own (a colour to choose is one flat colour).
 */
async function drawn(page: Page, png: Buffer): Promise<boolean> {
  if (png.length === 0) {
    return false
  }
  const shows = await page.evaluate(async (data) => {
    const bytes = Uint8Array.from(atob(data), (c) => c.codePointAt(0) ?? 0)
    const image = await createImageBitmap(new Blob([bytes], { type: 'image/png' }))
    const ctx = new OffscreenCanvas(image.width, image.height).getContext('2d')
    if (!ctx) {
      throw new Error('no canvas')
    }
    ctx.drawImage(image, 0, 0)
    const EDGE = 5
    const w = Math.max(1, image.width - 2 * EDGE)
    const h = Math.max(1, image.height - 2 * EDGE)
    /** The colours of a part of the picture, in steps of 64. */
    const colours = (x: number, y: number, width: number, height: number): Set<string> => {
      const px = [...ctx.getImageData(x, y, width, height).data].map((c) => Math.round(c / 64))
      return new Set(Array.from({ length: px.length / 4 }, (_, i) => px.slice(i * 4, i * 4 + 3).join(',')))
    }
    const seen = colours(EDGE, EDGE, w, h)
    // What the page behind it is painted in: Canvas, as the browser resolves it.
    ctx.clearRect(0, 0, 1, 1)
    ctx.fillStyle = getComputedStyle(document.body).backgroundColor
    ctx.fillRect(0, 0, 1, 1)
    const [behind = ''] = colours(0, 0, 1, 1)
    return seen.size > 1 || !seen.has(behind)
  }, png.toString('base64'))
  return shows
}

/** Kinds of icon already seen in each scheme: the same class is drawn the same way on every page. */
const seenIcons = new Set<string>()

/** What kind of picture a control is, by its classes; '' for one with words, or out of sight. */
async function iconKind(control: ElementHandle<Element>): Promise<string> {
  const kind = await control.evaluate((el) => {
    const words = (x: Element): boolean =>
      x.getBoundingClientRect().width > 2 && [...x.childNodes].some((n) => n instanceof Text && n.data.trim() !== '')
    // Too small, hidden, or under an open menu
    const outOfSight = (): boolean => {
      const r = el.getBoundingClientRect()
      return (
        Math.min(r.width, r.height) < 4 ||
        el.closest('[inert]') !== null ||
        !el.checkVisibility({ visibilityProperty: true })
      )
    }
    if ([el, ...el.querySelectorAll('*')].some((x) => words(x)) || outOfSight()) {
      return ''
    }
    const [first] = el.querySelectorAll(':scope > :not(.visually-hidden)')
    return `${el.localName}.${[...el.classList].join('.')} > ${first ? [...first.classList].join('.') : ''}`
  })
  return kind
}

/** The kind of a control that loses its picture; '' for one that keeps it, or whose kind was tested before. */
async function lostIcon(page: Page, control: ElementHandle<Element>, scheme: string): Promise<string> {
  const kind = await iconKind(control)
  if (kind === '' || seenIcons.has(scheme + kind)) {
    return ''
  }
  seenIcons.add(scheme + kind)
  // A copy button is see-through until it is pointed at or has focus.
  await control.focus()
  const shot = await control.screenshot({ animations: 'disabled' }).catch(() => Buffer.of())
  const shows = await drawn(page, shot)
  return shows ? '' : kind
}

/**
 * WCAG 1.4.1 and 1.4.11 in a forced-colours mode (Windows' high contrast): every control that is only
 * a picture still shows it. Each kind of control is photographed once per scheme; one that comes out
 * as a single flat colour has lost its picture.
 */
export async function forcedColours(page: Page, scheme: string): Promise<string> {
  await page.emulateMedia({ forcedColors: 'active' })
  const kinds: string[] = []
  for (const control of await page.$$('a[href], button, [role="switch"], [role="button"]')) {
    // One at a time: only one control of a page holds the focus
    const kind = await lostIcon(page, control, scheme)
    kinds.push(kind)
  }
  await page.emulateMedia({ forcedColors: 'none' })
  const lost = kinds.filter((kind) => kind !== '')
  return lost.length > 0 ? `these lose their picture in forced colours: ${lost.join(', ')}` : ''
}
