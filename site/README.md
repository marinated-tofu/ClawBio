# ClawBio docs site

A Next.js + shadcn/ui (Tailwind CSS v4, React 19) app for the ClawBio design system and maintainer docs.

```bash
cd site
npm install
npm run dev   # http://localhost:3000
```

## ASCII effects

The ASCII engine is [asciicn](https://asciicn.dev), installed as plain source in `lib/ascii`. Its agent skill lives in `.agents/skills/asciicn` and `.claude/skills/asciicn`: read `SKILL.md` there before building or changing an effect.

- `components/sequence-wall.tsx`: the homepage hero. Rows of A, C, G and T slide sideways like sequencing reads, with drifting coverage bands and one variant column in `--chart-3`. It clears the headline box passed as `clear`, follows light and dark mode through `--ascii-ink` (mapped to `--primary`), and holds a still frame under reduced motion.
- Theme colours are in `app/globals.css` (GitHub-style palette, green accent).
