import { withBase } from 'vitepress'

/** A root-relative URL under the site's base: / on clawbio.ai, /<repo>/ on a fork's preview. */
export const url = (path: string): string => withBase(path)

/**
 * A URL on clawbio.ai's root pages, from either site: the docs are built at <base>docs/, so their
 * base without docs/ is the root pages' base (on the root pages themselves this is `url`).
 */
export const rootUrl = (path: string): string => `${withBase('/').replace(/docs\/$/u, '')}${path.slice(1)}`
