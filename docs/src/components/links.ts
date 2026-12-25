// Where a link opens: another website and a slide deck in a new tab, a page of the site in the same one.
// And the words of a label.

/** An address on this site ("/docs/usage"), under the folder that the site is served from; any other as it is. */
export const withBase = (url: string): string =>
  url.startsWith('/') && !url.startsWith('//') ? import.meta.env.BASE_URL.replace(/\/$/u, '') + url : url

/** Said after the text of a link that opens a new tab. */
export const NEW_TAB = ' (opens in a new tab)'

/** Whether a link does: `href` is a full address, or a site path without the base (/docs/...). */
export const isNewTab = (href: string): boolean =>
  /^https?:|^\/workshop-(?:gwas-)?slides\/|^\/docs\/presentations\//u.test(href)

export interface Link {
  readonly text: string
  /** A full address, or a site path without the base (/docs/...). */
  readonly href: string
  /** Set apart from the card's other links. */
  readonly main?: boolean
}

export const linkTo = (href: string): { href: string; target?: string; rel?: string } => ({
  href: withBase(href),
  ...(isNewTab(href) ? { target: '_blank', rel: 'noopener' } : {}),
})

/** What such a link says after its text: nothing for a page of the site. */
export const newTab = (href: string): string => (isNewTab(href) ? NEW_TAB : '')

/** `text` with each {key} replaced by its value. */
export const fill = (text: string, values: Record<string, string | number>): string =>
  text.replaceAll(/\{(\w+)\}/gu, (m, k: string) => String(values[k] ?? m))
