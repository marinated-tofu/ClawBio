import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { REPO } from '../../src/site.ts'

const COMMAND = /python3? (skills\/[^\s`]+\.py)([^\n`]*)/gu
const EXAMPLE = /\/(?:my-|<)/u
const files = execFileSync('git', ['ls-files', '--', 'docs/*.md', 'docs/*.mdx', ':!docs/archive'], {
  cwd: REPO,
  encoding: 'utf8',
})
  .trim()
  .split('\n')

function problemsOf(script: string, rest: string): string[] {
  if (!existsSync(join(REPO, script))) {
    return [`${script} does not exist`]
  }
  const code = readFileSync(join(REPO, script), 'utf8')
  const options = [...rest.matchAll(/\s(--[a-z][\w-]*)/gu)].map(([, option = '']) => option)
  const inputs = [...rest.matchAll(/\s((?:skills|examples)\/[^\s\]]+)/gu)].map(([, input = '']) => input)
  return [
    options.filter((option) => !code.includes(`"${option}"`)).map((option) => `${script} has no ${option}`),
    inputs.filter((input) => !existsSync(join(REPO, input))).map((input) => `${input} does not exist`),
  ].flat()
}

describe('the commands in the docs', () => {
  it.each(files)('name scripts, options and input files that exist: %s', (file) => {
    const text = readFileSync(join(REPO, file), 'utf8').replaceAll('\\\n', ' ')
    const commands = [...text.matchAll(COMMAND)].filter(([, script = '']) => !EXAMPLE.test(script))

    expect(commands.flatMap(([, script = '', rest = '']) => problemsOf(script, rest))).toStrictEqual([])
  })
})
