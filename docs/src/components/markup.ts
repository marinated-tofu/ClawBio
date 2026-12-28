import { unescapeHTML } from 'astro/runtime/server/index.js'

export const trustedHtml = (html: string): unknown => unescapeHTML(html)
