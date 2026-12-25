// Where agents find the skills (https://agentskills.io): each SKILL.md with its checksum.
import { createHash } from 'node:crypto'
import type { APIRoute } from 'astro'
import { skillFile, skills } from '../../../../data/skills.ts'
import { BASE } from '../../../../site.ts'

export const GET: APIRoute = () =>
  Response.json({
    $schema: 'https://schemas.agentskills.io/discovery/0.2.0/schema.json',
    skills: skills.map(({ name, description }) => ({
      name,
      type: 'skill-md',
      description,
      url: `${BASE}docs/.well-known/agent-skills/${name}/SKILL.md`,
      digest: `sha256:${createHash('sha256').update(skillFile(name)).digest('hex')}`,
    })),
  })
