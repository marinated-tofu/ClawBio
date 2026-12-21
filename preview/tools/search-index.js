// Writes nav/index.json, the search list for docs pages and skills. Run it after changing either.
const fs = require('fs'), path = require('path'), P = path.join(__dirname, '..');
global.window = {}; for (const f of ['docs.js', 'docs-more.js']) require(path.join(P, 'design-system', f));
const text = h => h.replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&\w+;/g, ' ').replace(/\s+/g, ' ').trim();
const heads = h => [...h.matchAll(/<h[1-4][^>]*>([\s\S]*?)<\/h[1-4]>/g)].map(m => text(m[1])).join(' ').toLowerCase();
const docs = window.DOCS.map(d => [d.label === 'Overview' ? d.g + ' overview' : d.label, d.g, 'design-system/index.html#d-' + d.slug, heads(d.html)]);
const skills = JSON.parse(fs.readFileSync(path.join(P, 'skills/skills.json'))).map(s => [s.title || s.t || s.n, 'Skill', 'skills/index.html#' + s.n, [s.n, s.d, ...(s.tags || [])].join(' ').toLowerCase()]);
const ds = [['Design system', 'overview'], ['Colour', 'colour'], ['Typography', 'typography'], ['Spacing and corners', 'spacing'], ['Motion', 'motion'], ['Imagery', 'imagery'], ['Tone', 'tone'], ['Button', 'button'], ['Charts', 'charts']].map(([t, h]) => [t, 'Design system', 'design-system/index.html#' + h, '']);
fs.writeFileSync(path.join(P, 'nav/index.json'), '[\n' + [...docs, ...skills, ...ds].map(r => JSON.stringify(r)).join(',\n') + '\n]\n');
