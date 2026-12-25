// Links between the files of the repository, pictures with their size, and what a screen reader needs to know.
import { existsSync, readFileSync } from 'node:fs'
import { join, posix } from 'node:path'
import { imageMetadata } from 'astro/assets/utils'
import { defineHastPlugin } from 'satteri'
import type { HastContent, HastFilteredVisitor, HastNode, HastPluginDefinition } from 'satteri'
import { NEW_TAB, isNewTab } from '../components/links.ts'
import { moved } from '../redirects.ts'
import { BASE, DOCS, GITHUB, REPO, pageOf } from '../site.ts'
import { fileOf, span } from './nodes.ts'

const REPO_FILE = /^https:\/\/github\.com\/ClawBio\/ClawBio\/(?:blob|tree|edit|raw)\/[^/]+\/([^?#]*)[^#]*(#(?!L\d).*)?/u
const OWN_SITE = /^https:\/\/(?:www\.)?(docs\.)?clawbio\.ai(\/[^?#]*)?([?#].*)?$/u

/**
 * Where a link in a file goes: an address without the base for a page of the site, GitHub for another file of
 * the repository. A relative link that names nothing is a mistake in a page, and plain text ('') in another file.
 */
export function resolve(href: string, file: string): string {
  const [, repoPath, repoHash = ''] = REPO_FILE.exec(href) ?? []
  if (repoPath !== undefined) {
    const page = pageOf(decodeURI(repoPath).replace(/\/$/u, ''))
    return page === undefined ? href : page + repoHash
  }
  const own = OWN_SITE.exec(href)
  if (own) {
    const [, docs, path = '/', rest = ''] = own
    const address = docs === undefined ? path : `/docs${path}`
    return (moved[address] ?? address) + rest
  }
  if (/^(?:[a-z][a-z\d+.-]*:|[#/])/iu.test(href)) {
    return href
  }
  const [path = '', hash = ''] = href.split(/(?=[?#])/u, 2)
  const target = posix.join(posix.dirname(file), decodeURI(path)).replace(/\/$/u, '')
  const page = pageOf(target)
  if (page !== undefined) {
    return page + hash
  }
  if (existsSync(join(REPO, target))) {
    return `${GITHUB}/blob/main/${target}${hash}`
  }
  if (file.startsWith('docs/')) {
    throw new Error(`${file} links to ${href}, which does not exist`)
  }
  return ''
}

const RAW_FILE =
  /^https:\/\/(?:raw\.githubusercontent\.com\/ClawBio\/ClawBio|github\.com\/ClawBio\/ClawBio\/(?:raw|blob))\/main\/([^?#]+)/u
/** The size of a picture in public/ or, by its GitHub address, in the repository. */
async function sizeOf(src: string): Promise<{ width: number; height: number } | undefined> {
  const raw = RAW_FILE.exec(src)?.[1]
  const file = raw === undefined ? join(DOCS, 'public', src) : join(REPO, raw)
  if (raw === undefined && !src.startsWith('/')) {
    return undefined
  }
  const { width, height } = await imageMetadata(new Uint8Array(readFileSync(file)), file)
  return { width, height }
}

/** `![What it shows](/docs/assets/clip.mp4)`: a silent clip that waits for its reader, with its poster (.webp) beside it. */
async function clip(src: string, url: string, label: string): Promise<HastContent> {
  const size = await sizeOf(src.replace(/mp4$/u, 'webp'))
  return {
    type: 'element',
    tagName: 'video',
    properties: {
      src: url,
      poster: url.replace(/mp4$/u, 'webp'),
      ...size,
      'aria-label': label,
      preload: 'none',
      controls: true,
      loop: true,
      muted: true,
      playsinline: true,
    },
    children: [
      {
        type: 'element',
        tagName: 'track',
        properties: { kind: 'captions', srclang: 'en', label: 'English', src: `${BASE}docs/assets/silent.vtt` },
        children: [],
      },
    ],
  }
}

/** A heading's id as the site has always written it (VitePress' rules), so that links to it keep working. */
const idOf = (words: string): string =>
  words
    .normalize('NFKD')
    .replaceAll(/[\u0300-\u036F]/gu, '')
    .replaceAll(/[\s~`!@#$%^&*()\-_+=[\]{}|\\;:"'“”‘’<>,.?/]+/gu, '-')
    .replaceAll(/^-|-$/gu, '')
    .replace(/^\d/u, '_$&')
    .toLowerCase()

export const elementsOf = (): HastPluginDefinition => {
  let pictures = 0
  const ids = new Set<string>()
  const element: HastFilteredVisitor<Extract<HastNode, { type: 'element' }>>[] = [
    {
      filter: ['a'],
      visit(node, ctx) {
        const { href } = node.properties
        if (typeof href !== 'string') {
          return
        }
        const link = resolve(href, fileOf(ctx.fileURL))
        // A link written for GitHub, whose ids for headings differ a little, works here too (`#page=2` of a PDF is no heading).
        const to = /^[#/]/u.test(link) ? link.replace(/(?<=#)[^=]+$/u, idOf) : link
        ctx.setProperty(node, 'href', to.startsWith('/') ? BASE + to.slice(1) : to || null)
        if (isNewTab(to)) {
          ctx.setProperty(node, 'target', '_blank')
          ctx.setProperty(node, 'rel', 'noopener')
          ctx.appendChild(node, span('sr-only', NEW_TAB))
        }
      },
    },
    {
      filter: ['img'],
      async visit(node, ctx) {
        const { src, alt, width } = node.properties
        pictures += 1
        const isFirst = pictures === 1
        if (typeof src !== 'string') {
          return
        }
        const url = src.startsWith('/') ? BASE + src.slice(1) : src
        if (src.endsWith('.mp4')) {
          ctx.replaceNode(node, await clip(src, url, String(alt)))
          return
        }
        const size = width === undefined ? await sizeOf(src) : {}
        // The first may be the largest thing on the first screen.
        const loading = isFirst ? {} : { loading: 'lazy' }
        for (const [name, value] of Object.entries({ src: url, ...size, ...loading, decoding: 'async' })) {
          ctx.setProperty(node, name, value)
        }
      },
    },
    // A task list's checkbox, whose text is beside it
    {
      filter: ['input'],
      visit(node, ctx) {
        ctx.setProperty(node, 'aria-label', ctx.textContent(ctx.parent(node)).trim())
      },
    },
    {
      filter: ['h1', 'h2', 'h3', 'h4', 'h5', 'h6'],
      visit(node, ctx) {
        const first = node.properties.id ?? idOf(ctx.textContent(node))
        let id = first
        for (let i = 1; ids.has(id); i += 1) {
          id = `${first}-${i}`
        }
        ids.add(id)
        ctx.setProperty(node, 'id', id)
        if (/[1-4]/u.test(node.tagName) && !fileOf(ctx.fileURL).startsWith('docs/home/')) {
          const name = `Permalink to “${ctx.textContent(node)}”`
          ctx.appendChild(node, {
            type: 'element',
            tagName: 'a',
            properties: { class: 'anchor', href: `#${id}`, 'aria-label': name },
            children: [],
          })
        }
      },
    },
  ]
  return defineHastPlugin({ name: 'links-and-pictures', element })
}
