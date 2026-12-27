// The site's old addresses, and where each goes now (redirects/*.json).
import content from '../redirects/content.json' with { type: 'json' }
import docs from '../redirects/docs.json' with { type: 'json' }
import skillFiles from '../redirects/skill-files.json' with { type: 'json' }

/** From one address to another, both without the base. */
export const moved: Readonly<Record<string, string>> = { ...skillFiles, ...docs, ...content }

const escape = (text: string): string => text.replaceAll(/[&<>"']/gu, (c) => `&#${c.codePointAt(0)};`)

/** A page that sends its reader on to `to` (GitHub Pages has no other redirect), a search engine too. */
export function redirectPage(to: string, says: string): string {
  const url = escape(to)
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>This page has moved</title>
<link rel="canonical" href="${url}">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=${url}">
<script>location.replace(location.hash ? ${JSON.stringify(to.replace(/#.*/u, ''))} + location.hash : ${JSON.stringify(to)})</script>
</head>
<body>
<p>${escape(says)} <a href="${url}">${url}</a>.</p>
</body>
</html>
`
}
