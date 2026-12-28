import type { APIRoute, GetStaticPaths } from 'astro'
import { skillFile, skills } from '../../../../data/skills.ts'

export const getStaticPaths: GetStaticPaths = () =>
  skills.map(({ name }) => ({ params: { file: `${name}/SKILL.md` }, props: { name } }))

export const GET: APIRoute<{ name: string }> = ({ props }) => new Response(skillFile(props.name))
