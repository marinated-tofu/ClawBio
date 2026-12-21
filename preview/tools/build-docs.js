// Turns the published docs build (gh-pages) into files that run under any path.
// usage: node build-docs.js <gh-pages checkout> <out dir>
const fs=require('fs'),path=require('path');
const acorn=require('acorn'),walk=require('acorn-walk');
const [,,SRC,OUT]=process.argv,LIVE='https://marinated-tofu.github.io/ClawBio/';
const all=[];(function r(d){for(const e of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,e.name);if(e.name[0]==='.')continue;e.isDirectory()?r(p):all.push(path.relative(SRC,p))}})(SRC);
const rd=f=>fs.readFileSync(path.join(SRC,f),'utf8');
const isVP=h=>h.includes('content="VitePress'),HIT=/(^|["'`(\s=,>;])\/ClawBio\/(?!ClawBio)/;
const G=new RegExp(HIT.source,'g');
const keep=new Set(),redirects={},standalone=[];
for(const f of all){
  if(/\.html$/.test(f)){
    if(f==='index.html'||f==='404.html')continue;
    const h=rd(f);if(isVP(h))continue;
    const m=h.length<3000&&h.match(/http-equiv="?refresh"?[^>]*url=([^">]+)/i);
    if(m){redirects[f.replace(/(^|\/)index\.html$/,'$1').replace(/\.html$/,'').replace(/\/$/,'')]=m[1].replace(/^\/ClawBio\//,'');continue}
    standalone.push(f);keep.add(f);
  }else if(!/\.(lean\.js|md|pdf|pptx|py|txt|xml)$/.test(f)&&!/(build|hashmap)\.json$/.test(f))keep.add(f);
}
fs.rmSync(OUT,{recursive:true,force:true});
const w=(f,c)=>{const p=path.join(OUT,f);fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,c)};
let wrapped=0;
function patch(f){
  let s=rd(f);
  if(/^assets\/app\./.test(f)){const n=s.replace(/`\.lean\.js`/,'`.js`');if(n===s)throw Error('app.js lean switch not found');s=n}
  // the home demo video lives on GitHub releases, which a preview can't load: use the copy the site ships
  s=s.replace(/https:\/\/github\.com\/ClawBio\/ClawBio\/releases\/download\/v0\.2\.0\/david-nutrigx-demo\.mp4/g,'/ClawBio/docs/presentations/top-1-percent-ai-user/media/david-nutrigx-demo.mp4');
  if(!HIT.test(s))return s;
  const ast=acorn.parse(s,{ecmaVersion:'latest',sourceType:'module'}),ed=[];
  walk.ancestor(ast,{
    Literal(n,_,a){const p=a[a.length-2];if(typeof n.value!=='string'||!HIT.test(n.value)||/^(Import|Export)/.test(p.type))return;
      if(p.type==='Property'&&p.key===n&&!p.computed)ed.push([n.start,n.end,'[',']']);else ed.push([n.start,n.end,'','' ])},
    TemplateLiteral(n,_,a){if(a[a.length-2].type==='TaggedTemplateExpression')return;if(n.quasis.some(q=>HIT.test(q.value.cooked||'')))ed.push([n.start,n.end,'',''])}});
  ed.sort((a,b)=>b[0]-a[0]);let last=Infinity;
  for(const [x,y,l,r] of ed){if(y>last)throw Error('nested in '+f);s=s.slice(0,x)+' '+l+'__R('+s.slice(x,y)+')'+r+s.slice(y);last=x;wrapped++}
  return s;
}
const FILES=new Set(keep);
const route=(x,up)=>{const [p,h]=x.split('#'),q=p.replace(/\?.*/,'');
  const hit=[q,q.replace(/\/?$/,'/index.html'),q+'.html'].find(f=>FILES.has(f));
  if(hit)return up+hit+(h?'#'+h:'');
  if(/\.\w{2,5}$/.test(q)&&!/\.html$/.test(q))return LIVE+x;
  return up+'index.html#~'+x};
for(const f of keep){
  if(/\.js$/.test(f)&&f.startsWith('assets/'))w(f,patch(f));
  else if(/\.css$/.test(f)){const up='../'.repeat(f.split('/').length-1);w(f,rd(f).replace(/\/ClawBio\/(?!ClawBio)/g,up||'./'))}
  else if(/\.html$/.test(f)){const up='../'.repeat(f.split('/').length-1);
    w(f,rd(f).replace(/(["'(])\/ClawBio\/(?!ClawBio)([^"')]*)/g,(m,q,x)=>q+route(x,up)))}
  else{const p=path.join(OUT,f);fs.mkdirSync(path.dirname(p),{recursive:true});fs.copyFileSync(path.join(SRC,f),p)}
}
const shim=`<script>
{const B=new URL('.',location.href).pathname;window.__B=B;
window.__R=s=>s.replace(/${HIT.source.replace(/\//g,'\\/').replace(/\\\\\//g,'\\/')}/g,(m,a)=>a+B);
const RED=${JSON.stringify(redirects)},SOLO=new Set(${JSON.stringify(standalone)}),LIVE='${LIVE}';
const deep=location.hash.startsWith('#~')?location.hash.slice(2):'';
window.__go=()=>{if(deep)document.getElementById('app').innerHTML='';history.replaceState(null,'',B+deep)};
addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[href]');if(!a||e.defaultPrevented)return;
 const u=new URL(a.href,location.href);if(u.origin!==location.origin||!u.pathname.startsWith(B))return;
 let r=u.pathname.slice(B.length),k=r.replace(/index\\.html$/,'').replace(/\\.html$/,'').replace(/\\/$/,'');
 if(RED[k]!=null){const t=RED[k];if(/^https?:/.test(t)){a.href=t;a.target='_blank';return}a.href=B+t;r=t.split('#')[0]}
 const solo=[r,r.replace(/\\/?$/,'/index.html'),r+'.html'].find(f=>SOLO.has(f));
 if(solo){e.preventDefault();e.stopImmediatePropagation();location.href=B+solo+u.hash;return}
 if(/\\.(pdf|pptx|md|txt|xml|py|json)$/.test(r)){a.href=LIVE+r;a.target='_blank';a.removeAttribute('download')}
},true)}
</script>`;
let h=rd('index.html');
h=h.replace(/https:\/\/github\.com\/ClawBio\/ClawBio\/releases\/download\/v0\.2\.0\/david-nutrigx-demo\.mp4/g,'/ClawBio/docs/presentations/top-1-percent-ai-user/media/david-nutrigx-demo.mp4')
 .replace(/(["'(])\/ClawBio\/(?!ClawBio)/g,'$1./').replace('<head>',()=>'<head>'+shim).replace(/<link rel="modulepreload"[^>]*\.lean\.js">/g,'').replace('</body>','<script>__go()</script></body>');
w('index.html',h);
console.log({files:keep.size+1,standalone:standalone.length,redirects:Object.keys(redirects).length,wrapped});
