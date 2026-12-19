import { withBase } from 'vitepress'

/** A root-relative URL under the site's base: / on clawbio.ai, /<repo>/ on a fork's preview. */
export const url = (path: string): string => withBase(path)
