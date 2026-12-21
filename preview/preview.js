{
const $ = (s, r = document) => r.querySelector(s);
const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
const stage = $('#stage'), tabs = $('#tabs'), made = {};
let current = '';

/* ---------- artifacts shown live (inside claude.ai) or as a link (anywhere else) ---------- */
const embedReady = (async () => { try { return await window.claude?.use?.('embed'); } catch { return null; } })();
function liveInto(host, v) {
  const miss = el('div', { className: 'miss' }, el('h2', { textContent: v.name }), el('p', { textContent: v.note || '' }),
    el('a', { className: 'btn main', href: v.live, target: '_blank', rel: 'noopener', textContent: 'Open ' + v.name.toLowerCase() }));
  host.title = v.name;
  host.append(miss);
  return embedReady.then(e => e?.render?.(host, { server: 'Artifacts', tool: 'render_artifact', input: { slug: v.live } })).catch(() => null);
}

/* ---------- pages in this preview ---------- */
const frameView = v => el('section', { className: 'view frame' }, el('iframe', { title: v.name, src: v.page, allow: 'fullscreen; clipboard-write' }));
// The pages ask for other pages and outside links by message (nav/nav.js), since a framed page cannot open them itself
addEventListener('message', e => {
  const m = e.data?.clawbio, from = Object.values(made).map(s => $('iframe', s)?.contentWindow);
  if (!m || !from.includes(e.source)) return;
  if (m.go in made || VIEWS.some(v => v.id === m.go && v.page)) openPage(m.go, String(m.hash || ''));
  else if (/^https?:\/\//.test(m.open)) { const a = el('a', { href: m.open, target: '_blank', rel: 'noopener' }); document.body.append(a); a.click(); a.remove(); }
});
function openPage(id, hash) {
  if (!made[id]) { const v = VIEWS.find(x => x.id === id); build1({ ...v, page: v.page.split('#')[0] + '#' + hash }); }
  else $('iframe', made[id]).contentWindow.postMessage({ clawbio: { hash } }, '*');
  show(id);
}

/* ---------- Figma ---------- */
// A picture is a file name, or [pack, number] when tools/pack.js joined the files
const packs = {};
const picture = async p => typeof p === 'string' ? 'figma/img/' + p : 'data:image/webp;base64,' + (await (packs[p[0]] ??= fetch('figma/' + p[0]).then(r => r.json())))[p[1]];
const build = {
  figma(root) {
    const find = el('input', { type: 'search', id: 'figma-find', placeholder: 'Find a frame', ariaLabel: 'Find a frame' });
    const page = el('select', { id: 'figma-page', ariaLabel: 'Figma page' });
    const items = el('div', { className: 'items' }), title = el('h2'), pan = el('div', { className: 'pan', tabIndex: 0 });
    const size = {}, seg = el('div', { className: 'seg' });
    for (const s of ['desktop', 'phone']) seg.append(size[s] = el('button', { type: 'button', className: 'btn', textContent: s === 'phone' ? 'Phone' : 'Desktop', onclick: () => { mode = s; draw(); } }));
    const less = el('button', { type: 'button', className: 'btn', textContent: 'Zoom out', onclick: () => zoomBy(1 / 1.25) });
    const more = el('button', { type: 'button', className: 'btn', textContent: 'Zoom in', onclick: () => zoomBy(1.25) });
    const link = el('a', { className: 'btn main', target: '_blank', rel: 'noopener', textContent: 'Open in Figma' });
    root.append(el('div', { className: 'split' }, el('div', { className: 'list' }, el('div', { className: 'find' }, find, page), items),
      el('div', { className: 'canvas' }, el('div', { className: 'bar' }, title, seg, less, more, link), pan)));
    let data, now, mode = 'desktop', zoom = 0;
    const width = () => Math.min(pan.clientWidth - 48, now[mode][1]);
    const zoomBy = k => { const i = $('img', pan); if (!i) return; zoom = Math.max(.15, Math.min(4, zoom * k)); i.style.width = width() * zoom + 'px'; };
    function draw() {
      if (!now[mode]) mode = now.desktop ? 'desktop' : 'phone';
      const [id, w, h, img] = now[mode];
      title.textContent = now.n; zoom = 1;
      for (const s in size) { size[s].disabled = !now[s]; size[s].setAttribute('aria-pressed', s === mode); }
      link.href = `https://www.figma.com/design/${data.files[now.f]}/?node-id=${id.replace(':', '-')}`;
      const has = !!img; less.hidden = more.hidden = !has;
      if (has) { const i = el('img', {  alt: now.n + ', ' + mode, draggable: false }); picture(img).then(u => { i.src = u; }); i.style.width = width() + 'px'; i.style.aspectRatio = w + '/' + h; pan.replaceChildren(i); }
      else pan.replaceChildren(el('div', { className: 'none' }, el('h3', { textContent: `${w} by ${h} ${mode} frame` }), el('p', { textContent: 'This page has no picture in the preview. Open it in Figma to see it.' })));
      pan.scrollTo(0, 0);
      for (const b of items.querySelectorAll('button')) b.dataset.i == data.frames.indexOf(now) ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current');
    }
    function list() {
      const q = find.value.trim().toLowerCase(); items.replaceChildren(); let last = '';
      data.frames.forEach((f, i) => {
        if ((page.value && f.p !== page.value) || (q && !(f.p + ' ' + f.n).toLowerCase().includes(q))) return;
        if (f.p !== last) items.append(el('h3', { textContent: last = f.p }));
        const b = el('button', { type: 'button', textContent: f.n.replace(/ \/ /g, ', '), onclick: () => { now = f; draw(); } });
        b.dataset.i = i; if (f === now) b.setAttribute('aria-current', 'true'); items.append(b);
      });
      if (!last) items.append(el('p', { textContent: 'No frame matches. Try a shorter word.' }));
    }
    let from = null;
    pan.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') { from = [e.clientX + pan.scrollLeft, e.clientY + pan.scrollTop]; pan.classList.add('drag'); pan.setPointerCapture(e.pointerId); } });
    pan.addEventListener('pointermove', e => { if (from) pan.scrollTo(from[0] - e.clientX, from[1] - e.clientY); });
    for (const x of ['pointerup', 'pointercancel']) pan.addEventListener(x, () => { from = null; pan.classList.remove('drag'); });
    pan.addEventListener('wheel', e => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); zoomBy(e.deltaY < 0 ? 1.1 : 1 / 1.1); } }, { passive: false });
    find.addEventListener('input', list); page.addEventListener('change', list);
    fetch('figma/frames.json').then(r => r.json()).then(d => {
      data = d; now = d.frames[0];
      page.append(el('option', { value: '', textContent: `All ${d.frames.length} pages` }), ...[...new Set(d.frames.map(f => f.p))].map(p => el('option', { value: p, textContent: p })));
      list(); draw();
    }).catch(() => { items.textContent = 'The frame list did not load. Reload the page to try again.'; });
  },

  /* ---------- logo ---------- */
  logo(root) {
    const V = { green: ['Green', 'rex-final-green', 36, 28], ink: ['Ink', 'rex-final-ink', 36, 28], shaded: ['Shaded', 'rex-final-shaded', 36, 28], 'head-green': ['Head, green', 'rex-final-head-green', 16, 16], 'head-ink': ['Head, ink', 'rex-final-head-ink', 16, 16] };
    const st = { v: 'green', k: innerWidth < 760 ? 2 : 6, dark: true, word: true };
    const pad = el('div', { className: 'pad' }), ctl = el('div', { className: 'ctl' });
    const group = (name, opts, key, after) => {
      const seg = el('div', { className: 'seg' });
      for (const [val, label] of opts) { const b = el('button', { type: 'button', className: 'btn', textContent: label, onclick: () => { st[key] = val; after?.(val); draw(); } }); b._on = () => st[key] === val; seg.append(b); }
      ctl.append(el('fieldset', {}, el('legend', { textContent: name }), seg));
    };
    group('Version', Object.entries(V).map(([k, x]) => [k, x[0]]), 'v', v => { if (v.endsWith('ink')) st.dark = false; if (v.endsWith('green')) st.dark = true; });
    group('Size', [[1, '1x, for menus'], [2, '2x'], [3, '3x'], [6, '6x'], [10, '10x']], 'k');
    group('Background', [[true, 'Dark'], [false, 'Light']], 'dark');
    group('Wordmark', [[true, 'With name'], [false, 'Mark only']], 'word');
    root.append(el('div', { className: 'logo' }, pad, ctl));
    function draw() {
      const [, file, w, h] = V[st.v];
      pad.style.setProperty('--g', st.dark ? '#0a0a0a' : '#ffffff');
      const lock = el('div', { className: 'lock' }, el('img', { src: `logo/${file}.svg`, width: w * st.k, height: h * st.k, alt: 'ClawBio pixel rex logo' }));
      lock.style.cssText = `gap:${8 * st.k}px;font-size:${18 * st.k}px;color:${st.dark ? '#f8f8f8' : '#0f0f0f'}`;
      if (st.word) lock.append(el('span', { textContent: 'ClawBio' }));
      pad.replaceChildren(lock);
      for (const b of ctl.querySelectorAll('button')) b.setAttribute('aria-pressed', b._on());
    }
    draw();
  },

  /* ---------- studies ---------- */
  studies(root) {
    const pick = el('select', { id: 'study', ariaLabel: 'Study' }, ...STUDIES.map(s => el('option', { value: s.id, textContent: s.name })));
    const note = el('p'), slot = el('div', { className: 'slot' }), kept = {};
    const link = el('a', { className: 'btn', target: '_blank', rel: 'noopener', textContent: 'Open original' });
    root.append(el('div', { className: 'studies' }, el('div', { className: 'bar' }, pick, note, link), slot));
    const go = () => {
      const s = STUDIES.find(x => x.id === pick.value); note.textContent = s.note; link.href = s.live;
      for (const k in kept) kept[k].hidden = k !== s.id;
      if (!kept[s.id]) { const host = el('div', { className: 'host' }); slot.append(kept[s.id] = el('div', { className: 'view live' }, host)); liveInto(host, s); }
    };
    pick.addEventListener('change', go); go();
  },
};

/* ---------- tabs ---------- */
for (const v of VIEWS) tabs.append(el('a', { href: '#' + v.id, textContent: v.name }));
function build1(v) {
  let s;
  if (v.page) s = frameView(v);
  else if (v.live) { const host = el('div', { className: 'host' }); s = el('section', { className: 'view live' }, host); }
  else s = el('section', { className: 'view' });
  $('.boot')?.remove();
  s.hidden = true; stage.append(made[v.id] = s);
  if (v.live) liveInto(s.firstChild, v);
  if (v.build) build[v.build](s);
}
function show(id) {
  const v = VIEWS.find(x => x.id === id) || VIEWS[0];
  if (current === v.id) return;
  current = v.id;
  if (!made[v.id]) build1(v);
  for (const k in made) made[k].hidden = k !== v.id;
  [...tabs.children].forEach((a, i) => { if (VIEWS[i] === v) { a.setAttribute('aria-current', 'page'); } else a.removeAttribute('aria-current'); });
  const open = $('#open'); open.hidden = !(v.open || v.live); open.href = v.open || v.live || '#';
  $('#phone').hidden = !v.page && !v.live;
  if (location.hash.slice(1) !== v.id) history.replaceState(null, '', '#' + v.id);
}
addEventListener('hashchange', () => show(location.hash.slice(1)));
const more = $('#more'), menu = on => { $('#panel').hidden = !on; more.setAttribute('aria-expanded', on); };
more.addEventListener('click', () => menu($('#panel').hidden));
tabs.addEventListener('click', e => { if (e.target.closest('a')) menu(false); });
addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#panel').hidden) { menu(false); more.focus(); } });
addEventListener('pointerdown', e => { if (!e.target.closest('#switch')) menu(false); });
addEventListener('blur', () => menu(false)); // a click inside a framed page
$('#phone').addEventListener('click', e => { const on = document.body.classList.toggle('phone'); e.currentTarget.setAttribute('aria-pressed', on); });
show(location.hash.slice(1));
// Load the main pages early, so the bar stays still when you move between them
setTimeout(() => ['home', 'docs', 'skills'].forEach(id => made[id] || build1(VIEWS.find(v => v.id === id))), 1200);
}
