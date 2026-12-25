// Which build this is: checks/live.mts waits for its id on the live site after a deploy.
import { execFileSync } from 'node:child_process'
import type { APIRoute } from 'astro'

const commit = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim()

export const GET: APIRoute = () => Response.json({ id: `${commit}-${Date.now()}`, commit })
