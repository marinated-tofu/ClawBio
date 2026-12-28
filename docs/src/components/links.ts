export const withBase = (url: string): string =>
  url.startsWith('/') && !url.startsWith('//') ? import.meta.env.BASE_URL.replace(/\/$/u, '') + url : url

export const NEW_TAB = ' (opens in a new tab)'

export const isNewTab = (href: string): boolean =>
  /^https?:|^\/workshop-(?:gwas-)?slides\/|^\/docs\/presentations\//u.test(href)

export interface Link {
  readonly text: string
  readonly href: string
  readonly main?: boolean
}

export const linkTo = (href: string): { href: string; target?: string; rel?: string } => ({
  href: withBase(href),
  ...(isNewTab(href) ? { target: '_blank', rel: 'noopener' } : {}),
})

export const newTab = (href: string): string => (isNewTab(href) ? NEW_TAB : '')

export const fill = (text: string, values: Record<string, string | number>): string =>
  text.replaceAll(/\{(\w+)\}/gu, (m, k: string) => String(values[k] ?? m))
