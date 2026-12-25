// Draws an Astro component as the build does, for a test to look at.
import { getContainerRenderer } from '@astrojs/vue/container-renderer'
import { experimental_AstroContainer as AstroContainer } from 'astro/container'
import type { ContainerRenderOptions } from 'astro/container'
import { loadRenderers } from 'astro:container'
import { Window } from 'happy-dom'
import type { AstroComponentFactory } from 'astro/runtime/server/index.js'

const container = await AstroContainer.create({ renderers: await loadRenderers([getContainerRenderer()]) })

/** The elements of a piece of HTML. */
export function parse(html: string): Element {
  const { document } = new Window()
  document.body.innerHTML = html
  return document.body as unknown as Element
}

export const render = async (
  component: AstroComponentFactory,
  props: object,
  slots: ContainerRenderOptions['slots'] = {},
): Promise<Element> => parse(await container.renderToString(component, { props: { ...props }, slots }))

/** The text of each element that a selector finds. */
export const texts = (root: ParentNode, selector: string): string[] =>
  [...root.querySelectorAll(selector)].map((el) => el.textContent.trim())

/** An attribute of each element that a selector finds. */
export const attributes = (root: ParentNode, selector: string, name: string): (string | null)[] =>
  [...root.querySelectorAll(selector)].map((el) => el.getAttribute(name))
