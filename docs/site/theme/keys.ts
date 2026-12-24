import type { InjectionKey } from 'vue'
import type { Header } from './outline.ts'

/** The page's headings, which the theme's outline lists show. */
export const HEADERS: InjectionKey<Header[]> = Symbol('headers')
