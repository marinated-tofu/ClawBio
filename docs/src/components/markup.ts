import { unescapeHTML } from 'astro/runtime/server/index.js'

/**
 * HTML that is written as it is, where `{text}` would escape it. Only for what the build itself has rendered:
 * nothing here checks it.
 */
export const markup = (html: string): unknown => unescapeHTML(html)
