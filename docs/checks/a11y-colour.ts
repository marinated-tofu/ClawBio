// WCAG 1.4.1, asked of every page by IBM Equal Access (rule style_color_misuse): is colour ever the
// only sign? A link in a sentence is underlined; the chosen one of a set (a tab, the page the reader is
// on, a pressed button) has a line, a weight, a shape or a mark that the others lack, or is lighter or
// darker than they are by 3:1 (technique G183).
/* oxlint-disable unicorn/consistent-function-scoping -- page.evaluate ships only the source of the function it is given, so its helpers stay inside */
import type { Page } from 'playwright-core'
import type { Answer } from './a11y-verify.ts'

/** Puts the answer on the page, beside those of a11y-verify.ts. */
export async function installColourAnswer(page: Page): Promise<void> {
  await page.evaluate(() => {
    const pixel = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true })
    const light = (colours: string[]): number => {
      pixel?.clearRect(0, 0, 1, 1)
      for (const c of colours.filter((x) => x !== '')) {
        if (pixel) {
          pixel.fillStyle = c
          pixel.fillRect(0, 0, 1, 1)
        }
      }
      const [r = 0, g = 0, b = 0] = [...(pixel?.getImageData(0, 0, 1, 1).data ?? [])].map((v) =>
        v <= 10.31 ? v / 3294.6 : ((v / 255 + 0.055) / 1.055) ** 2.4,
      )
      return 0.2126 * r + 0.7152 * g + 0.0722 * b
    }
    const clear = (colour: string): boolean => /^(?:transparent|rgba\(.*, 0\)|.*\/ 0\))$/u.test(colour)
    const lines = (st: CSSStyleDeclaration): string =>
      (['Top', 'Right', 'Bottom', 'Left'] as const)
        .map((side) => (clear(st[`border${side}Color`]) ? '0px' : st[`border${side}Width`]))
        .join(' ')
    const drawnBy = (st: CSSStyleDeclaration): string => {
      const none = [st.content === 'none', st.content === 'normal', st.display === 'none', st.opacity === '0']
      return none.includes(true)
        ? ''
        : [st.content, st.width, st.height, st.maskImage, lines(st), clear(st.backgroundColor)].join(' ')
    }
    /** How an element looks, its colours left out. */
    const looks = (el: Element): string =>
      [el, ...el.querySelectorAll('*')]
        .map((x) => {
          const st = getComputedStyle(x)
          return [
            st.fontWeight,
            st.textDecorationLine,
            st.outlineStyle === 'none' ? '' : st.outlineWidth,
            st.boxShadow === 'none' ? '' : 'shadow',
            st.transform,
            st.display,
            lines(st),
            drawnBy(getComputedStyle(x, '::before')),
            drawnBy(getComputedStyle(x, '::after')),
          ].join('|')
        })
        .join(';')
    const grounds = (el: Element): string[] => {
      const out: string[] = []
      for (let x: Element | null = el; x; x = x.parentElement) {
        out.unshift(getComputedStyle(x).backgroundColor)
      }
      return out
    }
    const apart = (a: number, b: number): boolean => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) >= 3
    const CHOSEN =
      '[aria-current]:not([aria-current="false"]), [aria-selected="true"], [aria-pressed="true"], [aria-checked="true"]'
    const nameOf = (el: Element): string =>
      `${el.localName}.${[...el.classList].join('.')} "${el.textContent.trim().slice(0, 40)}"`
    const seen = (el: Element): boolean => el.checkVisibility({ visibilityProperty: true, opacityProperty: true })

    const lined = (el: Element): boolean => {
      const st = getComputedStyle(el)
      return st.textDecorationLine.includes('underline') || lines(st) !== '0px 0px 0px 0px'
    }
    const inSentence = (a: Element): boolean =>
      [...(a.closest('p, li, td, dd')?.childNodes ?? [])].some(
        (n) => n instanceof Text && /\p{L}{2}/u.test(n.textContent),
      )
    const plainLink = (a: Element): boolean =>
      seen(a) && inSentence(a) && a.textContent.trim() !== '' && ![a, ...a.querySelectorAll('*')].some((x) => lined(x))

    /** Another one of its set, which is not chosen. */
    const peerOf = (el: Element): Element | undefined => {
      const isPeer = (x: Element): boolean => x.role === el.role && x.classList[0] === el.classList[0]
      let peer: Element | undefined
      for (let group = el.parentElement; group && !peer; group = group.parentElement) {
        peer = [...group.querySelectorAll(`${el.localName}:not(${CHOSEN})`)].find((x) => isPeer(x) && seen(x))
      }
      return peer
    }
    const alike = (a: Element, b: Element): boolean =>
      looks(a) === looks(b) &&
      !apart(light(grounds(a)), light(grounds(b))) &&
      !apart(light([getComputedStyle(a).color]), light([getComputedStyle(b).color]))
    const sameAsPeer = (el: Element): boolean => {
      const peer = peerOf(el)
      return peer !== undefined && alike(el, peer)
    }

    const answer: Answer = () => {
      const plain = [...document.querySelectorAll('main :is(p, li, td, dd) a[href]')].find((a) => plainLink(a))
      if (plain) {
        return `only its colour sets this link apart from the sentence: ${nameOf(plain)}`
      }
      const same = [...document.querySelectorAll(CHOSEN)].find((el) => seen(el) && sameAsPeer(el))
      return same ? `only its colour shows that this one is chosen: ${nameOf(same)}` : ''
    }

    globalThis.a11yAnswers['style_color_misuse'] = answer
  })
}
