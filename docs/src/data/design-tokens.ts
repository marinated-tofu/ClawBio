import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { parseDeclarations } from '../../checks/tokens.mts'
import { DOCS } from '../site.ts'

type TokenValues = Readonly<Record<string, string>>
interface DesignTokens {
  readonly light: TokenValues
  readonly dark: TokenValues
}

const ALIAS = /^var\(--cb-(?<name>[\w-]+)\)$/u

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

/** A token as `<DesignToken>` shows it. */
export const token = (scheme: 'light' | 'dark', name: string): { name: string; value: string } => {
  const { [name]: value } = tokens[scheme]
  if (value === undefined) {
    throw new Error(`tokens.css has no --cb-${name}`)
  }
  return { name, value }
}
