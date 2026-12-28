import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { getCollection } from 'astro:content'
import type { CollectionEntry } from 'astro:content'
import { DOCS, SITE, addressOf } from '../site.ts'
import { skills } from './skills.ts'

export interface PageInfo {
  readonly address: string
  readonly markdown: string
  readonly title: string
  readonly description: string
  readonly source: string
  readonly body: string
  readonly search: boolean
}

export type PageLook = Partial<Pick<CollectionEntry<'pages'>['data'], 'frame' | 'italic' | 'social'>>

export function firstParagraph(markdown: string): string {
  const text = markdown.replaceAll(/^(?:```|~~~)[\s\S]*?^(?:```|~~~)/gmu, '')
  const first = text.split(/\n\s*\n/u).find((block) => /^[\p{L}`[*]{1,2}\p{L}/u.test(block)) ?? ''
  const plain = first.replaceAll(/\]\([^)]*\)|[[\]`*]/gu, '').replaceAll(/\s+/gu, ' ')
  return plain.length > 200 ? `${plain.slice(0, 200).replace(/\s\S*$/u, '')}…` : plain
}

export function plainMarkdown(body: string, file: string): string {
  const shown = new Map(
    [...body.matchAll(/^import (\w+) from '(.+\.mdx?)'$/gmu)].map(([, name, path = '']) => [
      name,
      readFileSync(join(DOCS, dirname(file), path), 'utf8').replace(/^---\n[\s\S]*?\n---\n/u, ''),
    ]),
  )
  return body
    .replaceAll(/^<(\w+) \/>$/gmu, (tag, name: string) => shown.get(name) ?? tag)
    .split(/(^```[\s\S]*?^```$)/mu)
    .map((part, i) =>
      i % 2 === 1
        ? part
        : part
            .replaceAll(/^import .*$|^:::.*$|^\{[\s\S]*?\}$|<\/?[A-Z][^<]*?\/?>/gmu, '')
            .replaceAll(/^(#+ .*?|!\[.*?\]\(.*?\)|:badge\[.*?\]) ?\{[^}\n]*\}/gmu, '$1')
            .replaceAll(/:badge\[(.*?)\](?:\{[^}\n]*\})?/gu, '$1'),
    )
    .join('')
    .replaceAll(/\n{3,}/gu, '\n\n')
    .trim()
}

export const markdownOf = ({ markdown, description, body }: PageInfo): string =>
  `---\nurl: ${SITE}${markdown}\ndescription: ${JSON.stringify(description)}\n---\n\n${body}\n`

export function infoOf({ id, data, body = '', filePath = '' }: CollectionEntry<'pages'>): PageInfo {
  return {
    address: addressOf(id),
    markdown: `/${id.replace(/\/index$/u, '')}.md`,
    title: data.title ?? /^# (.+)$/mu.exec(body)?.[1]?.replaceAll('`', '') ?? '',
    description: data.description ?? firstParagraph(body),
    source: data.source ?? `docs/${filePath}`,
    body: plainMarkdown(body, filePath),
    search: data.search,
  }
}

const [ownPages, skillFiles] = await Promise.all([getCollection('pages'), getCollection('skills')])
const bodies = new Map(skillFiles.map(({ id, body = '' }) => [id, body]))

export const pages: readonly PageInfo[] = [
  ...ownPages.map((entry) => infoOf(entry)),
  ...skills.map(({ name, title, description }) => ({
    address: `/docs/skills/${name}`,
    markdown: `/docs/skills/${name}.md`,
    title,
    description,
    source: `skills/${name}/SKILL.md`,
    body: bodies.get(name) ?? '',
    search: true,
  })),
]

const byAddress = new Map(pages.map((page) => [page.address, page]))

export function pageAt(address: string): PageInfo {
  const page = byAddress.get(address)
  if (page === undefined) {
    throw new Error(`There is no page at ${address}`)
  }
  return page
}
