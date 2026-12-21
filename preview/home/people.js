/* The herd and the race: one rex for each contributor, from people.json (see tools/people.sh) */
(async () => {
  const pen = document.querySelector('.pen'), bar = document.querySelector('.penbar p'), race = document.querySelector('.race ol');
  const { asOf, people } = await fetch('people.json').then(r => r.json());
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  // from MAINTAINERS.md
  const ROLE = { manuelcorpas: 'Lead maintainer', camlloyd: 'Maintainer', 'jaymoore-research': 'Repository admin' };
  const el = (tag, cls, html = '') => { const e = document.createElement(tag); e.className = cls; e.innerHTML = html; return e; };
  const rex = crown => `<svg class="rx" viewBox="0 0 144 112" shape-rendering="crispEdges" aria-hidden="true"><g fill="currentColor"><path d="M88 0h48v4h-48zM84 4h56v4h-56zM80 8h20v4h-20zM108 8h36v4h-36zM80 12h20v4h-20zM108 12h36v4h-36zM80 16h20v4h-20zM108 16h36v4h-36zM80 20h64v4h-64zM80 24h48v4h-48zM80 28h36v4h-36zM80 32h56v4h-56zM84 36h48v4h-48zM80 40h36v4h-36zM76 44h36v4h-36zM72 48h40v4h-40zM68 52h48v4h-48zM60 56h56v4h-56zM52 60h76v4h-76zM44 64h88v4h-88zM36 68h84v4h-84zM124 68h8v4h-8zM28 72h92v4h-92zM20 76h96v4h-96zM12 80h100v4h-100zM8 84h32v4h-32zM48 84h64v4h-64zM0 88h20v4h-20zM56 88h52v4h-52zM60 92h44v4h-44z"/><path class="la" d="M60 96h16v4h-16zM60 100h12v4h-12zM60 104h12v4h-12zM52 108h24v4h-24z"/><path class="lb" d="M88 96h16v4h-16zM88 100h12v4h-12zM88 104h12v4h-12zM88 108h24v4h-24z"/></g><path class="pup" d="M100 8h8v12h-8z"/><path class="eye" d="M100 8h4v4h-4z"/>${crown ? '<path class="crown" d="M92-24h8v8h8v-8h8v8h8v-8h8v20h-40z"/>' : ''}</svg>`;
  const SNACK = '<svg viewBox="0 0 18 24" shape-rendering="crispEdges"><path fill="var(--gold)" d="M0 0h4v4h-4zM4 4h4v4h-4zM10 10h4v4h-4zM14 14h4v4h-4zM14 18h4v6h-4z"/><path fill="var(--pi)" d="M14 0h4v4h-4zM10 4h4v4h-4zM7 7h4v4h-4zM4 10h4v4h-4zM0 14h4v4h-4zM0 18h4v6h-4zM4 1h10v2h-10zM4 15h10v2h-10zM4 20h10v2h-10z"/></svg>';
  const HEART = '<svg viewBox="0 0 28 24" shape-rendering="crispEdges"><path fill="#ff7a85" d="M4 0h8v4h4v-4h8v4h4v8h-4v4h-4v4h-4v4h-4v-4h-4v-4h-4v-4h-4v-8h4z"/></svg>';
  const commits = n => n.toLocaleString('en') + (n === 1 ? ' commit' : ' commits');
  const day = new Date(asOf + 'T12:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
  document.querySelector('.src').textContent = `${people.length} people with commits on the main branch, counted by GitHub up to ${day}. Bots are left out.`;

  /* Herd */
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const SHADES = ['var(--pa)', 'color-mix(in srgb,var(--pa) 78%,var(--pi))', 'color-mix(in srgb,var(--pa) 72%,#000)', 'color-mix(in srgb,var(--pa) 55%,var(--pi))'];
  const tag = el('span', 'tag'); tag.hidden = true;
  let W = 0, H = 0, held = null, snack = null;
  const herd = people.map(([name, n], i) => {
    const small = innerWidth < 700 ? .72 : 1, w = Math.round((n > 500 ? 116 : n > 50 ? 78 : n > 20 ? 62 : n > 5 ? 48 : n > 1 ? 38 : 30) * small);
    const b = el('button', '', `<div class="turn"><div class="jump">${rex(ROLE[name])}</div></div>`);
    b.type = 'button'; b.style.setProperty('--w', w + 'px'); b.style.setProperty('--c', SHADES[i % 4]);
    b.setAttribute('aria-label', `${name}, ${commits(n)}`);
    const r = { name, n, b, w, h: w * 112 / 144, turn: b.firstChild, jump: b.querySelector('.jump'), x: 0, y: 0, tx: 0, ty: 0, wait: rnd() * 5, sp: 22 + rnd() * 20, dir: rnd() < .5 ? -1 : 1, going: false };
    b.onpointerenter = b.onfocus = () => { held = r; tag.textContent = name; tag.hidden = false; walk(r, false); place(r); };
    b.onpointerleave = b.onblur = () => { if (held === r) { held = null; tag.hidden = true; place(r); } };
    b.onclick = e => { e.stopPropagation(); hop(r); meet(r); };
    return r;
  });
  const spot = r => { r.tx = r.w / 2 + rnd() * (W - r.w); r.ty = Math.max(r.h + 34, H * .34) + rnd() * (H - 14 - Math.max(r.h + 34, H * .34)); };
  const walk = (r, on) => { if (r.going !== on) { r.going = on; r.b.classList.toggle('run', on); } };
  const place = r => {
    r.b.style.transform = `translate(${(r.x - r.w / 2).toFixed(1)}px,${(r.y - r.h).toFixed(1)}px)`;
    r.b.style.zIndex = held === r ? 9000 : Math.round(r.y);
    r.turn.classList.toggle('flip', r.dir < 0);
    if (held === r) tag.style.transform = `translate(${Math.max(4, Math.min(W - tag.offsetWidth - 4, r.x - tag.offsetWidth / 2))}px,${Math.max(4, r.y - r.h - 30 - (ROLE[r.name] ? r.w * .17 : 0))}px)`;
  };
  const again = (e, c) => { e.classList.remove(c); void e.offsetWidth; e.classList.add(c); };
  const hop = r => { again(r.jump, 'hop'); const h = el('span', 'bit heart', HEART); h.style.transform = `translate(${r.x - 9}px,${r.y - r.h - 22}px)`; pen.append(h); setTimeout(() => h.remove(), 900); };
  const meet = r => {
    const a = el('a', ''); a.href = 'https://github.com/' + r.name; a.textContent = 'View on GitHub';
    const b = el('b', ''); b.textContent = r.name;
    bar.replaceChildren(b, ` · ${commits(r.n)}${ROLE[r.name] ? ' · ' + ROLE[r.name] : ''} `, a);
  };
  const drop = (x, y) => {
    if (snack) snack.e.remove();
    x = Math.max(20, Math.min(W - 20, x)); y = Math.max(H * .4, Math.min(H - 12, y));
    const e = el('span', 'bit snack', SNACK); e.style.transform = `translate(${x - 9}px,${y - 22}px)`; pen.append(e);
    snack = { e, x, y };
    const near = [...herd].sort((a, b) => Math.hypot(a.x - x, a.y - y) - Math.hypot(b.x - x, b.y - y)).slice(0, 14);
    if (still.matches) { eat(near[0]); return; }
    near.forEach((r, i) => { r.hungry = true; r.wait = .3 + i * .03; r.tx = x + (r.x < x ? -1 : 1) * r.w * .42; r.ty = Math.min(H - 6, y + 2); });
  };
  const eat = r => {
    snack.e.remove(); snack = null; hop(r); meet(r); bar.prepend('Eaten by ');
    herd.forEach(o => { if (o.hungry) { o.hungry = false; o.wait = .8 + rnd() * 2; o.tx = o.x; o.ty = o.y; } });
  };
  pen.onclick = e => { const b = pen.getBoundingClientRect(); drop(e.clientX - b.left, e.clientY - b.top); };
  document.querySelector('.penbar button').onclick = () => drop(W * (.15 + Math.random() * .7), H * (.5 + Math.random() * .45));
  const size = () => {
    const w = pen.clientWidth, h = pen.clientHeight; if (!w || (w === W && h === H)) return;
    const first = !W, k = w / (W || w); W = w; H = h;
    for (const r of herd) { if (first) { spot(r); r.x = r.tx; r.y = r.ty; } else { r.x *= k; r.tx *= k; } place(r); }
  };
  pen.append(...herd.map(r => r.b), tag); size(); new ResizeObserver(size).observe(pen);
  let last = 0, raf = 0;
  const tick = now => {
    raf = requestAnimationFrame(tick);
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    for (const r of herd) {
      if (held === r && !r.hungry) continue;
      if (r.wait > 0) { r.wait -= dt; if (r.wait <= 0 && !r.hungry) spot(r); continue; }
      const dx = r.tx - r.x, dy = r.ty - r.y, d = Math.hypot(dx, dy), step = (r.hungry ? 190 + r.sp : r.sp) * dt;
      if (d <= step + 1) { walk(r, false); if (r.hungry && snack) { eat(r); continue; } r.wait = 1 + rnd() * 6; continue; }
      walk(r, true); if (Math.abs(dx) > 2) r.dir = Math.sign(dx);
      r.x += dx / d * step; r.y += dy / d * step; place(r);
    }
  };
  const go = on => { cancelAnimationFrame(raf); if (on && !still.matches) { last = performance.now(); raf = requestAnimationFrame(tick); } };
  new IntersectionObserver(es => go(es[0].isIntersecting)).observe(pen);

  /* Race: everyone runs at one speed, and stops where their commits run out */
  const top = people.slice(0, 10), most = top[0][1];
  const lanes = top.map(([name, n], i) => {
    const li = el('li', 'lane', `<span class="n">${i + 1}</span><a class="who"></a><div class="trk"><div class="rnr"><div>${rex(ROLE[name])}</div></div></div><span class="c">${n}</span>`);
    const a = li.querySelector('a'); a.href = 'https://github.com/' + name; a.append(name); if (ROLE[name]) { const s = el('small', ''); s.textContent = ROLE[name]; a.append(s); }
    li.querySelector('.c').setAttribute('aria-label', commits(n)); li.querySelector('.rnr').style.setProperty('--c', SHADES[i % 4]);
    race.append(li); return { r: li.querySelector('.rnr'), p: n / most };
  });
  const run = () => lanes.forEach(({ r, p }) => {
    const end = `calc(${p * 100}% - ${p * r.offsetWidth}px)`; r.getAnimations().forEach(a => a.cancel()); r.style.left = end;
    if (still.matches) return;
    r.classList.add('run');
    r.animate([{ left: 0 }, { left: end }], { duration: 300 + 2700 * p }).onfinish = () => { r.classList.remove('run'); again(r.firstChild, 'hop'); };
  });
  const seen = new IntersectionObserver(es => { if (es[0].isIntersecting) { seen.disconnect(); run(); } }, { threshold: .4 }); seen.observe(race);
  document.querySelector('.race button').onclick = run;
})();
