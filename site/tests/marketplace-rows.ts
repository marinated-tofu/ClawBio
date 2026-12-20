// The marketplace's rows, as home/marketplace/index.md's frontmatter holds them (`repos`, `nativeSkills`).
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import matter from 'gray-matter'
import type { NativeSkill, Repo } from '../.vitepress/theme/home/marketplace.ts'

const { data } = matter(readFileSync(join(import.meta.dirname, '../home/marketplace/index.md'), 'utf8'))

export const repos = data['repos'] as Repo[]
export const nativeSkills = data['nativeSkills'] as NativeSkill[]
