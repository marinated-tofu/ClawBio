/* Obsidian-style skill graph, brought over from the skills explorer.
   Global view: every skill is a dot coloured by theme, linked skills pull together; tap for a card, hold to drag.
   Local view: one skill and its neighbours, for the right rail of a skill page. */
(function(){
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f=x=>(+x).toFixed(1);
const COL={medicines:"#48d373",variants:"#f0738f",risk:"#f2bd68",lifestyle:"#c9a3f0",trials:"#7cc4f0",cancer:"#ff8a5c",evidence:"#a3a3a3",causes:"#5fb3a8",activity:"#e07ad0",microbes:"#9fd36b",sequence:"#6f8cff",lab:"#7d7d7d"};
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
let G=null;
const visible=new Map();
const io=new IntersectionObserver(es=>{for(const e of es)visible.set(e.target,e.isIntersecting)});

function prep(D){
 const T=D.T,S=D.S,IDS=Object.keys(S),TH=Object.fromEntries(T.map(t=>[t.id,t])),TI=Object.fromEntries(T.map((t,i)=>[t.id,i]));
 const L=[];for(const a of IDS)for(const b of S[a].f)if(S[b])L.push([a,b]);
 const NB={};for(const [a,b] of L){(NB[a]=NB[a]||new Set).add(b);(NB[b]=NB[b]||new Set).add(a)}
 const SAME=[],SIB={};for(const t of T)for(const k of t.tasks){for(let i=1;i<k.ids.length;i++)SAME.push([k.ids[0],k.ids[i]]);for(const a of k.ids)SIB[a]=k.ids.filter(b=>b!==a&&S[b])}
 const themeIds=t=>t.tasks.flatMap(k=>k.ids).filter(id=>S[id]);
 return {T,S,IDS,TH,TI,L,NB,SAME,SIB,themeIds};
}
window.SkillGraph={
 load(url){if(!G)G=fetch(url).then(r=>r.json()).then(prep);return G},
 colour:COL
};

/* force simulation that keeps moving while warm; dots can be dragged, a short press is a tap */
function live(svg,W,H,nodes,links,anchor,opt,drawFrame,start){
 let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
 const N={};const place=()=>{for(const n of nodes){const [ax,ay]=start?start(n):anchor(n);N[n]={x:W/2+(ax-W/2)*.5+(rnd()-.5)*30,y:H/2+(ay-H/2)*.5+(rnd()-.5)*30,vx:0,vy:0}}};place();
 let alpha=1,drag=null,alive=true;const cut=opt.cut||1600,mx=opt.mx||14,my=opt.my||14;
 const step=()=>{const k=alpha;
  for(let i=0;i<nodes.length;i++){const a=N[nodes[i]];for(let j=i+1;j<nodes.length;j++){const b=N[nodes[j]],dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy+.1;if(d2>cut)continue;const g=opt.rep/d2*k;a.vx+=dx*g;a.vy+=dy*g;b.vx-=dx*g;b.vy-=dy*g}}
  for(const n of nodes){const [ax,ay]=anchor(n),p=N[n];p.vx+=(ax-p.x)*opt.pull*k;p.vy+=(ay-p.y)*opt.pull*k}
  for(const [a,b] of links){const p=N[a],q=N[b];if(!p||!q)continue;const dx=q.x-p.x,dy=q.y-p.y;p.vx+=dx*opt.spring*k;p.vy+=dy*opt.spring*k;q.vx-=dx*opt.spring*k;q.vy-=dy*opt.spring*k}
  for(const n of nodes){const p=N[n];if(p===drag)continue;p.vx*=.6;p.vy*=.6;p.x=Math.max(mx,Math.min(W-mx,p.x+p.vx));p.y=Math.max(my,Math.min(H-my,p.y+p.vy))}};
 if(reduce){for(let i=0;i<300;i++){step();alpha=Math.max(.02,alpha*.985)}drawFrame(N)}
 const loop=()=>{if(!alive)return;if(visible.get(svg)!==false||drag){if(alpha>.012||drag){step();alpha=Math.max(drag?.25:.01,alpha*.985);drawFrame(N)}}requestAnimationFrame(loop)};
 io.observe(svg);if(!reduce)requestAnimationFrame(loop);
 const pt=e=>{const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;return p.matrixTransform(svg.getScreenCTM().inverse())};
 let down=null;
 const pd=e=>{const d=e.target.closest('[data-n]');if(!d)return;down={id:d.dataset.n,x:e.clientX,y:e.clientY,moved:false};e.preventDefault()};
 const pm=e=>{if(!down)return;if(!down.moved&&Math.hypot(e.clientX-down.x,e.clientY-down.y)<5)return;down.moved=true;drag=N[down.id];svg.style.cursor='grabbing';const p=pt(e);drag.x=p.x;drag.y=p.y;drag.vx=drag.vy=0;alpha=Math.max(alpha,.3);if(reduce){step();drawFrame(N)}};
 const end=()=>{if(!down)return;if(!down.moved)svg.dispatchEvent(new CustomEvent('tap',{detail:down.id}));else svg._dragged=true;down=null;drag=null;svg.style.cursor=''};
 svg.addEventListener('pointerdown',pd);addEventListener('pointermove',pm);addEventListener('pointerup',end);addEventListener('pointercancel',end);
 return {N,reheat(){alpha=1;place();if(reduce){for(let i=0;i<300;i++){step();alpha=Math.max(.02,alpha*.985)}drawFrame(N)}},
  stop(){alive=false;io.unobserve(svg);removeEventListener('pointermove',pm);removeEventListener('pointerup',end);removeEventListener('pointercancel',end)}};
}

const tipAt=(box,e,h)=>{const tp=box.querySelector('.g-tip');if(!h){tp.style.opacity=0;return}const r=box.getBoundingClientRect();tp.innerHTML=h;let x=e.clientX-r.left+14,y=e.clientY-r.top+14;if(x>r.width-230)x-=244;tp.style.left=x+'px';tp.style.top=y+'px';tp.style.opacity=1};

/* ---------- global graph ---------- */
SkillGraph.global=function(el,g,opts={}){
 const {T,S,IDS,TH,TI,L,NB,SAME,themeIds}=g,W=opts.w||1000,H=opts.h||600;
 const has=opts.has||(()=>true),name=opts.name||(id=>S[id].n);
 const ring=i=>{const a=i/12*Math.PI*2-Math.PI/2;return [W/2+W*.40*Math.cos(a),H/2+H*.37*Math.sin(a)]};
 el.innerHTML=`<div class="g-stage"><svg class="g-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Graph of all skills, grouped by theme"></svg><div class="g-tip"></div><div class="g-card" aria-live="polite"></div>
  <div class="g-tools"${opts.tools===false?' hidden':''}>${opts.onExpand?'<button type="button" class="g-exp" aria-label="Open the graph full screen">⤢ Full screen</button>':''}<button type="button" class="g-replay">Replay</button></div></div>
  <div class="g-legend">${T.map(t=>`<button type="button" data-th="${t.id}"><i style="background:${COL[t.id]}"></i>${esc(t.sh)}</button>`).join('')}</div>`;
 const svg=el.querySelector('svg'),card=el.querySelector('.g-card'),stage=el.querySelector('.g-stage');
 svg.innerHTML=`<g>${L.map(([a,b])=>`<line class="g-l" data-a="${a}" data-b="${b}"/>`).join('')}</g>`+IDS.map(id=>`<circle class="g-dot" data-n="${id}" r="${f(4+Math.sqrt((NB[id]?.size)||0)*1.8)}" fill="${COL[S[id].t]}"/>`).join('')+T.map(t=>`<text class="g-big" data-tl="${t.id}" text-anchor="middle">${esc(t.sh)}</text>`).join('');
 const ls=[...svg.querySelectorAll('.g-l')],ds=[...svg.querySelectorAll('.g-dot')],ts=[...svg.querySelectorAll('.g-big')];
 const cen=(N,ids)=>[ids.reduce((m,i)=>m+N[i].x,0)/ids.length,ids.reduce((m,i)=>m+N[i].y,0)/ids.length];
 const sim=live(svg,W,H,IDS,[...L,...SAME],id=>ring(TI[S[id].t]),{rep:70,pull:.05,spring:.006,cut:2400,mx:16,my:16},N=>{
  for(const l of ls){const p=N[l.dataset.a],q=N[l.dataset.b];l.setAttribute('x1',f(p.x));l.setAttribute('y1',f(p.y));l.setAttribute('x2',f(q.x));l.setAttribute('y2',f(q.y))}
  for(const d of ds){const p=N[d.dataset.n];d.setAttribute('cx',f(p.x));d.setAttribute('cy',f(p.y))}
  T.forEach((t,i)=>{const [x,y]=cen(N,themeIds(t));ts[i].setAttribute('x',f(x));ts[i].setAttribute('y',f(y-22))})});
 let on=null,theme=null;
 const paint=()=>{const nb=on?new Set([on,...(NB[on]||[])]):null;
  svg.classList.toggle('dim',!!(on||theme));
  ds.forEach(d=>{const id=d.dataset.n;d.classList.toggle('hot',nb?nb.has(id):theme?S[id].t===theme:false);d.classList.toggle('sel',id===on)});
  ls.forEach(l=>l.classList.toggle('hot',!!on&&(l.dataset.a===on||l.dataset.b===on)));
  ts.forEach(t=>t.classList.toggle('hot',!on&&t.dataset.tl===theme));
  el.querySelectorAll('.g-legend button').forEach(b=>b.classList.toggle('on',b.dataset.th===theme));
  if(!on){card.classList.remove('on');card.innerHTML='';return}
  const s=S[on],o=[...(NB[on]||[])];
  card.innerHTML=`<button type="button" class="g-x" aria-label="Close">×</button><span class="g-th" style="color:${COL[s.t]}">${esc(TH[s.t].name)}</span><b>${esc(name(on))}</b>${name(on)!==s.n?`<small class="g-plain">${esc(s.n)}</small>`:''}<p>${esc(s.p||'')}</p>${s.i?`<p class="g-io"><span>In</span> ${esc(s.i)}<br><span>Out</span> ${esc(s.o)}</p>`:''}${o.length?`<div class="g-nb">Works with ${o.map(x=>`<button type="button" data-go="${x}">${esc(name(x))}</button>`).join('')}</div>`:''}${has(on)?`<a class="g-open" href="#${on}">Open the skill page ›</a>`:''}`;
  card.classList.add('on')};
 const pick=id=>{on=id&&id!==on?id:null;if(on)theme=null;el.querySelector('.g-tip').style.opacity=0;paint();opts.onPick&&opts.onPick(on)};
 svg.addEventListener('tap',e=>pick(e.detail));
 svg.addEventListener('click',e=>{if(svg._dragged){svg._dragged=false;return}if(!e.target.closest('[data-n]'))pick(null)});
 card.addEventListener('click',e=>{const j=e.target.closest('[data-go]');if(j)pick(j.dataset.go);else if(e.target.closest('.g-x'))pick(null)});
 el.querySelector('.g-legend').addEventListener('click',e=>{const b=e.target.closest('[data-th]');if(!b)return;theme=theme===b.dataset.th?null:b.dataset.th;on=null;paint()});
 svg.addEventListener('pointermove',e=>{const d=e.target.closest('[data-n]');tipAt(stage,e,d&&`<b>${esc(name(d.dataset.n))}</b><span>${esc(TH[S[d.dataset.n].t].sh)}</span>`)});
 svg.addEventListener('pointerleave',e=>tipAt(stage,e,''));
 el.querySelector('.g-replay').addEventListener('click',()=>{sim.reheat()});
 const ex=el.querySelector('.g-exp');if(ex)ex.addEventListener('click',()=>opts.onExpand(on));
 return {
  filter(set){ds.forEach(d=>d.classList.toggle('off',!!set&&!set.has(d.dataset.n)));ls.forEach(l=>l.classList.toggle('off',!!set&&!(set.has(l.dataset.a)&&set.has(l.dataset.b))))},
  select(id){pick(id)},
  replay(){sim.reheat()},
  peek(id){ds.forEach(d=>d.classList.toggle('peek',d.dataset.n===id))},
  stop(){sim.stop()}
 };
};

/* ---------- local graph: one skill and its neighbours ---------- */
SkillGraph.local=function(el,g,id,opts={}){
 const {S,TH,NB,SIB}=g,W=280,H=210,name=opts.name||(x=>S[x].n);
 if(!S[id]){el.innerHTML='';return null}
 let nb=[...(NB[id]||[])],kind={};nb.forEach(x=>kind[x]='link');
 if(nb.length<4)for(const x of (SIB[id]||[]))if(!kind[x]&&nb.length<6){nb.push(x);kind[x]='task'}
 nb=nb.slice(0,10);const nodes=[id,...nb];
 const links=nb.map(x=>[id,x]);for(let i=0;i<nb.length;i++)for(let j=i+1;j<nb.length;j++)if(NB[nb[i]]?.has(nb[j]))links.push([nb[i],nb[j]]);
 const short=s=>s.length>20?s.slice(0,19).replace(/\s\S*$/,'')+'…':s;
 el.innerHTML=`<div class="g-stage lg"><svg class="g-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(name(id))} and the skills it works with"></svg><div class="g-tip"></div></div>`;
 const svg=el.querySelector('svg'),stage=el.querySelector('.g-stage');
 svg.innerHTML=`<g>${links.map(([a,b])=>`<line class="g-l${kind[b]==='task'&&a===id?' task':''}" data-a="${a}" data-b="${b}"/>`).join('')}</g>`+nodes.map(x=>`<g class="g-node${x===id?' me':''}" data-n="${x}"><circle r="${x===id?8:5.5}" fill="${COL[S[x].t]}"/><text class="g-lab" y="${x===id?-12:-9}" text-anchor="middle">${esc(short(name(x)))}</text></g>`).join('');
 const ls=[...svg.querySelectorAll('.g-l')],gs=[...svg.querySelectorAll('.g-node')];
 const anchor=x=>{if(x===id)return [W/2,H/2];const i=nb.indexOf(x),a=i/nb.length*Math.PI*2-Math.PI/2;return [W/2+92*Math.cos(a),H/2+68*Math.sin(a)]};
 const sim=live(svg,W,H,nodes,links,anchor,{rep:240,pull:.08,spring:.004,cut:3600,mx:22,my:18},N=>{
  for(const l of ls){const p=N[l.dataset.a],q=N[l.dataset.b];l.setAttribute('x1',f(p.x));l.setAttribute('y1',f(p.y));l.setAttribute('x2',f(q.x));l.setAttribute('y2',f(q.y))}
  for(const n of gs){const p=N[n.dataset.n];n.setAttribute('transform',`translate(${f(p.x)},${f(p.y)})`)}},()=>[W/2,H/2]);
 svg.addEventListener('tap',e=>{if(e.detail!==id&&opts.go)opts.go(e.detail)});
 svg.addEventListener('pointermove',e=>{const d=e.target.closest('[data-n]');const x=d&&d.dataset.n;tipAt(stage,e,x&&`<b>${esc(name(x))}</b><span>${x===id?'This skill':kind[x]==='task'?'Same task · tap to open':'Works with it · tap to open'}</span>`)});
 svg.addEventListener('pointerleave',e=>tipAt(stage,e,''));
 return {stop(){sim.stop()},count:nb.length};
};
})();
