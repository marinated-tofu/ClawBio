import { execFile } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import type { IncomingMessage, Server, ServerResponse } from 'node:http'
import { extname, join, relative, resolve } from 'node:path'
import { promisify } from 'node:util'
import { gzipSync } from 'node:zlib'
import type { BrowserContext, LaunchOptions } from 'playwright-core'

const SITE = resolve(import.meta.dirname, '..')
export const DIST = join(SITE, '.output')
export const BASE = (process.env['SITE_BASE'] ?? '/').replace(/\/?$/u, '/')
// oxlint-disable-next-line typescript/strict-void-return -- promisify ignores the ChildProcess that execFile returns
const execute = promisify(execFile)
const RESULTS = join(SITE, '.cache/test-results')

export async function run(
  program: string,
  args: string[],
  options: { env?: NodeJS.ProcessEnv; maxBuffer?: number } = {},
): Promise<string> {
  const { stdout } = await execute(program, args, options)
  return stdout
}

const TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
  '.txt': 'text/plain; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.pdf': 'application/pdf',
}

/** The file for a URL path, the way GitHub Pages finds it: a folder's index, or the file, its .html or its index. */
export function fileFor(pathname: string): string | null {
  if (!pathname.startsWith(BASE)) {
    return null
  }
  const path = join(DIST, decodeURIComponent(pathname.slice(BASE.length)))
  const candidates = pathname.endsWith('/')
    ? [join(path, 'index.html')]
    : [path, `${path}.html`, join(path, 'index.html')]
  return candidates.find((f) => f.startsWith(DIST) && existsSync(f) && statSync(f).isFile()) ?? null
}

const typeOf = (file: string): string => TYPES[extname(file)] ?? 'application/octet-stream'
const cacheFor = (file: string): string =>
  file.includes('/assets/') ? 'public, max-age=31536000, immutable' : 'no-cache'
// GitHub Pages gzips text responses; do the same so Lighthouse sees production-sized transfers
// (SERVE_GZIP=0 turns it off, to compare with an uncompressed static server).
const GZIP = process.env['SERVE_GZIP'] !== '0'
const compressible = (type: string): boolean => /text|json|xml|svg|javascript/u.test(type)
const acceptsGzip = (req: IncomingMessage): boolean => String(req.headers['accept-encoding']).includes('gzip')

function send(req: IncomingMessage, res: ServerResponse, status: number, file: string): void {
  const type = typeOf(file)
  const headers = { 'content-type': type, 'cache-control': cacheFor(file) }
  const body = readFileSync(file)
  if (!(GZIP && acceptsGzip(req) && compressible(type))) {
    res.writeHead(status, headers).end(body)
    return
  }
  res.writeHead(status, { ...headers, 'content-encoding': 'gzip', vary: 'Accept-Encoding' }).end(gzipSync(body))
}

function handle(req: IncomingMessage, res: ServerResponse): void {
  const file = fileFor(new URL(req.url ?? '/', 'http://x').pathname)
  send(req, res, file === null ? 404 : 200, file ?? join(DIST, '404.html'))
}

const portOf = (server: Server): number => {
  const addr = server.address()
  return typeof addr === 'object' && addr ? addr.port : 0
}

export async function serve(port = Number(process.env['PORT'] ?? 0)): Promise<{ origin: string; server: Server }> {
  if (!existsSync(join(DIST, 'index.html'))) {
    throw new Error(`No build in ${DIST}; run npm run build first`)
  }
  const server = createServer(handle)
  await new Promise<void>((_resolve) => {
    server.listen(port, '127.0.0.1', _resolve)
  })
  return { origin: `http://127.0.0.1:${portOf(server)}`, server }
}

export function walk(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(dir, e.name)).map((f) => join(e.name, f)) : [e.name],
  )
}

export const fromPublic = (file: string): boolean => existsSync(join(SITE, 'public', file))

const isRedirect = (file: string): boolean => readFileSync(join(DIST, file), 'utf8').includes('http-equiv="refresh"')

export const builtHtml = (): string[] =>
  walk(DIST)
    .filter((f) => f.endsWith('.html') && f !== '404.html' && !isRedirect(f))
    .toSorted()

export const builtPages = (): string[] => builtHtml().filter((f) => !fromPublic(f))

export const urlOf = (file: string): string => BASE + file.replace(/(^|\/)index\.html$/u, '$1').replace(/\.html$/u, '')

export function writeReport(name: string, data: unknown): string {
  mkdirSync(RESULTS, { recursive: true })
  const file = join(RESULTS, name)
  writeFileSync(file, `${JSON.stringify(data, null, 2)}\n`)
  return relative(process.cwd(), file)
}

export async function localOnly(context: BrowserContext, origin: string): Promise<void> {
  await context.route(
    (u) => u.origin !== origin && !u.protocol.startsWith('data'),
    (r) => r.abort(),
  )
}

export function chromePath(): string | undefined {
  if (process.env['CHROME_PATH']) {
    return process.env['CHROME_PATH']
  }
  return existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : undefined
}

export function launchOptions(): LaunchOptions {
  const executablePath = chromePath()
  return executablePath ? { executablePath } : {}
}
