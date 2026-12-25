// The design tokens of tokens.css as values, for the design system pages: every colour as its hex
// value in each scheme, and the scales as written.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { parseDeclarations } from '../../checks/tokens.mts'
import { DOCS } from '../site.ts'

/** Token values by name, without the --cb- prefix. */
type TokenValues = Readonly<Record<string, string>>
interface DesignTokens {
  readonly light: TokenValues
  readonly dark: TokenValues
}

const ALIAS = /^var\(--cb-(?<name>[\w-]+)\)$/u

/** Follows a role to the raw value it stands for. */
function resolve(values: ReadonlyMap<string, string>, value: string): string {
  const name = ALIAS.exec(value)?.groups?.['name']
  return name === undefined ? value : resolve(values, values.get(name) ?? '')
}

export function designTokens(css: string): DesignTokens {
  const declarations = parseDeclarations(css)
  const scheme = (selector: string): TokenValues => {
    const values = new Map(
      declarations
        .filter((d) => d.selector === ':root' || d.selector === selector)
        .map((d) => [d.name.replace('--cb-', ''), d.value]),
    )
    return Object.fromEntries([...values].map(([name, value]) => [name, resolve(values, value)]))
  }
  return { light: scheme(':root:not(.dark)'), dark: scheme('.dark') }
}

export const tokens = designTokens(readFileSync(join(DOCS, 'src/styles/tokens.css'), 'utf8'))
