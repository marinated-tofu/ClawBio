const $ = s => document.querySelector(s), still = matchMedia('(prefers-reduced-motion: reduce)');

/* Links to other parts of the preview. The shell handles the click; on its own the page follows the href. */
for (const a of document.querySelectorAll('[data-go]')) {
  const [id, to] = a.dataset.go.split(/:(.*)/);
  a.href = id === 'skills' ? '../skills/index.html' + (to ? '#' + to : '') : id === 'docs' ? '../design-system/index.html#d-' + to.replace('?search', '') : '../site/index.html#~' + to;
}
for (const a of document.querySelectorAll('a[href^="http"]:not([data-go])')) { a.target = '_blank'; a.rel = 'noopener'; }
const burger = $('.burger'), menu = $('#menu');
burger.onclick = () => burger.setAttribute('aria-expanded', menu.classList.toggle('open'));

/* Prompt box */
const ASKS = [
  { q: 'Check whether warfarin is safe with my genotype file', skill: 'pharmgx-reporter', result: '12 genes called, warfarin flagged, CPIC cited' },
  { q: 'Annotate the variants in sample.vcf against ClinVar', skill: 'vcf-annotator', result: 'report.md and checksums written' },
  { q: 'Is this new prescription safe with my current medicines?', skill: 'prescription-checker', result: '1 interaction to review, sources linked' },
];
let ask = 0, step = 0, shown = '';
const play = i => { ask = i % ASKS.length; step = 0; };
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

/* Halftone helix, from option C */
function runArt(canvas, o) {
  const ctx = canvas.getContext('2d');
  const rm = window.matchMedia('(prefers-reduced-motion: reduce)');
  const cell = o.cell || 12, dpr = Math.min(window.devicePixelRatio || 1, 2);
  const COLS = ['#115629', '#139948', '#48d373', '#abeeb8'];
  const ramp = o.ramp || ' .:-=+*#%@';
  let W = 0, H = 0, cols = 0, rows = 0, buf = null, raf = 0, visible = true, last = 0;
  const t0 = performance.now();
  const size = () => {
    const r = canvas.getBoundingClientRect();
    W = r.width; H = r.height;
    canvas.width = Math.max(1, Math.round(W * dpr)); canvas.height = Math.max(1, Math.round(H * dpr));
    cols = Math.ceil(W / cell); rows = Math.ceil(H / cell); buf = new Float32Array(cols * rows);
  };
  const band = (v) => (v < 0.3 ? 0 : v < 0.55 ? 1 : v < 0.8 ? 2 : 3);
  const draw = (t) => {
    if (!buf) return;
    buf.fill(0);
    o.sample({ cols, rows, cell, W, H, buf, t });
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    if (o.mode === 'dots') {
      for (let b = 0; b < 4; b++) {
        ctx.fillStyle = COLS[b]; ctx.beginPath();
        for (let i = 0; i < buf.length; i++) {
          const v = buf[i]; if (v < 0.06 || band(v) !== b) continue;
          const x = (i % cols) * cell + cell / 2, y = ((i / cols) | 0) * cell + cell / 2, r = Math.min(0.5, v * 0.55) * cell;
          ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, 6.2832);
        }
        ctx.fill();
      }
    } else {
      ctx.font = '500 ' + Math.round(cell * 1.02) + 'px Geist, Inter, monospace';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      for (let b = 0; b < 4; b++) {
        ctx.fillStyle = COLS[b];
        for (let i = 0; i < buf.length; i++) {
          const v = buf[i]; if (v < 0.06 || band(v) !== b) continue;
          const ch = ramp[Math.min(ramp.length - 1, Math.max(1, Math.round(v * (ramp.length - 1))))];
          ctx.fillText(ch, (i % cols) * cell + cell / 2, ((i / cols) | 0) * cell + cell / 2);
        }
      }
    }
  };
  const loop = (now) => {
    raf = requestAnimationFrame(loop);
    if (!visible || now - last < 33) return;
    last = now; draw(((now - t0) / 1000) * (o.speed || 1) + (o.still || 0));
  };
  const start = () => { cancelAnimationFrame(raf); if (rm.matches) draw(o.still || 0); else raf = requestAnimationFrame(loop); };
  size(); start();
  const ro = new ResizeObserver(() => { size(); if (rm.matches) draw(o.still || 0); }); ro.observe(canvas);
  const io = new IntersectionObserver((es) => { visible = es[0].isIntersecting; }); io.observe(canvas);
  rm.addEventListener('change', start);
  return () => { cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); rm.removeEventListener('change', start); };
}

function helix(p) {
  const seeds = []; let s = 7;
  const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647 - 0.5; };
  for (let i = 0; i < 997; i++) seeds.push([rnd(), rnd(), rnd()]);
  return (g) => {
    const { cols, rows, cell, W, H, buf, t } = g;
    const L = (p.axis === 'h' ? W : H) * p.len, R = Math.min(W, H) * p.radius;
    const ca = Math.cos((p.tilt * Math.PI) / 180), sa = Math.sin((p.tilt * Math.PI) / 180);
    const cx = W * p.cx, cy = H * p.cy, spin = t * (p.spin || 0.5);
    const put3 = (u, x3, z, v) => {
      const a = u * L; let X, Y;
      if (p.axis === 'h') { X = a; Y = x3; } else { X = x3; Y = a; }
      const x = cx + X * ca - Y * sa, y = cy + X * sa + Y * ca;
      const c = (x / cell) | 0, r = (y / cell) | 0;
      if (c < 0 || r < 0 || c >= cols || r >= rows) return;
      const fade = Math.min(1, (0.5 - Math.abs(u)) / 0.08);
      const val = v * (0.4 + 0.6 * ((z / R + 1) / 2)) * Math.max(0, fade);
      const i = r * cols + c; if (val > buf[i]) buf[i] = val;
    };
    const N = Math.round((L / cell) * (p.density || 7)), tw = p.turns * 6.2832;
    for (let i = 0; i < N; i++) {
      const u = i / N - 0.5, ang = u * tw + spin;
      for (let k = 0; k < 2; k++) {
        const a = ang + k * Math.PI;
        put3(u, Math.cos(a) * R, Math.sin(a) * R, 1);
        for (let m = 0; m < (p.cloud || 0); m++) {
          const sd = seeds[(i * 7 + m * 13 + k * 3) % seeds.length];
          const rr = R * (1 + sd[2] * 0.5), aa = a + sd[1] * 0.6;
          put3(u + sd[0] * 0.012, Math.cos(aa) * rr, Math.sin(aa) * rr, 0.5 + sd[0]);
        }
      }
    }
    const rungs = Math.round(p.turns * 10);
    for (let j = 0; j < rungs; j++) {
      const u = (j + 0.5) / rungs - 0.5, ang = u * tw + spin;
      const x1 = Math.cos(ang) * R, z1 = Math.sin(ang) * R;
      for (let m = 1; m < 10; m++) { const f = m / 10; put3(u, x1 * (1 - 2 * f), z1 * (1 - 2 * f), 0.62); }
    }
  };
}
runArt($('#helix'), { cell: 12, speed: 1, still: 5, sample: helix({ axis: 'h', tilt: -6, turns: 5.5, radius: 0.24, len: 1.15, cx: 0.5, cy: 0.5, cloud: 2, spin: 0.5 }) });
