import { withBase } from 'vitepress'

const isExternal = (href: string): boolean => /^https?:/u.test(href)

/** A link's attributes, by the site's rule (md-links.ts): other sites and slide decks open in a new tab. */
export function linkTo(href: string): { href: string; target?: string; rel?: string } {
  const url = isExternal(href) || href.startsWith('#') ? href : withBase(href)
  const newTab = isExternal(href) || /\/presentations\/.+\.html$/u.test(href)
  return newTab ? { href: url, target: '_blank', rel: 'noopener' } : { href: url }
}
