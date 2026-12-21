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
function frameView(v) {
  const f = el('iframe', { title: v.name, src: v.page, allow: 'fullscreen; clipboard-write' });
  if (wire[v.id]) { // wire each new document as soon as it exists, so an early click is not missed
    let done; const look = () => {
      try { const d = f.contentDocument; if (d && d !== done && d.URL !== 'about:blank') { done = d; wire[v.id](f); } }
      catch (e) { console.warn('Links between sections are off:', e); clearInterval(timer); }
    };
    const timer = setInterval(look, 100); f.addEventListener('load', look);
  }
  return el('section', { className: 'view frame' }, f);
}
function setRoute(id, src) { // open a page inside a section
  show(id);
  const f = $('iframe', made[id]);
  if (id === 'skills') { if (f.contentWindow.location.href.includes('/skills/')) f.contentWindow.location.hash = src; else f.src = 'skills/index.html#' + src; }
  else if (id === 'docs') { if (f.contentWindow.location.href.includes('/design-system/')) f.contentWindow.location.hash = 'd-' + src; else f.src = 'design-system/index.html#d-' + src; }
  else { f.src = 'about:blank'; setTimeout(() => { f.src = 'site/index.html#~' + src; }, 30); }
}
function goHome() { // the ClawBio logo opens the top of the home page
  show('home');
  // A section that was hidden cannot scroll until it is laid out, so try for a few frames
  const w = $('iframe', made.home).contentWindow; let left = 10;
  (function up() { w.scrollTo({ top: 0, behavior: 'instant' }); if (left--) requestAnimationFrame(up); })();
}
let skillNames = null;
fetch('skills/skills.json').then(r => r.json()).then(d => { skillNames = new Set((Array.isArray(d) ? d : d.skills || []).map(s => s.n)); }).catch(() => {});
const wire = {
  // Links on the home page open the other sections
  home(f) {
    f.contentDocument.addEventListener('click', e => {
      const a = e.target.closest?.('[data-go]');
      if (!a || e.metaKey || e.ctrlKey) return;
      e.preventDefault();
      const [id, to] = a.dataset.go.split(/:(.*)/);
      setRoute(id, to.replace('?search', ''));
      if (to.endsWith('?search')) { // the docs may still be loading, so wait for their search box
        const f = $('iframe', made.docs); let tries = 100;
        (function open() {
          const d = f.contentDocument;
          if (d?.readyState === 'complete' && d.querySelector('.pal')) d.querySelector('.search').click();
          else if (tries--) setTimeout(open, 100);
        })();
      }
    });
  },
  // The published site's Docs link opens the new docs, and its skill links open the refined Skills section
  site(f) {
    f.contentDocument.addEventListener('click', e => {
      const a = e.target.closest?.('a[href]');
      if (!a || e.metaKey || e.ctrlKey) return;
      const path = new URL(a.href, f.contentWindow.location.href).pathname;
      if (/\/site\/(index\.html)?$/.test(path) && !a.getAttribute('href').startsWith('#')) { e.preventDefault(); e.stopImmediatePropagation(); return goHome(); }
      if (/\/site\/docs\/$/.test(path)) { e.preventDefault(); e.stopImmediatePropagation(); return setRoute('docs', 'start'); }
      const m = path.match(/\/site\/docs\/skills\/(?:([\w-]+)\/?)?$/);
      if (!m || (m[1] && !skillNames?.has(m[1]))) return;
      e.preventDefault(); e.stopImmediatePropagation();
      setRoute('skills', m[1] || '');
    }, true);
  },
  // The Skills page's logo opens Home, and its top menu opens the matching section
  skills(f) {
    const to = { Benchmarks: 'benchmarks/', Events: 'docs/hackathon/', Community: 'docs/community/' };
    f.contentDocument.addEventListener('click', e => {
      if (e.metaKey || e.ctrlKey) return;
      if (e.target.closest?.('a.logo')) { e.preventDefault(); e.stopImmediatePropagation(); return goHome(); }
      const a = e.target.closest?.('.top .nav a');
      const name = a?.textContent.replace(/[^A-Za-z]/g, '');
      if (name !== 'Docs' && !to[name]) return;
      e.preventDefault(); e.stopImmediatePropagation();
      if (name === 'Docs') setRoute('docs', 'start'); else setRoute('site', to[name]);
    }, true);
  },
  // The new docs' logo opens Home, and its top menu opens the matching section
  docs(f) {
    const to = { Benchmarks: 'benchmarks/', Events: 'docs/hackathon/', Community: 'docs/community/' };
    f.contentDocument.addEventListener('click', e => {
      if (e.metaKey || e.ctrlKey) return;
      const a = e.target.closest?.('a.logo, .tnav a'), name = a?.textContent.trim();
      if (!a || name === 'Docs') return;
      e.preventDefault(); e.stopImmediatePropagation();
      if (a.matches('.logo')) goHome(); else if (name === 'Skills') setRoute('skills', ''); else setRoute('site', to[name]);
    }, true);
  },
};

wire['design-system'] = wire.docs; // the same page, opened at the design system part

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
function show(id) {
  const v = VIEWS.find(x => x.id === id) || VIEWS[0];
  if (current === v.id) return;
  current = v.id;
  if (!made[v.id]) {
    let s;
    if (v.page) s = frameView(v);
    else if (v.live) { const host = el('div', { className: 'host' }); s = el('section', { className: 'view live' }, host); }
    else s = el('section', { className: 'view' });
    $('.boot')?.remove();
    stage.append(made[v.id] = s);
    if (v.live) liveInto(s.firstChild, v);
    if (v.build) build[v.build](s);
  }
  for (const k in made) made[k].hidden = k !== v.id;
  [...tabs.children].forEach((a, i) => { if (VIEWS[i] === v) { a.setAttribute('aria-current', 'page'); a.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } else a.removeAttribute('aria-current'); });
  const open = $('#open'); open.hidden = !(v.open || v.live); open.href = v.open || v.live || '#';
  $('#phone').hidden = !v.page && !v.live;
  if (location.hash.slice(1) !== v.id) history.replaceState(null, '', '#' + v.id);
}
$('.brand').addEventListener('click', e => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); goHome(); });
addEventListener('hashchange', () => show(location.hash.slice(1)));
$('#phone').addEventListener('click', e => { const on = document.body.classList.toggle('phone'); e.currentTarget.setAttribute('aria-pressed', on); });
show(location.hash.slice(1));
}
