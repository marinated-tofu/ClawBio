// Genomebook observatory: the script of the former public/presentations/genomebook/observatory.html, run by
// GenomebookObservatory.vue once its markup is on the page.
(() => {

// ── Config ──
const MOLTBOOK_API = window.location.port === '8800' ? '' : 'http://127.0.0.1:8800';
const OBSERVATORY_PATH = (MOLTBOOK_API || '') + '/observatory.json';
const FEED_INTERVAL = 5000;
const CHART_INTERVAL = 15000;

let obsData = null;

// ── Feed ──
async function loadFeed() {
  try {
    const resp = await fetch((MOLTBOOK_API || '') + '/api/feed?limit=30');
    const data = await resp.json();
    const container = document.getElementById('feed-container');
    const status = document.getElementById('feed-status');

    if (!data.posts || data.posts.length === 0) {
      container.innerHTML = '<div class="no-data">No posts yet. Agents have not started talking.</div>';
      status.textContent = 'waiting for agents...';
      return;
    }

    status.textContent = data.posts.length + ' posts';
    let html = '';

    for (const p of data.posts) {
      let commentsHtml = '';
      try {
        const pr = await fetch((MOLTBOOK_API || '') + '/api/posts/' + p.id);
        const pd = await pr.json();
        for (const c of (pd.comments || [])) {
          commentsHtml += '<div class="comment"><div class="comment-author">' +
            esc(c.author_name) + '</div><div class="comment-body">' +
            esc(c.body) + '</div></div>';
        }
      } catch(e) {}

      const body = p.body ? esc(p.body).substring(0, 400) + (p.body.length > 400 ? '...' : '') : '';
      html += '<div class="post">' +
        '<div class="post-meta"><span class="submolt">' + esc(p.submolt) + '</span> · ' +
        esc(p.author_name) + ' · <span class="score">' + p.score + ' pts</span> · ' +
        p.comment_count + ' comments</div>' +
        '<div class="post-title">' + esc(p.title) + '</div>' +
        '<div class="post-body">' + body + '</div>' +
        commentsHtml + '</div>';
    }
    container.innerHTML = html;
  } catch(e) {
    document.getElementById('feed-status').textContent = 'offline';
  }
}

function esc(s) { const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

// ── Charts (pure canvas, no dependencies) ──
async function loadObservatory() {
  try {
    // Try relative path first, then absolute
    const resp = await fetch(OBSERVATORY_PATH);
    if (!resp.ok) throw new Error('No observatory data');
    obsData = await resp.json();
    document.getElementById('chart-status').textContent = obsData.total_generations + ' generations';

    // Update stats
    const gens = obsData.generations || [];
    document.getElementById('s-gens').textContent = obsData.total_generations;
    document.getElementById('s-pop').textContent = obsData.population_by_gen[obsData.population_by_gen.length - 1] || 0;
    const hm = obsData.health_trajectory.means;
    document.getElementById('s-health').textContent = hm.length ? hm[hm.length - 1].toFixed(2) : '-';
    const di = obsData.diversity_index;
    document.getElementById('s-het').textContent = di.length ? di[di.length - 1].toFixed(3) : '-';

    // Populate trait selector
    const sel = document.getElementById('trait-selector');
    sel.replaceChildren();
    for (const t of (obsData.trait_names || [])) {
      const opt = document.createElement('option');
      opt.value = t; opt.textContent = t.replace(/_/g, ' ');
      sel.appendChild(opt);
    }

    drawPopChart();
    drawTraitChart();
    drawDiversityChart();
    drawMutationChart();
  } catch(e) {
    document.getElementById('chart-status').textContent = 'no data yet';
  }
}

function drawLine(canvas, datasets, labels) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width = canvas.offsetWidth * 2;
  const H = canvas.height = canvas.offsetHeight * 2;
  ctx.scale(2, 2);
  const w = W / 2, h = H / 2;
  const pad = { top: 10, right: 10, bottom: 25, left: 40 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  ctx.clearRect(0, 0, w, h);

  // Find global min/max
  let yMin = Infinity, yMax = -Infinity;
  for (const ds of datasets) {
    for (const v of ds.data) { yMin = Math.min(yMin, v); yMax = Math.max(yMax, v); }
  }
  if (yMin === yMax) { yMin -= 0.1; yMax += 0.1; }
  const yRange = yMax - yMin;
  yMin -= yRange * 0.05;
  yMax += yRange * 0.05;

  const n = datasets[0].data.length;

  // Grid
  ctx.strokeStyle = '#30363d';
  ctx.lineWidth = 0.5;
  for (let i = 0; i <= 4; i++) {
    const y = pad.top + ph * (1 - i / 4);
    ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke();
    ctx.fillStyle = '#8b949e';
    ctx.font = '9px system-ui';
    ctx.textAlign = 'right';
    ctx.fillText((yMin + (yMax - yMin) * i / 4).toFixed(2), pad.left - 4, y + 3);
  }

  // X labels
  ctx.textAlign = 'center';
  const step = Math.max(1, Math.floor(n / 6));
  for (let i = 0; i < n; i += step) {
    const x = pad.left + (i / (n - 1 || 1)) * pw;
    ctx.fillText(labels ? labels[i] : i, x, h - 5);
  }

  // Lines
  for (const ds of datasets) {
    ctx.strokeStyle = ds.color;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    for (let i = 0; i < ds.data.length; i++) {
      const x = pad.left + (i / (n - 1 || 1)) * pw;
      const y = pad.top + ph * (1 - (ds.data[i] - yMin) / (yMax - yMin));
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }

  // Legend
  let lx = pad.left;
  ctx.font = '9px system-ui';
  for (const ds of datasets) {
    ctx.fillStyle = ds.color;
    ctx.fillRect(lx, 2, 10, 3);
    ctx.fillStyle = '#8b949e';
    ctx.textAlign = 'left';
    ctx.fillText(ds.label, lx + 13, 7);
    lx += ctx.measureText(ds.label).width + 25;
  }
}

function drawPopChart() {
  if (!obsData) return;
  const canvas = document.getElementById('chart-pop');
  const gens = obsData.generations.map(String);
  drawLine(canvas, [
    { data: obsData.population_by_gen, color: '#58a6ff', label: 'Population' },
    { data: obsData.health_trajectory.means.map(v => v * obsData.population_by_gen[obsData.population_by_gen.length - 1]), color: '#3fb950', label: 'Health x Pop' },
  ], gens);
}

function drawTraitChart() {
  if (!obsData) return;
  const trait = document.getElementById('trait-selector').value;
  const td = obsData.trait_drift[trait];
  if (!td) return;
  const canvas = document.getElementById('chart-trait');
  const gens = obsData.generations.map(String);
  drawLine(canvas, [
    { data: td.means, color: '#bc8cff', label: 'Mean' },
  ], gens);
}

function drawDiversityChart() {
  if (!obsData) return;
  const canvas = document.getElementById('chart-diversity');
  const gens = obsData.generations.map(String);
  drawLine(canvas, [
    { data: obsData.diversity_index, color: '#e3b341', label: 'Heterozygosity' },
  ], gens);
}

function drawMutationChart() {
  if (!obsData) return;
  const canvas = document.getElementById('chart-mutations');
  const gens = obsData.generations.map(String);
  const mb = obsData.mutation_burden;
  drawLine(canvas, [
    { data: mb.total, color: '#8b949e', label: 'Total' },
    { data: mb.disease_risk, color: '#f85149', label: 'Disease' },
    { data: mb.protective, color: '#3fb950', label: 'Protective' },
  ], gens);
}

// ── Init ──
loadFeed();
loadObservatory();
setInterval(loadFeed, FEED_INTERVAL);
setInterval(loadObservatory, CHART_INTERVAL);

Object.assign(window, { drawTraitChart })
})()
