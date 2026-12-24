/** An address on this site ("/docs/usage"), under the folder that the site is served from; any other as it is. */
export const withBase = (url: string): string =>
  url.startsWith('/') && !url.startsWith('//') ? import.meta.env.BASE_URL.replace(/\/$/u, '') + url : url
