// Moves the pages of the published docs site that design-system/docs.js does not have into the new docs design.
// Writes design-system/docs-more.js and copies the pictures it needs to design-system/media/docs/.
// usage: node docs-from-site.js <checkout of the gh-pages branch>      (needs Playwright)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const R = path.resolve(process.argv[2]), DS = path.join(__dirname, '../design-system'), MEDIA = path.join(DS, 'media/docs');
global.window = {}; require(path.join(DS, 'docs.js'));
const have = new Set(window.DOCS.map(d => d.slug));

// [group, slug, page on the site, label]
// The groups and their order follow the sidebars in the Figma file.
const B = 'Benchmarks', W = 'Workshops', BE = 'Berlin 2026', E = 'Hackathon guide', H = 'Project briefs', TA = 'Presentations', C = 'Community', K = 'Contributing', RS = 'Research';
const MORE = [
  [B, 'benchmarks', 'benchmarks/', 'Leaderboard'],
  [B, 'atlas-preflight', 'docs/benchmarks/atlas-preflight', 'Atlas preflight'],
  [B, 'benchmarking', 'docs/guide/how-to/benchmarking', 'How to benchmark a skill'],
  [W, 'rnaseq-de-workshop', 'docs/tutorials/rnaseq-de-workshop', 'RNA-seq skill workshop'],
  [W, 'variant-interpretation-workshop', 'docs/tutorials/variant-interpretation-workshop', 'Variant interpretation'],
  [W, 'variant-interpretation-workshop-es', 'docs/tutorials/variant-interpretation-workshop-es', 'Interpretación de variantes'],
  [W, 'gwas-workshop', 'docs/tutorials/gwas-workshop', 'GWAS workshop'],
  [W, '30x-wgs-workshop', 'docs/tutorials/30x-wgs-workshop', '30x WGS workshop'],
  [BE, 'berlin', 'docs/hackathon/berlin/', 'The event'],
  [BE, 'berlin-setup', 'docs/hackathon/berlin/setup', 'Setup'],
  [BE, 'nebius-quickstart', 'docs/hackathon/berlin/nebius-quickstart', 'Nebius quickstart'],
  [BE, 'berlin-tracks', 'docs/hackathon/berlin/tracks', 'Challenges'],
  [BE, 'berlin-data', 'docs/hackathon/berlin/data/', 'Challenge data'],
  [E, 'events', 'docs/hackathon/', 'Guide'],
  [E, 'agentic-tools', 'docs/hackathon/agentic-tools', 'Agentic tools'],
  ...fs.readdirSync(path.join(R, 'docs/hackathon/projects')).filter(f => /\.html$/.test(f) && f !== 'index.html').map(f => [H, 'project-' + f.slice(0, -5), 'docs/hackathon/projects/' + f.slice(0, -5)]),
  [TA, 'presentations', 'docs/presentations/', 'All presentations'],
  ...['crick-science-after-pipelines-2026/|Crick 2026', 'latam-genomica-agentica-2026/|LatAm 2026', 'salerno-agentic-genomics-2026/|Salerno 2026', 'ucl-uk-dri-hackathon-2026/downloads|UCL UK DRI 2026', 'wcpg-compounding-neglect-2026/|WCPG 2026']
    .map(x => { const [p, l] = x.split('|'); return [TA, 'talk-' + p.split('-')[0], 'docs/presentations/' + p, l]; }),
  [C, 'community', 'docs/community/', 'Overview'],
  [C, 'governance', 'docs/community/governance', 'Governance'],
  [C, 'maintainers', 'docs/community/maintainers', 'Maintainers'],
  [C, 'contributors', 'docs/community/contributors', 'Contributors'],
  [C, 'changelog', 'docs/community/changelog', 'Changelog'],
  [C, 'release-v070', 'releases/v0.7.0/', 'Release notes v0.7.0'],
  [C, 'license', 'docs/community/license', 'License'],
  [C, 'brief', 'docs/community/brief', 'Project brief'],
  [C, 'remediation-plan', 'docs/benchmarks/remediation-plan', 'Remediation plan'],
  [C, 'related-projects', 'docs/community/related-projects', 'Related projects'],
  [K, 'contributing', 'docs/contributing/', 'Contributing a skill'],
  [K, 'author-journey', 'docs/contributing/author-journey', 'Author journey'],
  [K, 'framework-integration', 'docs/contributing/framework-integration', 'Framework integration'],
  [K, 'design-guidelines', 'docs/contributing/design-guidelines', 'Design guidelines'],
  [RS, 'research', 'docs/research/', 'Overview'],
  [RS, 'definitions', 'definitions/', 'Agentic genomics: the definition'],
  [RS, 'agentic-pgx-benchmark', 'docs/research/agentic-pgx-benchmark', 'Agentic PGx benchmark'],
];
// Site address to page name, for every page of the new docs
const MAP = { 'docs': 'start', 'docs/guide': 'intro', 'docs/tutorials': 'tutorials', 'docs/deployment': 'deployment', 'docs/research/genomebook-report-v0.2': 'genomebook-report', 'docs/hackathon/projects': 'events', 'docs/community/remediation-plan': 'remediation-plan' };
for (const [, s, p] of MORE) MAP[p.replace(/\/$/, '')] = s;
const GH = 'https://github.com/ClawBio/ClawBio', LIVE = 'https://marinated-tofu.github.io/ClawBio/', left = {};
const skill = s => '../skills/index.html' + (s ? '#' + s : '');
function link(href, slug, from) {
  if (href.startsWith('#')) return `#d-${slug}__${href.slice(1)}`;
  const u = new URL(href, 'https://x/ClawBio/' + from);
  if (!/^(x|clawbio\.ai|clawbio\.github\.io|marinated-tofu\.github\.io)$/.test(u.host)) return href;
  const p = decodeURI(u.pathname).replace(/^\/ClawBio(\/|$)/, '/').replace(/^\/|(\/|index\.html|\.html)+$/g, ''), h = u.hash ? '__' + u.hash.slice(1) : '';
  if (p === '' ) return '../home/index.html';
  if (p.startsWith('join/')) return href.startsWith('http') ? href : 'https://clawbio.ai/' + p + '/';
  const k = p.match(/^docs\/skills(?:\/([\w-]+))?$/); if (k || p === 'skills') return skill(k?.[1]);
  if (MAP[p]) return `#d-${MAP[p]}${h}`;
  const last = p.split('/').pop(); if (p.startsWith('docs/') && !p.includes('presentations/') && have.has(last)) return `#d-${last}${h}`;
  left[p] = (left[p] || 0) + 1; return LIVE + u.pathname.replace(/^\/(ClawBio\/)?/, '') + u.hash;
}
const code = (n, t) => `<div class="codeb" data-title="${n}"><div class="cbh"><span>${n}</span><button class="cpy" type="button">Copy</button></div><pre><code>${t}</code></pre></div>`;
const TABS = {
  'nebius-quickstart': '<p>== Linux</p>' + code('bash', 'sudo apt update &amp;&amp; sudo apt install -y git python3 python3-venv python3-pip')
    + '<p>== Windows</p><p>Use <a href="https://git-scm.com/download/win">Git for Windows</a> and <a href="https://www.python.org/downloads/">python.org/downloads</a>. Tick <strong>Add python.exe to PATH</strong> in the installer. Then run the commands below in Git Bash or PowerShell, replacing <code>python3</code> with <code>python</code>.</p>',
};
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ javaScriptEnabled: true });
  await p.route('**/*', r => r.abort());
  await p.exposeFunction('link', link);
  const out = [];
  for (const [g, slug, from, label] of MORE) {
    const file = [from + '/index.html', from + '.html', from + 'index.html'].map(f => path.join(R, f)).find(fs.existsSync);
    const h = fs.readFileSync(file, 'utf8').match(/<body[\s\S]*<\/body>/)[0].replace(/<script[\s\S]*?<\/script>/g, '');
    await p.setContent(h, { waitUntil: 'domcontentloaded' });
    const page = await p.evaluate(async ({ slug, from, tabs }) => {
      const d = document.querySelector('.vp-doc'), $$ = s => [...d.querySelectorAll(s)], mk = (t, c, x) => { const n = document.createElement(t); if (c) n.className = c; if (x != null) n.textContent = x; return n; };
      const w = document.createTreeWalker(d, NodeFilter.SHOW_COMMENT), dead = []; while (w.nextNode()) dead.push(w.currentNode); dead.forEach(n => n.remove());
      $$('.header-anchor,.sr-only,style,.data-list .controls,.data-list .count').forEach(n => n.remove());
      const code = n => { const name = n.querySelector('.lang')?.textContent || 'text', x = mk('div', 'codeb'); x.dataset.title = name; const t = mk('div', 'cbh'); t.append(mk('span', '', name)); const c = mk('button', 'cpy', 'Copy'); c.setAttribute('type', 'button'); t.append(c); const pre = mk('pre'); pre.append(mk('code', '', n.querySelector('pre').textContent)); x.append(t, pre); return x; };
      $$('.vp-code-group').forEach(n => { const names = [...n.querySelectorAll('.tabs label')].map(l => l.textContent), t = mk('div', 'tabs cg'); [...n.querySelectorAll('.blocks > div')].forEach((c, i) => { const x = code(c); x.dataset.title = names[i]; t.append(x); }); n.replaceWith(t); });
      $$('div[class*=language-]').forEach(n => { if (n.querySelector('pre')) n.replaceWith(code(n)); });
      // The published page holds only the first tab's text, so the others come from the page's Markdown (see TABS)
      $$('.plugin-tabs').forEach(n => { const t = mk('div', 'tabs'); t.innerHTML = '<p>== ' + n.querySelector('button').textContent + '</p>' + n.querySelector('.plugin-tabs--content').innerHTML + (tabs || '<!--lost-->'); n.replaceWith(t); });
      for (const kind of ['info', 'tip', 'warning', 'danger']) $$('.custom-block.' + kind).forEach(n => { n.className = 'callout ' + kind; const t = n.querySelector('.custom-block-title'); if (t) t.className = 'ch'; });
      $$('details').forEach(n => { n.className = 'callout'; });
      $$('.VPFeatures').forEach(n => { const cs = mk('div', 'section-cards'); n.querySelectorAll('.VPFeature').forEach(f => { const a = mk(f.tagName === 'A' ? 'a' : 'div', 'section-card'); if (f.getAttribute('href')) a.setAttribute('href', f.getAttribute('href')); a.append(mk('h3', '', f.querySelector('.title').textContent)); const t = f.querySelector('.details'); if (t) a.append(mk('p', '', t.textContent)); const l = f.querySelector('.link-text-value'); if (l) a.append(mk('p', 'go', l.textContent)); cs.append(a); }); n.replaceWith(cs); });
      $$('a.VPButton').forEach(n => { n.className = 'md-button' + (n.classList.contains('brand') ? ' md-button--primary' : ''); });
      $$('.cb-actions').forEach(n => { n.className = 'acts'; });
      $$('.VPBadge').forEach(n => { n.className = 'badge ' + ({ tip: 'ok', warning: 'wn', danger: 'dg' }[n.classList[1]] || ''); });
      $$('button.sort').forEach(n => n.replaceWith(n.textContent));
      $$('table').forEach(n => { const t = mk('div', 'tw' + (n.closest('.data-list') ? ' find' : '')); n.replaceWith(t); t.append(n); });
      $$('.data-list').forEach(n => n.replaceWith(...n.childNodes));
      $$('iframe').forEach(n => { const u = n.getAttribute('src') || '', y = u.match(/youtube[^/]*\/embed\/([\w-]+)/), a = mk('a', 'md-button', y ? 'Watch the video on YouTube' : 'Open ' + (n.title || 'the page')); a.setAttribute('href', y ? 'https://www.youtube.com/watch?v=' + y[1] : u); n.replaceWith(a); });
      const imgs = [];
      $$('img').forEach(n => { const s = n.getAttribute('src') || ''; if (/clawbio-logo/.test(s)) { n.setAttribute('src', '../logo/rex-final-green.svg'); n.setAttribute('width', 108); n.setAttribute('height', 84); return; } if (/^https?:/.test(s)) { n.replaceWith(n.alt || ''); return; } const f = s.split('/').pop(); imgs.push([new URL(s, 'https://x/ClawBio/' + from).pathname.replace(/^\/ClawBio\//, ''), f]); n.setAttribute('src', 'media/docs/' + f); });
      const own = new Set($$('[id]').map(n => n.id));
      for (const a of $$('a[href]')) { const h = await link(a.getAttribute('href'), slug, from); a.setAttribute('href', h); if (/^https?:/.test(h)) { a.target = '_blank'; a.rel = 'noopener'; } else a.removeAttribute('target'); }
      $$('[id]').forEach(n => { if (n.closest('svg')) return; n.id = `d-${slug}__${n.id}`; }); $$('label[for]').forEach(n => { n.htmlFor = `d-${slug}__${n.htmlFor}`; });
      $$('*').forEach(n => { for (const a of [...n.attributes]) if (/^data-v-|^(dir|tabindex|decoding)$/.test(a.name)) n.removeAttribute(a.name); if (n.getAttribute('class') === '') n.removeAttribute('class'); });
      $$('h1,h2,h3,h4').forEach(n => { n.innerHTML = n.innerHTML.replace(/[\s\u200b]+$/, ''); });
      $$('bdi').forEach(n => n.replaceWith(...n.childNodes));
      return { title: d.querySelector('h1')?.textContent || '', html: d.firstElementChild.innerHTML.trim(), imgs, ids: [...own], classes: [...new Set($$('[class]').filter(n => !n.closest('svg')).map(n => n.className))] };
    }, { slug, from, tabs: TABS[slug] });
    if (page.html.includes('<!--lost-->')) console.log('tabs to fill in', slug);
    for (const [src, f] of page.imgs) { const a = [path.join(R, src), path.join(R, 'docs', src)].find(fs.existsSync); if (a) fs.copyFileSync(a, path.join(MEDIA, f)); else console.log('no picture', slug, src); }
    out.push({ g, label: label || page.title, slug, title: page.title, html: page.html, _c: page.classes });
  }
  await b.close();
  const cls = {}; out.forEach(o => { o._c.forEach(c => (cls[c] ??= []).push(o.slug)); delete o._c; });
  fs.writeFileSync(path.join(DS, 'docs-more.js'), `// Made by tools/docs-from-site.js: the Benchmarks, Events and Community pages.
{const more=${JSON.stringify(out).replace(/<\/script/g, '<\\/script')};
window.DOCS.push(...more);
// Links in docs.js that had no page yet
const to=[[/reference-genome\\.md/,'#d-reference-genome'],[/demo-genome\\.md/,'#d-demo-genome'],[/30x/i,'#d-30x-wgs-workshop'],[/gwas/i,'#d-gwas-workshop'],[/rna/i,'#d-rnaseq-de-workshop'],[/variant interpretation/i,'#d-variant-interpretation-workshop'],[/multiqc/,'../skills/index.html#multiqc-reporter'],[/skill (catalogue|library)/i,'../skills/index.html'],[/^contributing/i,'#d-contributing'],[/genomebook observatory/i,'https://clawbio.ai/docs/presentations/genomebook/demo.html'],[/pubmed examples/i,'${GH}/tree/main/examples'],[/site\\/README/,'${GH}/tree/main/site']];
for(const d of window.DOCS)d.html=d.html.replace(/<a ([^>]*title="Not part of this preview"[^>]*)>([\\s\\S]*?)<\\/a>/g,(m,q,t)=>{let c=(q.match(/class="[^"]*"/)||[''])[0].replace(/ ?\\bext\\b/,'');c=c==='class=""'||!c?'':c+' ';const x=t.replace(/<[^>]+>/g,' ').replace(/\\s+/g,' ').trim(),h=to.find(r=>r[0].test(x))?.[1];return h?'<a '+c+'href="'+h+'"'+(h.startsWith('http')?' target="_blank" rel="noopener"':'')+'>'+t+'</a>':m});
const anchor={'#d-docker__railway-deployment':'#d-railway','#d-railway__gpu-passthrough':'#d-docker__gpu-passthrough','#d-railway__private-cloud-deployment':'#d-private-cloud','#d-private-cloud__docker-deployment':'#d-docker','#d-private-cloud__railway-deployment':'#d-railway'};
for(const d of window.DOCS)for(const k in anchor)d.html=d.html.split('href="'+k+'"').join('href="'+anchor[k]+'"');}
`);
  console.log(out.length, 'pages'); console.log('classes', Object.entries(cls).map(([c, l]) => c + ' ' + l.length + ' ' + l[0]).join('\n')); console.log('still on the old site', left);
})();
