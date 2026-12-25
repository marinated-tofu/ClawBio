// What a page's front matter may hold. The build stops at any other key: a misspelt one would silently do nothing.
import { z } from 'astro/zod'

const word = z.string().min(1)
/** An object that has each of these keys, with some text. */
const words = (...names: string[]): z.ZodObject<Record<string, typeof word>, z.core.$strict> =>
  z.strictObject(Object.fromEntries(names.map((name) => [name, word])))
const listOf = <Item extends z.ZodType>(item: Item): z.ZodArray<Item> => z.array(item).min(1)

const links = listOf(words('text', 'href'))
/** Cards for Features.astro, each with an optional link. */
const cards = listOf(z.strictObject({ title: word, details: word, link: word.optional(), icon: word.optional() }))
/** The steps of a ScrollScene: a large number or a few words, its text and an optional small line. */
const steps = listOf(z.strictObject({ figure: word, text: word, note: word.optional() }))

const percent = z.int().min(0).max(100)
const person = z.strictObject({ gene: word, result: word, works: z.boolean() })
/** A way to install, which copies its command or, without one, the prompt. */
const way = z.strictObject({ name: word, command: word.optional() })

const eventBase = {
  kind: z.enum(['hackathon', 'online', 'meetup']),
  lang: z.literal('es').optional(),
  guests: z.int().min(1).optional(),
  poster: z.strictObject({
    word: word.optional(),
    dino: z
      .enum([
        'rex',
        'trike29',
        'para36',
        'carno24',
        'anky39',
        'spino26',
        'allo17',
        'upright24',
        'raptor22',
        'dilo42',
        'brachio34',
      ])
      .optional(),
    photo: word.optional(),
    ink: z.enum(['bright', 'pale', 'deep', 'plain']).optional(),
  }),
}
/** What an event says itself. Luma has it too, for an event with its `luma` address. */
const told = { starts: z.iso.date(), date: word, title: word, place: word, links }
const event = z.union([
  z.strictObject({ ...eventBase, ...told, luma: word.optional() }),
  z.strictObject({ ...eventBase, ...z.object(told).partial().shape, luma: word }),
])

/** The words and data of the page's own components, by the prop or the part that they are for. */
const parts = z
  .strictObject({
    agents: listOf(word),
    broken: z.strictObject({
      left: z.array(percent).min(2),
      steps,
      labels: words('going', 'lost'),
    }),
    cards1: cards,
    cards2: cards,
    cards3: cards,
    cards_steps: cards,
    events: listOf(event),
    examples: listOf(words('ask', 'skill', 'result')),
    explore: cards,
    herd: words('hint', 'rex', 'profile', 'eaten', 'feed', 'meet').extend(
      z.strictObject({ burst: word, guest: word, pause: word, play: word }).partial().shape,
    ),
    install: z.strictObject({
      ways: listOf(way),
      labels: words('ways', 'copy', 'copied').extend({ prompt: word.optional() }),
    }),
    motion: words('pause', 'play'),
    next: z.strictObject({ title: word, text: word, links }),
    numbers: cards,
    options: cards,
    photo: z.strictObject({ src: word, alt: word, width: z.int().min(1), height: z.int().min(1) }),
    prompt: words('where', 'ran', 'pause', 'play'),
    race: words('again', 'commits'),
    rule: z.strictObject({
      steps,
      medicine: word,
      people: listOf(person),
      file: word,
      code: listOf(word),
      agents: listOf(word),
      answer: word,
    }),
    same: z.strictObject({
      labels: words('medicine', 'first', 'second', 'match', 'same', 'differs'),
      answers: words('avoid', 'caution', 'standard', 'indeterminate'),
    }),
    skyline: words('demo', 'none'),
    sources: listOf(words('name', 'text', 'art', 'link')),
    stats: cards,
    ticket: words('register', 'details', 'online'),
    wall: words('show', 'all', 'guests', 'page', 'online').extend({
      kinds: z.record(word, word),
      more: words('text', 'href'),
    }),
  })
  .partial()

export const frontMatter = parts.extend({
  // The longest talk's title has 96 characters.
  title: word.max(100).optional(),
  description: z.string().min(20).max(200).optional(),
  /** `bands`: full width, one to each `:::section`; `wide`: no outline; `bare`: the page fills the window itself. */
  frame: z.enum(['doc', 'wide', 'bands', 'bare']).default('doc'),
  /** The file of the repository that the page shows, for its "Edit this page" link. */
  source: word.optional(),
  /** What a shared link shows, where it is not the page's own title and description. */
  social: z.strictObject({ type: word, title: word, description: word, image: z.url() }).partial().optional(),
  /** Whether search engines and the site's own search may list it. */
  search: z.boolean().default(true),
  /** Whether the text starts with words in italics, whose font then loads first. */
  italic: z.boolean().default(false),
})
