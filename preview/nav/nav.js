// The one navigation bar. Each page has <header id="nav"></header> and this script right after it.
// It also carries links between the three parts of the site (home, docs, skills) when they show inside the preview.
{
const GITHUB = 'https://github.com/ClawBio/ClawBio', STARS = '1,232'; // stars checked 22 Dec 2026
const root = document.documentElement, base = new URL('..', document.currentScript.src).href, framed = parent !== self;
const LINKS = [['Docs', 'design-system/index.html#d-start'], ['Skills', 'skills/index.html'], ['Benchmarks', 'design-system/index.html#d-benchmarks'], ['Events', 'design-system/index.html#d-events'], ['Community', 'design-system/index.html#d-community']];
const svg = (d, s = 16) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">${d}</svg>`;
const glass = svg('<circle cx="7" cy="7" r="4.5"/><path d="m10.5 10.5 3.5 3.5"/>');
const star = '<svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 .9l2.1 4.5 4.9.6-3.6 3.4.9 4.9L8 11.9l-4.3 2.4.9-4.9L1 6l4.9-.6z"/></svg>';
const cat = '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0a8 8 0 0 0-2.53 15.59c.4.07.55-.17.55-.38v-1.33c-2.23.48-2.7-1.07-2.7-1.07-.36-.93-.89-1.17-.89-1.17-.73-.5.05-.49.05-.49.8.06 1.23.83 1.23.83.72 1.22 1.87.87 2.33.67.07-.52.28-.87.5-1.07-1.78-.2-3.65-.89-3.65-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 0 1 4 0c1.53-1.03 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.28.82 2.15 0 3.07-1.87 3.75-3.66 3.95.29.25.54.73.54 1.48v2.2c0 .21.15.46.55.38A8 8 0 0 0 8 0Z"/></svg>';
const nav = document.getElementById('nav'), more = nav.dataset.pages;
nav.setAttribute('aria-label', 'Main');
nav.innerHTML = `<a class="n-logo" href="${base}home/index.html" aria-label="ClawBio home">ClawBio</a>
<button class="n-find" type="button" aria-label="Search">${glass}<span>Search</span><kbd>⌘K</kbd></button>
<nav class="n-links" aria-label="Main">${LINKS.map(([t, h]) => `<a href="${base + h}">${t}</a>`).join('')}<a class="n-only" href="${GITHUB}">GitHub, ${STARS} stars</a>${more ? `<button class="n-only" type="button" data-more>${more}</button>` : ''}</nav>
<button class="n-btn n-theme" type="button" aria-label="Switch light and dark">${svg('<circle cx="8" cy="8" r="3"/><path d="M8 1v2M8 13v2M1 8h2M13 8h2M3 3l1.4 1.4M11.6 11.6 13 13M3 13l1.4-1.4M11.6 4.4 13 3"/>')}</button>
<a class="n-btn n-git" href="${GITHUB}" aria-label="ClawBio on GitHub, ${STARS} stars" title="${STARS} stars on GitHub">${cat}GitHub ${star}${STARS}</a>
<button class="n-btn n-menu" type="button" aria-expanded="false">Menu</button>`;
const $ = s => nav.querySelector(s);
window.setNav = name => nav.querySelectorAll('.n-links a').forEach(a => a.textContent === name ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
setNav(nav.dataset.on);

/* light and dark, remembered and shared by every page */
const store = { get: () => { try { return localStorage.getItem('clawbio-theme'); } catch { return null; } }, set: v => { try { localStorage.setItem('clawbio-theme', v); } catch {} } };
root.dataset.theme = store.get() || 'dark';
$('.n-theme').onclick = () => { const t = root.dataset.theme === 'light' ? 'dark' : 'light'; root.dataset.theme = t; store.set(t); };
addEventListener('storage', e => { if (e.key === 'clawbio-theme' && e.newValue) root.dataset.theme = e.newValue; });

/* phone menu */
const menu = on => { nav.classList.toggle('open', on); $('.n-menu').setAttribute('aria-expanded', on); };
$('.n-menu').onclick = () => menu(!nav.classList.contains('open'));
$('[data-more]')?.addEventListener('click', () => { menu(false); dispatchEvent(new Event('nav:pages')); });

/* links */
const pages = { home: 'home/', docs: 'design-system/', skills: 'skills/' }, here = Object.keys(pages).find(k => location.href.startsWith(base + pages[k]));
const tell = m => parent.postMessage({ clawbio: m }, '*');
const jump = hash => { if (location.hash.slice(1) !== hash) location.hash = hash; if (!hash || here === 'home') scrollTo(0, 0); };
// Inside the claude.ai viewer a framed page gets no click at all on a link to another site, so there the address moves to data-out
const outside = () => { for (const a of document.querySelectorAll('a[href^="http"]')) if (a.origin !== location.origin) { a.dataset.out = a.href; a.removeAttribute('href'); a.removeAttribute('target'); a.setAttribute('role', 'link'); a.tabIndex = 0; } };
if (framed) {
  let due = 0; new MutationObserver(() => { due ||= requestAnimationFrame(() => { due = 0; outside(); }); }).observe(root, { childList: true, subtree: true }); outside();
  addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset?.out) e.target.click(); });
}
addEventListener('click', e => {
  const out = framed && e.target.closest?.('a[data-out]');
  if (out && !e.defaultPrevented) { if (nav.contains(out)) menu(false); tell({ open: out.dataset.out }); return; }
  const a = e.target.closest?.('a[href]');
  if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey) return;
  if (nav.contains(a)) menu(false);
  const u = new URL(a.href, location.href), to = Object.keys(pages).find(k => u.href.startsWith(base + pages[k])), hash = u.hash.slice(1);
  if (to && to === here) { if (nav.contains(a) || a.closest('#find')) { e.preventDefault(); jump(hash); } return; } // links inside a page work by themselves
  if (!framed) return;
  if (to) { e.preventDefault(); tell({ go: to, hash }); }
});
addEventListener('message', e => { if (framed && e.source === parent && e.data?.clawbio?.hash != null) { menu(false); jump(e.data.clawbio.hash); } });

/* search: page titles, headings and skills */
const box = document.createElement('div'); box.id = 'find';
box.innerHTML = '<div role="dialog" aria-modal="true" aria-label="Search ClawBio"><input type="search" placeholder="Search docs and skills" aria-label="Search docs and skills" autocomplete="off"><ul></ul></div>';
nav.after(box);
const inp = box.querySelector('input'), ul = box.querySelector('ul'); let all = null, sel = 0;
const draw = () => {
  const q = inp.value.trim().toLowerCase(), words = q.split(/\s+/);
  const hit = !all ? [] : !q ? all.slice(0, 8) : all.map(r => { const t = r[0].toLowerCase(), x = t + ' ' + r[1].toLowerCase() + ' ' + r[3]; return [r, !words.every(w => x.includes(w)) ? 0 : t === q ? 4 : t.startsWith(q) ? 3 : t.includes(q) ? 2 : 1]; }).filter(h => h[1]).sort((a, b) => b[1] - a[1]).slice(0, 20).map(h => h[0]);
  sel = 0; ul.replaceChildren(...hit.map(([t, g, h], i) => { const li = document.createElement('li'), a = document.createElement('a'), s = document.createElement('small'); a.href = base + h; a.className = i ? '' : 'on'; s.textContent = g; a.append(t, s); li.append(a); return li; }));
  if (!hit.length) ul.innerHTML = `<li><p>${all ? 'Nothing matches. Try a shorter word.' : 'Loading.'}</p></li>`;
};
const find = on => {
  box.classList.toggle('on', on); if (!on) return;
  menu(false); inp.value = ''; draw(); inp.focus();
  if (!all) fetch(base + 'nav/index.json').then(r => r.json()).then(d => { all = d; draw(); }).catch(() => { ul.innerHTML = '<li><p>Search did not load. Reload the page to try again.</p></li>'; });
};
$('.n-find').onclick = () => find(true);
box.addEventListener('click', e => { if (e.target === box || e.target.closest('a')) find(false); });
inp.addEventListener('input', draw);
addEventListener('keydown', e => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); return find(true); }
  if (e.key === 'Escape') { menu(false); return find(false); }
  if (!box.classList.contains('on')) return;
  const as = [...ul.querySelectorAll('a')];
  if (/^Arrow(Up|Down)$/.test(e.key) && as.length) { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + as.length) % as.length; as.forEach((a, i) => a.classList.toggle('on', i === sel)); as[sel].scrollIntoView({ block: 'nearest' }); }
  else if (e.key === 'Enter' && as[sel]) { e.preventDefault(); as[sel].click(); }
});
}
