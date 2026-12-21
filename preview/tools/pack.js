// Joins the many small files of a built preview into a few, for hosts with a file limit (the claude.ai artifact).
// usage: node pack.js <built preview> <out dir>
const fs = require('fs'), path = require('path');
const [, , SRC, OUT] = process.argv;
fs.cpSync(SRC, OUT, { recursive: true, filter: f => !/\/(figma\/img|skills\/md)(\/|$)/.test(f.slice(SRC.length)) });

// Figma pictures, about 3 MB a pack, in page order
const F = path.join(SRC, 'figma'), data = JSON.parse(fs.readFileSync(path.join(F, 'frames.json')));
let pack = [], size = 0, n = 0;
const flush = () => { if (pack.length) fs.writeFileSync(path.join(OUT, 'figma', `pack${n++}.json`), JSON.stringify(pack)); pack = []; size = 0; };
for (const f of data.frames) {
  for (const k of ['desktop', 'phone']) if (f[k]?.[3]) { const b = fs.readFileSync(path.join(F, 'img', f[k][3])).toString('base64'); f[k][3] = [`pack${n}.json`, pack.length]; pack.push(b); size += b.length; }
  if (size > 3e6) flush();
}
flush();
fs.writeFileSync(path.join(OUT, 'figma/frames.json'), JSON.stringify(data));

// Skill documents
const md = {}; for (const f of fs.readdirSync(path.join(SRC, 'skills/md'))) md[f.slice(0, -3)] = fs.readFileSync(path.join(SRC, 'skills/md', f), 'utf8');
fs.writeFileSync(path.join(OUT, 'skills/md.json'), JSON.stringify(md));
const sp = path.join(OUT, 'skills/index.html'); let h = fs.readFileSync(sp, 'utf8');
const one = "const r=await fetch('md/'+n+'.md');mdCache[n]=r.ok?await r.text():''";
if (!h.includes(one)) throw Error('skills/index.html loads its documents another way now');
fs.writeFileSync(sp, h.replace(one, () => "const all=await(getMd.all??=fetch('md.json').then(r=>r.json()));mdCache[n]=all[n]||''"));

// Docs pages, bundled in groups; shared chunks stay as they are
const A = path.join(OUT, 'site/assets'), all = fs.readdirSync(A), app = all.find(f => /^app\..*\.js$/.test(f));
const pages = all.filter(f => /\.md\..*\.js$/.test(f)), G = 12, where = {};
for (let g = 0; g < G; g++) {
  const mine = pages.filter((_, i) => i % G === g); mine.forEach(f => { where[f] = g; });
  require('esbuild').buildSync({
    stdin: { contents: mine.map((f, i) => `import * as p${i} from ${JSON.stringify('./' + f)};`).join('\n') + `\nexport default {${mine.map((f, i) => `${JSON.stringify(f)}:p${i}`).join(',')}};`, resolveDir: A },
    bundle: true, format: 'esm', minifySyntax: true, minifyWhitespace: true, charset: 'utf8', outfile: path.join(A, `pages${g}.js`),
    external: ['./chunks/*', './app.*'],
  });
}
pages.forEach(f => fs.unlinkSync(path.join(A, f)));
let js = fs.readFileSync(path.join(A, app), 'utf8');
if (!js.includes('i=import(n)')) throw Error('the docs app loads its pages another way now');
js = js.replace('i=import(n)', 'i=__page(n)') + `\nfunction __page(u){const f=u.split('/').pop(),g=__where[f];return g==null?import(u):import('./pages'+g+'.js').then(m=>m.default[f])}\nvar __where=${JSON.stringify(where)};`;
fs.writeFileSync(path.join(A, app), js);
const ip = path.join(OUT, 'site/index.html');
fs.writeFileSync(ip, fs.readFileSync(ip, 'utf8').replace(/<link rel="modulepreload"[^>]*\.md\.[^>]*>/g, ''));
