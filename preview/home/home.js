const $ = s => document.querySelector(s), still = matchMedia('(prefers-reduced-motion: reduce)');

/* Prompt box */
const ASKS = [
  { q: 'Check whether warfarin is safe with my genotype file', skill: 'pharmgx-reporter', result: '12 genes called, warfarin flagged, CPIC cited' },
  { q: 'Annotate the variants in sample.vcf against ClinVar', skill: 'vcf-annotator', result: 'report.md and checksums written' },
  { q: 'Is this new prescription safe with my current medicines?', skill: 'prescription-checker', result: '1 interaction to review, sources linked' },
];
let ask = 0, step = 0, shown = '';
const play = i => { ask = i % ASKS.length; step = 0; nextAgent(); };
// The skills run in any of these, so the box never settles on one
const AGENTS = ['Claude Code', 'Codex', 'Cursor', 'VS Code', 'Zed'];
let agent = -1;
const nextAgent = () => { const n = AGENTS[agent = (agent + 1) % AGENTS.length]; $('#agent').textContent = 'in ' + n; $('#agent').setAttribute('aria-label', `Shown in ${n}. Show another agent`); };
$('#agent').onclick = nextAgent; nextAgent();
$('#run').onclick = () => play(ask + 1);
$('#attach').onclick = () => play(1);
setInterval(() => {
  const a = ASKS[ask];
  step = still.matches ? a.q.length + 40 : step + 1;
  const done = step > a.q.length + 12, key = ask + '/' + Math.min(a.q.length, step) + done;
  if (key !== shown) {
    shown = key;
    $('#typed').textContent = a.q.slice(0, step);
    $('#ran').replaceChildren();
    if (done) $('#ran').append(Object.assign(document.createElement('i'), { textContent: '✓' }), 'Ran ', Object.assign(document.createElement('b'), { textContent: a.skill }), ' · ' + a.result);
  }
  if (!still.matches && step > a.q.length + 120) play(ask + 1);
}, 38);

/* Install tabs and copy buttons */
const INSTALL = ['pip install clawbio\nclawbio run pharmgx --demo', 'conda install -c bioconda clawbio', '/plugin marketplace add ClawBio/ClawBio\n/plugin install clawbio', 'git clone https://github.com/ClawBio/ClawBio\ncp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/'];
const tabs = [...document.querySelectorAll('[role=tab]')];
const pick = i => { tabs.forEach((t, j) => { t.setAttribute('aria-selected', i === j); t.tabIndex = i === j ? 0 : -1; }); $('#install').textContent = INSTALL[i]; };
tabs.forEach((t, i) => { t.onclick = () => pick(i); t.onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { const n = (i + d + tabs.length) % tabs.length; pick(n); tabs[n].focus(); } }; });
pick(0);
for (const b of document.querySelectorAll('.copy')) b.onclick = async () => {
  try { await navigator.clipboard.writeText(b.parentNode.querySelector('pre').textContent); b.textContent = 'Copied'; }
  catch { getSelection().selectAllChildren(b.parentNode.querySelector('pre')); b.textContent = 'Selected'; }
  setTimeout(() => { b.textContent = 'Copy'; }, 1600);
};

/* The helix: a double strand in real perspective, small and far on the left, large and near on the right.
   It leaves by the sides only, steps back from the words, and opens up around the pointer. */
(() => {
  const cv = $('#helix'), hero = cv.parentNode, ctx = cv.getContext('2d'), TAU = Math.PI * 2;
  const DARK = ['#0d3d1f', '#137738', '#48d373', '#abeeb8', '#f0fff4'], LIGHT = ['#d3f3da', '#9fdcb0', '#48b56b', '#137738', '#0b4a22'];
  const RAMP = '.:-=+*#%@', PAIRS = ['AT', 'CG', 'TA', 'GC'];
  let W = 0, H = 0, cell = 12, cols = 0, rows = 0, val, near, chr, calm, raf = 0, last = 0, px = -1e4, py = -1e4, pull = 0;
  const noise = Array.from({ length: 997 }, (_, i) => { const x = Math.sin(i * 127.1 + 3) * 43758.5453; return x - Math.floor(x) - .5; });
  const size = () => {
    const box = hero.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2);
    W = box.width; H = box.height; cell = W < 700 ? 9 : 12;
    cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    cols = Math.ceil(W / cell); rows = Math.ceil(H / cell);
    val = new Float32Array(cols * rows); near = new Float32Array(cols * rows); chr = new Array(cols * rows); calm = new Float32Array(cols * rows).fill(1);
    const words = [...hero.querySelectorAll('h1>span,.lead,.ask,.acts .btn')].map(e => e.getBoundingClientRect());
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const x = (c + .5) * cell + box.left, y = (r + .5) * cell + box.top;
      let d = 1e9; for (const w of words) d = Math.min(d, Math.hypot(Math.max(w.left - x, 0, x - w.right), Math.max(w.top - y, 0, y - w.bottom)));
      calm[r * cols + c] = Math.max(0, Math.min(1, (d - 14) / 50));
    }
  };
  const draw = t => {
    const phone = W < 700, wide = Math.min(1.25, Math.max(.8, H / 760));
    const A = phone ? { x: -.06 * W, y: H - 62, r: 22 } : { x: -.03 * W, y: H - 74 * wide, r: 40 * wide };
    const B = phone ? { x: 1.08 * W, y: H - 108, r: 70 } : { x: 1.04 * W, y: H * .6, r: 185 * wide };
    const dx = B.x - A.x, dy = B.y - A.y, len = Math.hypot(dx, dy), nx = -dy / len, ny = dx / len;
    val.fill(0); near.fill(-9); chr.fill('');
    // s runs evenly along the strand in space; on screen the near end stretches out, as it would through a lens
    const za = 1 / A.r, zb = 1 / B.r, turns = phone ? 3.5 : 5;
    const put = (s, off, deep, v, ch) => {
      const z = za + (zb - za) * s, r = 1 / z, k = s * zb / z; // k: how far along the line on the screen
      const lens = 1 + deep * .16, o = off * r * lens;
      let x = A.x + dx * k + nx * o, y = A.y + dy * k + ny * o;
      if (pull > .01) { const a = x - px, b = y - py, d = Math.hypot(a, b) || 1, f = Math.max(0, 1 - d / 120) ** 2 * 46 * pull; x += a / d * f; y += b / d * f; }
      const c = x / cell | 0, q = y / cell | 0; if (c < 0 || q < 0 || c >= cols || q >= rows || x < 0 || y < 0) return;
      const i = q * cols + c, light = v * (.34 + .66 * (deep + 1) / 2) * (.42 + .58 * Math.min(1, r / B.r * 1.5)) * calm[i];
      if (deep > near[i] + .25 || light > val[i] && deep > near[i] - .25) { near[i] = deep; val[i] = light; chr[i] = ch || ''; }
    };
    const spin = t * .55, n = Math.round(W / cell * 9);
    for (let j = 0; j < n; j++) {
      const s = j / n, a = s * turns * TAU - spin, r = 1 / (za + (zb - za) * s), fat = 2 + Math.round(r / 26);
      for (let k = 0; k < 2; k++) for (let m = 0; m < fat; m++) {
        const e = noise[(j * 7 + m * 131 + k * 17) % 997], g = noise[(j * 13 + m * 57 + k * 5) % 997], b = a + k * 2.5 + g * .34;
        put(s + e * .004, Math.sin(b) * (1 + e * .16), Math.cos(b), m ? .72 + e * .5 : 1);
      }
    }
    const rungs = turns * 10;
    for (let j = 0; j < rungs; j++) {
      const s = (j + .5) / rungs, a = s * turns * TAU - spin, y1 = Math.sin(a), y2 = Math.sin(a + 2.5), z1 = Math.cos(a), z2 = Math.cos(a + 2.5), pair = PAIRS[j * 7 % 4];
      const steps = Math.max(4, Math.round(Math.abs(y2 - y1) / (za + (zb - za) * s) / cell));
      for (let m = 1; m < steps; m++) { const f = m / steps; put(s, y1 + (y2 - y1) * f, (z1 + (z2 - z1) * f) * .8, .62, pair[f < .5 ? 0 : 1]); }
    }
    const INK = document.documentElement.dataset.theme === 'light' ? LIGHT : DARK;
    ctx.clearRect(0, 0, W, H); ctx.font = `500 ${cell}px "Geist Mono",ui-monospace,monospace`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    for (let b = 0; b < 5; b++) {
      ctx.fillStyle = INK[b];
      for (let i = 0; i < val.length; i++) {
        const v = val[i]; if (v < .05 || Math.min(4, v * 5.2 | 0) !== b) continue;
        ctx.fillText(chr[i] || RAMP[Math.min(8, v * 9 | 0)], (i % cols + .5) * cell, ((i / cols | 0) + .5) * cell);
      }
    }
  };
  let over = false, seen = true;
  const loop = now => { raf = requestAnimationFrame(loop); if (!seen || now - last < 33) return; last = now; pull += ((over ? 1 : 0) - pull) * .12; draw(now / 1000); };
  const start = () => { cancelAnimationFrame(raf); if (still.matches) draw(2); else raf = requestAnimationFrame(loop); };
  hero.addEventListener('pointermove', e => { if (e.pointerType === 'touch') return; const b = cv.getBoundingClientRect(); px = e.clientX - b.left; py = e.clientY - b.top; over = true; });
  hero.addEventListener('pointerleave', () => { over = false; });
  const fit = () => { size(); draw(still.matches ? 2 : performance.now() / 1000); };
  new ResizeObserver(fit).observe(hero); document.fonts?.ready.then(fit);
  new IntersectionObserver(e => { seen = e[0].isIntersecting; }).observe(hero);
  new MutationObserver(() => { if (still.matches) draw(2); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  still.addEventListener('change', start); size(); start();
})();

/* Evidence sources. Each one is read by the skill it links to: the address is in that skill's code. */
(() => {
  const SOURCES = [
    ['CPIC', 'Dosing by genotype', 'pill', 'pharmgx-reporter'], ['ClinVar', 'What a variant means', 'dna', 'vcf-annotator'], ['gnomAD', 'How common a variant is', 'crowd', 'vcf-annotator'], ['PubMed', 'Published research', 'paper', 'pubmed-summariser'], ['GWAS Catalog', 'Variants linked to traits', 'peaks', 'gwas-catalog-region-fetch'],
    ['UniProt', 'What a protein does', 'fold', 'omics-target-evidence-mapper'], ['PGS Catalog', 'Published risk scores', 'peaks', 'gwas-prs'], ['ClinicalTrials.gov', 'Trials that are open now', 'flask', 'clinical-trial-finder'], ['GEO', 'Gene expression datasets', 'grid', 'geo-fetch'], ['1000 Genomes', 'DNA from 26 populations', 'crowd', 'ld-1000g-region-compute'],
    ['ClinPGx', 'Genes and medicines, once PharmGKB', 'pill', 'clinpgx'], ['Ensembl', 'The annotated genome', 'dna', 'variant-annotation'], ['Open Targets', 'Genes worth a drug', 'flask', 'omics-target-evidence-mapper'], ['GTEx', 'Gene activity by tissue', 'grid', 'gwas-lookup'], ['bioRxiv', 'Preprints', 'paper', 'lit-synthesizer'],
    ['FinnGen', 'Health and DNA in Finland', 'crowd', 'gwas-lookup'], ['PRIDE', 'Proteomics datasets', 'fold', 'pride-fetch'], ['eQTL Catalogue', 'Variants that switch genes', 'peaks', 'eqtl-catalogue-region-fetch'], ['ENA', 'Raw sequencing reads', 'dna', 'ena-fetch'], ['ArrayExpress', 'Functional genomics studies', 'grid', 'arrayexpress-fetch'],
  ];
  // 9 by 9 pixels, one string a row
  const ART = {
    pill: '.....###.|....#...#|...##...#|..####..#|.######.#|########.|#######..|######...|.####....', dna: '#.......#|##.....##|.##.#.##.|..##.##..|...###...|..##.##..|.##.#.##.|##.....##|#.......#',
    crowd: '.........|..#...#..|.###.###.|..#...#..|.........|.###.###.|#########|#########|#########', paper: '.######..|.#....##.|.#.##.###|.#......#|.#.####.#|.#......#|.#.####.#|.#......#|.########',
    peaks: '.....#...|.....#...|..#..#...|..#..#..#|..#.##..#|#.#.##.##|#####.###|#########|#########', fold: '.####....|#....#...|#.##.#...|#.#..#...|#.####.#.|#.....#.#|.####.#.#|.....#..#|......##.',
    flask: '..#####..|...#.#...|...#.#...|..#...#..|..#...#..|.#..#..#.|.#######.|#########|#########', grid: '##.##.##.|##.##.##.|.........|##....##.|##....##.|.........|...##.##.|...##.##.|.........',
  };
  const pic = k => `<svg viewBox="0 0 9 9" width="27" height="27" shape-rendering="crispEdges" aria-hidden="true"><path fill="currentColor" d="${ART[k].split('|').map((r, y) => [...r].map((c, x) => c === '#' ? `M${x} ${y}h1v1h-1z` : '').join('')).join('')}"/></svg>`;
  const item = ([n, d, k, s]) => `<li><a href="../skills/index.html#${s}">${pic(k)}<span><b>${n}</b>${d}</span></a></li>`;
  document.querySelector('.belts').innerHTML = [SOURCES.slice(0, 10), SOURCES.slice(10)].map(r => { const l = r.map(item).join(''); return `<div class="belt"><ul>${l}</ul><ul class="copy2" aria-hidden="true">${l}</ul></div>`; }).join('');
  for (const a of document.querySelectorAll('.copy2 a')) a.tabIndex = -1; // the second set only fills the loop
})();
