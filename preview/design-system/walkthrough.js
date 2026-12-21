/* Setup walkthrough: a scripted, step-by-step demo of installing ClawBio.
   Three tracks: the Claude desktop app (no terminal), Mac Terminal, Windows PowerShell.
   Everything is drawn here; nothing is recorded or changed on a real computer. */
(function(){
const CSS=`
.wt{border:1px solid var(--b);border-radius:6px;background:var(--surface);overflow:hidden;margin:4px 0 24px}
.wt.one .wt-tabs{display:none}
.wt-tabs{display:flex;gap:2px;padding:6px;border-bottom:1px solid var(--b);overflow-x:auto}
.wt-tabs button{flex:none;background:none;border:0;border-radius:3px;color:var(--t3);font:500 13px var(--inter);padding:7px 12px;cursor:pointer;white-space:nowrap}
.wt-tabs button.on{background:var(--muted);color:var(--t1)}.wt-tabs button:hover{color:var(--t1)}
.wt-tabs small{font-size:11px;color:var(--acct);margin-left:6px}
.wt-view{position:relative;aspect-ratio:16/9;overflow:hidden;background:#06090a}
.wt-stage{position:absolute;left:0;top:0;width:960px;height:540px;transform-origin:0 0}
.wt-world{position:absolute;inset:0;transform-origin:0 0;transition:transform 1.1s cubic-bezier(.22,1,.36,1)}
.wt.fast .wt-world,.wt.fast .wt-world *{transition:none!important;animation:none!important}
.wt-desk{position:absolute;inset:0;background:radial-gradient(ellipse 70% 60% at 70% 40%,#0f2a19 0%,#070b09 60%,#050706 100%);font:13px/1.45 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;color:#e9e9e9}
.wt-desk.win{background:radial-gradient(ellipse 80% 70% at 30% 30%,#0e2233 0%,#071019 60%,#04080c 100%)}
.wt-desk::after{content:"";position:absolute;inset:0;background-image:radial-gradient(rgba(72,211,115,.16) 1px,transparent 1.4px);background-size:14px 14px;-webkit-mask-image:radial-gradient(ellipse 50% 55% at 72% 45%,#000,transparent);mask-image:radial-gradient(ellipse 50% 55% at 72% 45%,#000,transparent);pointer-events:none}
.wt-menubar{position:absolute;left:0;right:0;top:0;height:22px;background:rgba(20,20,20,.72);display:flex;align-items:center;gap:16px;padding:0 12px;font-size:12px;color:#ddd;z-index:5}
.wt-menubar b{font-weight:600}.wt-menubar .r{margin-left:auto;color:#bbb}
.wt-taskbar{position:absolute;left:0;right:0;bottom:0;height:40px;background:rgba(24,28,34,.92);display:flex;align-items:center;justify-content:center;gap:8px;z-index:5;border-top:1px solid rgba(255,255,255,.06)}
.wt-taskbar i{width:26px;height:26px;border-radius:5px;background:rgba(255,255,255,.08);display:grid;place-items:center;font-style:normal;font-size:12px;color:#cfe}
.wt-taskbar i.start{background:none}.wt-taskbar .clock{position:absolute;right:14px;font-size:11px;color:#ccc;text-align:right;line-height:1.25}
.wt-dock{position:absolute;left:50%;bottom:8px;transform:translateX(-50%);display:flex;gap:8px;padding:6px 10px;background:rgba(40,40,40,.55);border:1px solid rgba(255,255,255,.08);border-radius:16px;z-index:4}
.wt-dock i{width:34px;height:34px;border-radius:9px;display:grid;place-items:center;font-style:normal;font:700 13px ui-monospace,monospace}
.wt-win{position:absolute;z-index:6;border-radius:10px;overflow:hidden;box-shadow:0 0 0 1px rgba(255,255,255,.1),0 18px 50px rgba(0,0,0,.55);opacity:0;transform:scale(.96);transition:opacity .35s,transform .45s cubic-bezier(.22,1,.36,1);pointer-events:none}
.wt-win.on{opacity:1;transform:none}
.wt-win.flat{border-radius:4px}
.wt-bar{height:28px;display:flex;align-items:center;gap:7px;padding:0 10px;background:#2a2a2a;font-size:12px;color:#bbb}
.wt-bar .dots{display:flex;gap:6px}.wt-bar .dots i{width:11px;height:11px;border-radius:50%;background:#555}
.wt-bar .dots i:nth-child(1){background:#ff5f57}.wt-bar .dots i:nth-child(2){background:#febc2e}.wt-bar .dots i:nth-child(3){background:#28c840}
.wt-bar .t{position:absolute;left:0;right:0;text-align:center;pointer-events:none}
.wt-bar.win{background:#1f1f1f;justify-content:flex-start}.wt-bar.win .ctl{margin-left:auto;display:flex;gap:18px;color:#aaa;font-size:12px}
.wt-term{background:#0c0c0c;color:#e6e6e6;font:12.5px/1.55 ui-monospace,"SF Mono",Menlo,Consolas,monospace;padding:10px 12px;height:calc(100% - 28px);overflow:hidden;white-space:pre-wrap;word-break:break-word}
.wt-term.ps{background:#012456;color:#eee}
.wt-term .g{color:#5fd38a}.wt-term .m{color:#8a8a8a}.wt-term .y{color:#f2bd68}.wt-term .c{color:#d98d5f}.wt-term .b{color:#7cc4f0}.wt-term .w{color:#fff;font-weight:600}
.wt-term .box{display:inline-block;border:1px solid #d98d5f;border-radius:6px;padding:4px 10px;margin:2px 0 6px;color:#eee}
.wt-term .sel{background:#2b2b2b}
.wt-caret{display:inline-block;width:7px;height:14px;background:#e6e6e6;vertical-align:-2px;animation:wtblink 1s steps(1) infinite}
@keyframes wtblink{50%{opacity:0}}
.wt-spot{position:absolute;left:280px;top:150px;width:400px;border-radius:12px;background:rgba(40,40,40,.92);box-shadow:0 0 0 1px rgba(255,255,255,.12),0 20px 60px rgba(0,0,0,.6);padding:12px 14px;font-size:20px;color:#fff;display:flex;gap:10px;align-items:center;opacity:0;transform:scale(.97);transition:opacity .25s,transform .3s;z-index:8}
.wt-spot.on{opacity:1;transform:none}.wt-spot .q{flex:1;min-height:26px}.wt-spot .hit{display:none;margin-top:8px;font-size:13px;color:#ddd;padding:6px 8px;border-radius:6px;background:#2f6fe0;width:100%}
.wt-spot.res{flex-wrap:wrap}.wt-spot.res .hit{display:block}
.wt-start{position:absolute;left:280px;bottom:48px;width:400px;height:300px;border-radius:8px;background:rgba(32,36,42,.97);box-shadow:0 0 0 1px rgba(255,255,255,.1),0 20px 60px rgba(0,0,0,.6);padding:14px;opacity:0;transform:translateY(16px);transition:opacity .25s,transform .35s;z-index:8;font-size:13px}
.wt-start.on{opacity:1;transform:none}.wt-start .sb{background:#1b1f25;border:1px solid #3a4350;border-bottom:2px solid #4c9be8;border-radius:4px;padding:8px 10px;color:#fff;min-height:36px}
.wt-start .hit{display:none;margin-top:12px;padding:10px;border-radius:6px;background:rgba(255,255,255,.07);color:#fff}.wt-start.res .hit{display:flex;gap:10px;align-items:center}
.wt-start .hit i{width:30px;height:30px;border-radius:4px;background:#012456;display:grid;place-items:center;font:700 11px ui-monospace,monospace;color:#fff;font-style:normal}
.wt-browser .page{background:#fff;color:#111;height:calc(100% - 64px);padding:40px 48px;font-family:ui-sans-serif,system-ui,sans-serif}
.wt-browser .url{height:36px;background:#2a2a2a;display:flex;align-items:center;padding:0 12px}.wt-browser .url span{flex:1;background:#1b1b1b;border-radius:14px;padding:4px 12px;color:#ccc;font-size:12px}
.wt-browser h3{font:600 28px ui-sans-serif,system-ui;margin:0 0 8px;letter-spacing:-.02em}.wt-browser p{color:#555;margin:0 0 22px;font-size:14px}
.wt-browser .dl{display:inline-block;background:#111;color:#fff;border-radius:8px;padding:10px 18px;font-size:14px;margin-right:10px}
.wt-browser .dl.alt{background:#eee;color:#111}
.wt-app{background:#1a1a1a;color:#e8e8e8;font-family:ui-sans-serif,system-ui,sans-serif}
.wt-app .body{display:flex;height:calc(100% - 28px)}
.wt-app .side{width:170px;background:#141414;border-right:1px solid #262626;padding:12px 8px;font-size:12.5px}
.wt-app .side .tab{display:flex;align-items:center;gap:8px;padding:7px 9px;border-radius:6px;color:#aaa;margin-bottom:2px}
.wt-app .side .tab.on{background:#262626;color:#fff}
.wt-app .side .lbl{font-size:10.5px;color:#666;margin:14px 9px 6px;text-transform:uppercase;letter-spacing:.06em}
.wt-app .main{flex:1;display:flex;flex-direction:column;padding:18px 26px 16px;min-width:0}
.wt-app .hello{margin:auto 0 14px;text-align:center;font:400 24px ui-serif,Georgia,serif;color:#eee}
.wt-app .msgs{flex:1;overflow:hidden;display:flex;flex-direction:column;gap:10px;font-size:12.5px;line-height:1.5}
.wt-app .msgs:empty{display:none}
.wt-app .u{align-self:flex-end;background:#2a2a2a;border-radius:10px;padding:8px 12px;max-width:78%;color:#eee;white-space:pre-wrap}
.wt-app .a{color:#ddd;max-width:92%}.wt-app .a b{color:#fff}
.wt-app .tool{white-space:pre-wrap;font:12px ui-monospace,Menlo,monospace;color:#bbb;background:#121212;border:1px solid #2a2a2a;border-radius:6px;padding:6px 10px}
.wt-app .ask{border:1px solid #d98d5f;border-radius:8px;padding:10px 12px;background:#1f1712}
.wt-app .ask .row{display:flex;gap:8px;margin-top:8px}.wt-app .ask span{border-radius:6px;padding:5px 12px;font-size:12px;background:#2a2a2a;color:#ddd}
.wt-app .ask span.yes{background:#e8e8e8;color:#111}
.wt-app .box{border:1px solid #333;border-radius:12px;background:#222;padding:10px 12px;min-height:72px;font-size:13px;color:#eee;white-space:pre-wrap;max-height:120px;overflow:hidden}
.wt-app .box .ph{color:#777}
.wt-app .row2{display:flex;gap:8px;margin-top:8px;font-size:12px}.wt-app .row2 span{border:1px solid #333;border-radius:7px;padding:4px 10px;color:#ccc;background:#1c1c1c}
.wt-app .row2 .model{margin-left:auto}
.wt-pick{position:absolute;left:290px;top:120px;width:380px;border-radius:10px;background:#262626;box-shadow:0 0 0 1px rgba(255,255,255,.12),0 20px 60px rgba(0,0,0,.6);padding:8px;font:12.5px ui-sans-serif,system-ui;color:#ddd;opacity:0;transition:opacity .25s;z-index:9}
.wt-pick.on{opacity:1}.wt-pick div{padding:7px 10px;border-radius:6px}.wt-pick .h{color:#888;font-size:11px;padding-bottom:2px}.wt-pick .hl{background:#2f6fe0;color:#fff}
.wt-dlg{position:absolute;left:230px;top:110px;width:500px;height:300px;border-radius:10px;background:#2b2b2b;box-shadow:0 0 0 1px rgba(255,255,255,.12),0 24px 70px rgba(0,0,0,.65);font:12.5px ui-sans-serif,system-ui;color:#ddd;opacity:0;transition:opacity .25s;z-index:9;display:flex;flex-direction:column}
.wt-dlg.on{opacity:1}.wt-dlg .top{padding:12px 14px;border-bottom:1px solid #3a3a3a;color:#fff;font-weight:600}
.wt-dlg .list{flex:1;padding:8px}.wt-dlg .list div{padding:6px 10px;border-radius:5px;display:flex;gap:8px}.wt-dlg .list .hl{background:#2f6fe0;color:#fff}
.wt-dlg .bot{display:flex;gap:8px;justify-content:flex-end;padding:10px 14px;border-top:1px solid #3a3a3a}.wt-dlg .bot span{padding:5px 14px;border-radius:6px;background:#3a3a3a}.wt-dlg .bot .p{background:#2f6fe0;color:#fff}
.wt-cur{position:absolute;left:0;top:0;width:20px;height:20px;z-index:20;transition:transform .8s cubic-bezier(.22,1,.36,1);pointer-events:none;opacity:0}
.wt-cur.on{opacity:1}.wt-cur svg{display:block;filter:drop-shadow(0 1px 2px rgba(0,0,0,.6))}
.wt-cur::after{content:"";position:absolute;left:-14px;top:-14px;width:28px;height:28px;border-radius:50%;border:2px solid #48d373;opacity:0;transform:scale(.4)}
.wt-cur.click::after{animation:wtclick .5s ease-out}
@keyframes wtclick{0%{opacity:.9;transform:scale(.4)}100%{opacity:0;transform:scale(1.4)}}
.wt-keys{position:absolute;left:50%;bottom:58px;transform:translateX(-50%) translateY(8px);display:flex;gap:6px;align-items:center;opacity:0;transition:opacity .2s,transform .25s;z-index:30;pointer-events:none}
.wt-keys.on{opacity:1;transform:translateX(-50%)}
.wt-keys kbd{font:600 18px ui-sans-serif,system-ui;color:#0a0a0a;background:#f8f8f8;border:0;border-bottom:3px solid #bdbdbd;border-radius:6px;padding:6px 12px;min-width:38px;text-align:center}
.wt-keys span{color:#fff;font:600 16px ui-sans-serif,system-ui;text-shadow:0 1px 3px #000}
.wt-cap{display:block;padding:14px 18px 16px;border-top:1px solid var(--b);min-height:118px}
.wt-cap .n{flex:none;font:500 12px var(--geist);color:var(--acct);background:var(--accs);border:1px solid var(--accb);border-radius:2px;padding:2px 7px;display:inline-block;line-height:1.4;margin:0 0 8px}
.wt .wt-cap h4{font:500 16px/1.3 var(--geist);margin:0 0 4px!important;padding:0;border:0;color:var(--t1)}
.wt .wt-cap p{margin:0}
.wt-cap.has-why{display:grid;grid-template-columns:minmax(0,1fr) 260px;gap:20px;align-items:start}
.wt-why{border-left:2px solid var(--accb);padding:2px 0 2px 14px}
.wt .wt-why b{display:block;font:500 12px var(--geist);color:var(--acct);margin:0 0 6px}
.wt .wt-cap .wt-why p{font-size:13px;line-height:1.55;color:var(--t2)}
@media (max-width:720px){.wt-cap.has-why{grid-template-columns:1fr}}
.wt-copy{margin-top:12px;border:1px solid var(--b);border-radius:4px;background:var(--s1,#111);overflow:hidden}
.wt-copyh{display:flex;align-items:center;justify-content:space-between;padding:6px 8px 6px 12px;border-bottom:1px solid var(--b);font:500 12px var(--geist);color:var(--t3,#8a8a8a)}
.wt-copyh button{font:500 12px var(--geist);color:var(--t1);background:transparent;border:1px solid var(--b);border-radius:2px;padding:3px 10px;cursor:pointer}
.wt-copyh button:hover{border-color:var(--t3,#8a8a8a)}
.wt .wt-copy pre{margin:0;padding:10px 12px;font:13px/1.55 var(--mono,ui-monospace,Menlo,monospace);color:var(--t1);white-space:pre-wrap;word-break:break-word;max-height:180px;overflow:auto;background:transparent;border:0}.wt-cap p{margin:0;font-size:14px;color:var(--t2)}
.wt-ctl{display:flex;align-items:center;gap:8px;padding:10px 12px;border-top:1px solid var(--b);flex-wrap:wrap}
.wt-ctl button{background:var(--raised);border:1px solid var(--b);color:var(--t1);border-radius:3px;height:30px;min-width:30px;padding:0 10px;font:500 12px var(--inter);cursor:pointer;display:inline-flex;align-items:center;gap:6px}
.wt-ctl button:hover{background:var(--hover)}
.wt-steps{display:flex;gap:4px;flex:1;min-width:160px}
.wt-steps button{flex:1;min-width:0;height:8px;padding:0;border-radius:1px;background:var(--muted);border:0;position:relative;overflow:hidden}
.wt-steps button i{position:absolute;inset:0;background:var(--acc);transform-origin:0 0;transform:scaleX(0)}
.wt-steps button.done i{transform:none}
.wt-note{font-size:12px;color:var(--t3);padding:0 16px 12px;margin:0}
`;
const st=document.createElement('style');st.textContent=CSS;document.head.appendChild(st);

const CURSOR='<svg width="20" height="22" viewBox="0 0 20 22"><path d="M2 1v17l4.5-4.2 3 7 3-1.3-3-6.8H16z" fill="#fff" stroke="#000" stroke-width="1.2" stroke-linejoin="round"/></svg>';
const PROMPT_LINES=['I am a biologist with no programming experience. Please set up ClawBio for me','and run its first demo, explaining what you are doing in plain language.','','1. Check whether Python 3.12 or newer is installed. If it is not, install it','   for my operating system and confirm it works.','2. Install ClawBio with: pip install clawbio','3. Run: clawbio run pharmgx --demo','4. Open the report it produces and explain the findings to me as you would to','   a colleague: which genes were tested, what each result means, and what the','   reproducibility bundle is for.','5. Then run: clawbio list','   and tell me which three skills you think I should try next and why.'];

function scene(os,app){
 const mac=os==='mac';
 return `<div class="wt-desk ${mac?'':'win'}">
 ${mac?`<div class="wt-menubar"><b></b><b>Finder</b><span>File</span><span>Edit</span><span>View</span><span>Go</span><span class="r">Sun 6:20 PM</span></div>
 <div class="wt-dock"><i style="background:#3b82f6;color:#fff">F</i><i style="background:#e8e8e8;color:#111">B</i><i style="background:#0c0c0c;color:#5fd38a;border:1px solid #444">&gt;_</i><i style="background:#d97757;color:#fff">C</i></div>`
 :`<div class="wt-taskbar"><i class="start"><svg width="18" height="18" viewBox="0 0 18 18"><g fill="#4cc2ff"><rect width="8.4" height="8.4"/><rect x="9.6" width="8.4" height="8.4"/><rect y="9.6" width="8.4" height="8.4"/><rect x="9.6" y="9.6" width="8.4" height="8.4"/></g></svg></i><i>🔍</i><i style="background:#2b5ea8">e</i><i style="background:#012456">&gt;_</i><i style="background:#d97757">C</i><span class="clock">6:20 PM<br>20/12/2026</span></div>`}
 <div class="wt-spot" data-el="spot"><span>⌕</span><span class="q" data-el="spotq"></span><div class="hit">▣ Terminal — Utilities</div></div>
 <div class="wt-start" data-el="start"><div class="sb" data-el="startq">Type here to search</div><div class="hit"><i>&gt;_</i><div><b>Windows PowerShell</b><br><span style="color:#aaa">App</span></div></div></div>
 <div class="wt-win" data-el="term" style="left:150px;top:70px;width:660px;height:400px">
   ${mac?`<div class="wt-bar"><span class="dots"><i></i><i></i><i></i></span><span class="t" data-el="ttitle">you — -zsh — 80×24</span></div>`:`<div class="wt-bar win"><span>▣</span><span data-el="ttitle">Windows PowerShell</span><span class="ctl">— ▢ ✕</span></div>`}
   <div class="wt-term ${mac?'':'ps'}" data-el="tbody"></div></div>
 <div class="wt-win wt-browser" data-el="browser" style="left:110px;top:60px;width:740px;height:420px">
   ${mac?`<div class="wt-bar"><span class="dots"><i></i><i></i><i></i></span></div>`:`<div class="wt-bar win"><span>Browser</span><span class="ctl">— ▢ ✕</span></div>`}
   <div class="url"><span>claude.com/download</span></div>
   <div class="page"><h3>Download Claude</h3><p>Claude for your desktop. Includes Claude Code in the Code tab, no terminal needed.</p>
   <span class="dl" data-el="dlbtn">Download for ${mac?'macOS':'Windows'}</span><span class="dl alt">${mac?'Windows':'macOS'}</span>
   <p style="margin-top:26px;font-size:12px;color:#888" data-el="dlnote"></p></div></div>
 <div class="wt-win wt-app" data-el="app" style="left:80px;top:46px;width:800px;height:440px">
   ${mac?`<div class="wt-bar"><span class="dots"><i></i><i></i><i></i></span><span class="t">Claude</span></div>`:`<div class="wt-bar win"><span>Claude</span><span class="ctl">— ▢ ✕</span></div>`}
   <div class="body"><div class="side"><div class="tab" data-el="tabchat">💬 Chat</div><div class="tab">◇ Cowork</div><div class="tab" data-el="tabcode">&lt;/&gt; Code</div><div class="lbl">Recents</div><div class="tab" style="color:#666">No sessions yet</div></div>
   <div class="main"><div class="hello" data-el="hello">Good evening</div><div class="msgs" data-el="msgs"></div>
   <div class="box" data-el="abox"><span class="ph">How can I help you today?</span></div>
   <div class="row2" data-el="row2" style="visibility:hidden"><span data-el="env">Local ▾</span><span data-el="folder">Choose folder ▾</span><span class="model">Model ▾</span></div></div></div></div>
 <div class="wt-pick" data-el="pick"><div class="h">Local</div><div class="hl">This computer</div><div class="h">Folder</div><div data-el="openf">Open folder…</div></div>
 <div class="wt-dlg" data-el="dlg"><div class="top">Choose a folder</div><div class="list"><div>📁 Desktop</div><div>📁 Documents</div><div data-el="newf" style="display:none">📁 clawbio-lab</div><div>📁 Downloads</div></div><div class="bot"><span data-el="newbtn">New Folder</span><span>Cancel</span><span class="p" data-el="openbtn">Open</span></div></div>
 <div class="wt-cur" data-el="cur">${CURSOR}</div>
 </div>`;
}

// ---- tracks: each chapter = [title, text, actions]
const T={
intro:{label:'Command line',hint:'',os:null,chapters:[
 ['Install ClawBio','Type this line into your terminal and press Enter. You only do this once.',[['instant',[['show','term'],['prompt']]],['focus',360,120,1.6],['typeln','pip install clawbio'],['keys','Enter'],['out','<span class="m">Collecting clawbio…</span>'],['wait',700],['out','<span class="g">✔</span> Successfully installed clawbio'],['prompt'],['focus',480,270,1]],'pip install clawbio','This puts ClawBio on your computer, the same way installing an app does. Everything it does from now on runs on your own machine, so your data stays with you.'],
 ['Run your first skill','Run the pharmacogenomics demo. It finishes in about two seconds.',[['focus',400,170,1.5],['typeln','clawbio run pharmgx --demo'],['keys','Enter'],['out','<span class="m">Running pharmgx on the Corpasome demo genome…</span>'],['wait',500],['out','Checked 12 genes that affect how the body handles medicines'],['wait',500],['out','<span class="g">✔</span> Report written to pharmgx_report/  <span class="m">(1.8 s)</span>'],['prompt'],['wait',600],['focus',480,270,1]],'clawbio run pharmgx --demo','A skill is one ready-made analysis. The demo option runs it on a public sample genome that comes with ClawBio, so you can see a real result before you use your own data.'],
 ['Look at what it made','List the output folder. There is a report you can read and a bundle for checking the work.',[['focus',400,260,1.5],['typeln','ls pharmgx_report'],['keys','Enter'],['out','report.md    result.json    figures/    reproducibility/'],['prompt'],['wait',900],['focus',480,270,1]],'ls pharmgx_report','The report is written for people. The reproducibility folder keeps the exact inputs, versions and commands, so a colleague or reviewer can rerun it and get the same answer.'],
 ['See the other skills','List everything ClawBio can do. Each line is a skill you can run the same way.',[['clear'],['prompt'],['focus',360,150,1.5],['typeln','clawbio list'],['keys','Enter'],['out','<span class="w">pharmgx</span>        Pharmacogenomics report\n<span class="w">nutrigx</span>        Nutrigenomics report\n<span class="w">gwas-lookup</span>    Look up a variant across 9 databases\n<span class="w">prs</span>            Polygenic risk scores\n<span class="w">scrna</span>          Single-cell RNA clustering\n<span class="m">… and 106 more</span>'],['prompt'],['wait',1400],['focus',480,270,1]],'clawbio list','Each skill packs the method, the tools and the checks for one task. You pick the task by name; you do not need to know the software behind it.']
]},
intro_claude:{label:'Claude Code',hint:'No commands to learn',os:null,chapters:[
 ['Add ClawBio to Claude Code','In Claude Code, type these two lines one at a time and press Enter after each.',[['instant',[['show','term'],['cwd','clawbio-lab'],['out','<span class="box"><span class="c">✻</span> Welcome to <b>Claude Code</b>\n\n  cwd: ~/clawbio-lab</span>'],['agentPrompt']]],['focus',380,170,1.5],['typeln','/plugin marketplace add ClawBio/ClawBio'],['keys','Enter'],['out','  ⎿  <span class="g">✔</span> Added marketplace ClawBio'],['agentPrompt'],['typeln','/plugin install clawbio'],['keys','Enter'],['out','  ⎿  <span class="g">✔</span> Installed clawbio  <span class="m">(skills ready)</span>'],['agentPrompt'],['wait',600],['focus',480,270,1]],'/plugin marketplace add ClawBio/ClawBio\n/plugin install clawbio','This plugs ClawBio straight into Claude Code, so its skills are there in every session. Each skill is a complete, tested prompt plus the scripts it runs, so you never have to write or repeat a long prompt yourself.'],
 ['Ask in plain English','Say what you want. Claude picks the right skill for you.',[['focus',380,230,1.4],['typeln','Run the pharmacogenomics demo and explain the results to me'],['keys','Enter'],['out','<span class="c">●</span> I\'ll use the ClawBio <span class="w">pharmgx</span> skill with its demo genome.'],['out','<span class="c">●</span> <span class="w">Bash</span>(clawbio run pharmgx --demo)'],['out','<span class="box">Do you want to proceed?\n<span class="sel">❯ 1. Yes</span>\n  2. Yes, and don\'t ask again this session\n  3. No, and tell Claude what to do differently</span>'],['wait',700],['keys','1'],['out','  ⎿  Report written to pharmgx_report/'],['focus',480,270,1]],'Run the pharmacogenomics demo and explain the results to me','Claude reads your request and matches it to a skill. The analysis is the skill\'s own tested script, not Claude making it up, so you get the same result each time.'],
 ['Read the answer','Claude explains the report in plain words. Ask follow-up questions the same way.',[['out','<span class="c">●</span> Done. The report checks genes such as <span class="w">CYP2D6</span> and <span class="w">CYP2C19</span>, which change how the body handles common medicines. Here is what each result means…'],['focus',420,330,1.4],['wait',2400],['focus',480,270,1]],'','Claude asked before it ran anything on your computer, and the report and its reproducibility bundle are saved in your folder for later.']
]},
usage_claude:{label:'In Claude Code',hint:'',os:null,chapters:[
 ['Install the plugin','Inside Claude Code, add the ClawBio marketplace, then install the plugin.',[['instant',[['show','term'],['cwd','clawbio-lab'],['out','<span class="box"><span class="c">✻</span> Welcome to <b>Claude Code</b>\n\n  cwd: ~/clawbio-lab</span>'],['agentPrompt']]],['focus',380,170,1.5],['typeln','/plugin marketplace add ClawBio/ClawBio'],['keys','Enter'],['out','  ⎿  <span class="g">✔</span> Added marketplace ClawBio'],['agentPrompt'],['typeln','/plugin install clawbio'],['keys','Enter'],['out','  ⎿  <span class="g">✔</span> Installed clawbio  <span class="m">(skills ready)</span>'],['agentPrompt'],['wait',600],['focus',480,270,1]],'/plugin marketplace add ClawBio/ClawBio\n/plugin install clawbio','Installing it as a plugin means every ClawBio skill is ready whenever you open Claude Code, in any folder. A skill already holds the full instructions and the code it runs, so a short request is enough.'],
 ['Use a slash command','Type / to see shortcuts. /run-demo runs any skill on its built-in sample data.',[['focus',380,200,1.5],['typeln','/'],['out','<span class="w">/analyse</span>       Analyse a file with the right skill\n<span class="w">/list-skills</span>   List available skills\n<span class="w">/run-demo</span>      Run a skill demo with sample data\n<span class="w">/new-skill</span>      Start a new skill from the template'],['wait',1200],['clear'],['agentPrompt'],['typeln','/run-demo nutrigx'],['keys','Enter'],['out','<span class="c">●</span> <span class="w">Bash</span>(clawbio run nutrigx --demo)'],['out','  ⎿  Report written to nutrigx_report/'],['agentPrompt'],['focus',480,270,1]],'/run-demo nutrigx','Slash commands are saved shortcuts. /analyse looks at a file and picks the right skill, /list-skills shows them all and /run-demo tries one safely on sample data.'],
 ['Analyse your own file','Point Claude at your file and say what you want. It asks before it runs anything.',[['focus',380,220,1.4],['typeln','/analyse ~/Downloads/my_23andme.txt'],['keys','Enter'],['out','<span class="c">●</span> This looks like a 23andMe raw data file. I\'ll run <span class="w">pharmgx</span> on it.'],['out','<span class="c">●</span> <span class="w">Bash</span>(clawbio run pharmgx --input ~/Downloads/my_23andme.txt --output results/)'],['out','<span class="box">Do you want to proceed?\n<span class="sel">❯ 1. Yes</span>\n  2. Yes, and don\'t ask again this session\n  3. No, and tell Claude what to do differently</span>'],['wait',700],['keys','1'],['out','  ⎿  Report written to results/'],['focus',480,270,1]],'/analyse ~/Downloads/my_23andme.txt','The skill\'s script reads and analyses the file on your computer. The Data handling page lists exactly what, if anything, leaves your machine.'],
 ['Ask follow-up questions','Keep going in plain English. Claude can run more skills on the same file.',[['agentPrompt'],['typeln','Which of these results should I discuss with a pharmacist?'],['keys','Enter'],['out','<span class="c">●</span> Two results are worth raising: your <span class="w">CYP2C19</span> result and your <span class="w">SLCO1B1</span> result. Here is why…'],['focus',420,320,1.4],['wait',2200],['focus',480,270,1]],'Which of these results should I discuss with a pharmacist?','Reports are for research and education. Treat them as a starting point for a conversation with a clinician or pharmacist, not as a diagnosis.']
]},
usage_cli:{label:'Command line',hint:'',os:null,chapters:[
 ['Try more demos','Every skill has a --demo mode. Run a few to see what they make.',[['instant',[['show','term'],['prompt']]],['focus',360,140,1.5],['typeln','clawbio run nutrigx --demo'],['keys','Enter'],['out','<span class="m">Running nutrigx on demo data…</span>'],['out','<span class="g">✔</span> Report written to nutrigx_report/'],['prompt'],['typeln','clawbio run gwas-lookup --demo'],['keys','Enter'],['out','<span class="g">✔</span> rs3798220 found in 9 databases. Report written to gwas_lookup_report/'],['prompt'],['focus',480,270,1]],'clawbio run nutrigx --demo\nclawbio run gwas-lookup --demo','Demos use public sample data, so they are safe to run anywhere and show you the shape of each report before you commit your own data.'],
 ['Run it on your own data','Give the skill your file with --input and choose where results go with --output.',[['clear'],['prompt'],['focus',420,140,1.45],['typeln','clawbio run pharmgx --input my_23andme.txt --output results/'],['keys','Enter'],['out','<span class="m">Reading my_23andme.txt…</span>'],['out','<span class="g">✔</span> Report written to results/'],['prompt'],['focus',480,270,1]],'clawbio run pharmgx --input my_23andme.txt --output results/','Same skill, same checks, your data. Keeping each run in its own output folder makes it easy to compare results and to share exactly what you ran.'],
 ['Use it from Python','In a notebook or script, one call runs a skill and hands back the result.',[['clear'],['prompt'],['focus',380,160,1.5],['typeln','python'],['keys','Enter'],['out','<span class="m">Python 3.12</span>'],['out','&gt;&gt;&gt; from clawbio import run_skill'],['out','&gt;&gt;&gt; result = run_skill("pharmgx", demo=True)'],['out','<span class="g">✔</span> Report written to pharmgx_report/'],['focus',480,270,1]],'from clawbio import run_skill\nresult = run_skill("pharmgx", demo=True)','Handy when ClawBio is one step in a bigger analysis: the result comes back as data you can plot, filter or join with your other tables.']
]},
app:{label:'Desktop app',hint:'No terminal',os:null,chapters:[
 ['Download the Claude app','Go to claude.com/download and download the app for your computer. It needs a paid Claude plan: Pro, Max, Team or Enterprise.',[['show','browser'],['focus',380,240,1.5],['click','dlbtn'],['text','dlnote','Downloading… then open the installer and drag Claude into Applications (Mac) or run it (Windows).'],['wait',1600],['focus',480,270,1]]],
 ['Open it and sign in','Open Claude from Applications (Mac) or the Start menu (Windows), then sign in with your Claude account.',[['hide','browser'],['show','app'],['wait',900],['cur',300,160],['wait',600]]],
 ['Click Code','In the sidebar, click Code. This is Claude Code, the agent, with buttons instead of a terminal.',[['focus',170,140,2],['click','tabcode'],['on','tabcode'],['off','tabchat'],['text','hello','What should we work on?'],['vis','row2'],['wait',800],['focus',480,270,1]]],
 ['Choose a folder','Under the prompt box, pick Local, then Open folder… and make a new empty folder called clawbio-lab. Claude works inside this one folder.',[['focus',330,440,1.8],['click','folder'],['show','pick'],['wait',700],['click','openf'],['hide','pick'],['show','dlg'],['focus',480,250,1.3],['click','newbtn'],['vis','newf'],['wait',500],['click','newf'],['addc','newf','hl'],['wait',500],['click','openbtn'],['hide','dlg'],['text','folder','clawbio-lab ▾'],['focus',330,440,1.8],['wait',1000],['focus',480,270,1]]],
 ['Paste the prompt','Copy the prompt below, paste it into the box and press Enter.',[['focus',480,380,1.5],['cur',480,400],['clickxy'],['keys','⌘|V','Ctrl|V'],['paste','abox'],['wait',900],['keys','Enter'],['send'],['focus',480,270,1]],PROMPT_LINES.join('\n')],
 ['Approve each step','Claude says what it wants to do before it does it. Read it, then click Allow. Here it checks Python and installs ClawBio.',[['msg','a','I\'ll start by checking which Python you have.'],['msg','tool','Bash  python3 --version\n⎿  Python 3.12'],['msg','a','Python is ready. Next I\'ll install ClawBio.'],['msg','ask','Allow Claude to run <b>pip install clawbio</b>?'],['focus',420,330,1.6],['click','askyes'],['wait',400],['msg','tool','Bash  pip install clawbio\n⎿  Successfully installed clawbio'],['focus',480,270,1]]],
 ['Read your first report','Claude runs the demo and explains the report in plain words. From here, just ask in English.',[['msg','tool','Bash  clawbio run pharmgx --demo\n⎿  Report written to the output folder'],['msg','a','Done. The report checks <b>CYP2D6</b>, <b>CYP2C19</b> and other genes that change how the body handles common medicines. I\'ll walk you through each result. The <b>reproducibility</b> folder keeps the exact commands and checksums, so anyone can rerun it.'],['focus',430,300,1.4],['wait',2600],['focus',480,270,1]]]
]},
mac:{label:'Mac terminal',hint:'',os:'mac',chapters:[
 ['Open Terminal','Press Cmd + Space, type Terminal and press Enter.',[['keys','⌘|Space'],['show','spot'],['focus',480,180,1.6],['type','spotq','Terminal'],['addc','spot','res'],['wait',500],['keys','Enter'],['hide','spot'],['show','term'],['prompt'],['focus',480,270,1]]],
 ['Install Claude Code','Copy the line below, paste it into Terminal with Cmd + V, and press Enter. Wait for it to finish.',[['focus',420,130,1.45],['pasteln','curl -fsSL https://claude.ai/install.sh | bash'],['keys','Enter'],['out','<span class="m">Installing Claude Code…</span>'],['wait',900],['out','<span class="g">✔</span> Claude Code installed'],['prompt'],['focus',480,270,1]],'curl -fsSL https://claude.ai/install.sh | bash'],
 ['Check it worked','Close Terminal, open a new one, then type claude --version. You should see a version number.',[['clear'],['prompt'],['focus',300,100,2],['typeln','claude --version'],['keys','Enter'],['out','2.x.x (Claude Code)'],['prompt'],['wait',600],['focus',480,270,1]],'claude --version'],
 ['Make a folder and start Claude','Make an empty folder for your work, go into it and start Claude. The first time, your browser opens to sign in. Say yes.',[['focus',330,150,1.7],['typeln','mkdir clawbio-lab'],['keys','Enter'],['prompt'],['typeln','cd clawbio-lab'],['keys','Enter'],['prompt','clawbio-lab'],['typeln','claude'],['keys','Enter'],['clear'],['out','<span class="box"><span class="c">✻</span> Welcome to <b>Claude Code</b>\n\n  cwd: ~/clawbio-lab</span>'],['out','<span class="m">Signed in. Type a message to start.</span>\n'],['agentPrompt'],['focus',480,270,1]],'mkdir clawbio-lab\ncd clawbio-lab\nclaude'],
 ['Paste the prompt','Copy the prompt below, paste it and press Enter.',[['focus',420,260,1.35],['pasteprompt'],['keys','Enter'],['wait',300],['focus',480,270,1]],PROMPT_LINES.join('\n')],
 ['Approve each step','Claude says what it will run before it runs it. Press 1 (Yes) for each step.',[['clear'],['out','<span class="c">●</span> I\'ll check which Python you have first.'],['out','<span class="c">●</span> <span class="w">Bash</span>(python3 --version)\n  ⎿  Python 3.12'],['out','<span class="c">●</span> <span class="w">Bash</span>(pip install clawbio)'],['out','<span class="box">Do you want to proceed?\n<span class="sel">❯ 1. Yes</span>\n  2. Yes, and don\'t ask again this session\n  3. No, and tell Claude what to do differently</span>'],['focus',300,230,1.8],['wait',900],['keys','1'],['out','  ⎿  Successfully installed clawbio'],['focus',480,270,1]]],
 ['Read your first report','Claude runs the demo and explains the report. From here, just ask in plain English.',[['out','<span class="c">●</span> <span class="w">Bash</span>(clawbio run pharmgx --demo)\n  ⎿  Report written to the output folder'],['out','<span class="c">●</span> Done. The report checks <span class="w">CYP2D6</span>, <span class="w">CYP2C19</span> and other genes that change how the body handles common medicines. Here is what each result means…'],['focus',420,320,1.5],['wait',2600],['focus',480,270,1]]]
]},
win:{label:'Windows terminal',hint:'',os:'win',chapters:[
 ['Open PowerShell','Press the Windows key, type PowerShell and press Enter.',[['keys','⊞ Win'],['show','start'],['focus',480,330,1.5],['type','startq','PowerShell'],['addc','start','res'],['wait',500],['keys','Enter'],['hide','start'],['show','term'],['prompt'],['focus',480,270,1]]],
 ['Install Claude Code','Copy the line below, paste it into PowerShell with a right click or Ctrl + V, and press Enter.',[['focus',420,130,1.45],['pasteln','irm https://claude.ai/install.ps1 | iex'],['keys','Enter'],['out','Installing Claude Code…'],['wait',900],['out','✔ Claude Code installed'],['prompt'],['focus',480,270,1]],'irm https://claude.ai/install.ps1 | iex'],
 ['Check it worked','Close PowerShell, open a new one, then type claude --version. You should see a version number.',[['clear'],['prompt'],['focus',300,100,2],['typeln','claude --version'],['keys','Enter'],['out','2.x.x (Claude Code)'],['prompt'],['wait',600],['focus',480,270,1]],'claude --version'],
 ['Make a folder and start Claude','Make an empty folder, go into it and start Claude. The first time, your browser opens to sign in. Say yes.',[['focus',330,150,1.7],['typeln','mkdir clawbio-lab'],['keys','Enter'],['prompt'],['typeln','cd clawbio-lab'],['keys','Enter'],['prompt','clawbio-lab'],['typeln','claude'],['keys','Enter'],['clear'],['out','<span class="box"><span class="c">✻</span> Welcome to <b>Claude Code</b>\n\n  cwd: C:\\Users\\you\\clawbio-lab</span>'],['out','Signed in. Type a message to start.\n'],['agentPrompt'],['focus',480,270,1]],'mkdir clawbio-lab\ncd clawbio-lab\nclaude'],
 ['Paste the prompt','Copy the prompt below, paste it and press Enter.',[['focus',420,260,1.35],['pasteprompt'],['keys','Enter'],['wait',300],['focus',480,270,1]],PROMPT_LINES.join('\n')],
 ['Approve each step','Claude says what it will run before it runs it. Press 1 (Yes) for each step.',[['clear'],['out','● I\'ll check which Python you have first.'],['out','● <span class="w">Bash</span>(python --version)\n  ⎿  Python 3.12'],['out','● <span class="w">Bash</span>(pip install clawbio)'],['out','<span class="box">Do you want to proceed?\n<span class="sel">❯ 1. Yes</span>\n  2. Yes, and don\'t ask again this session\n  3. No, and tell Claude what to do differently</span>'],['focus',300,230,1.8],['wait',900],['keys','1'],['out','  ⎿  Successfully installed clawbio'],['focus',480,270,1]]],
 ['Read your first report','Claude runs the demo and explains the report. From here, just ask in plain English.',[['out','● <span class="w">Bash</span>(clawbio run pharmgx --demo)\n  ⎿  Report written to the output folder'],['out','● Done. The report checks <span class="w">CYP2D6</span>, <span class="w">CYP2C19</span> and other genes that change how the body handles common medicines. Here is what each result means…'],['focus',420,320,1.5],['wait',2600],['focus',480,270,1]]]
]}
};

class Walk{
 constructor(el,start,opt){this.auto=!(opt&&opt.autoplay===false);this.keys=(opt&&opt.tracks)||['app','mac','win'];if(!this.keys.includes(start))start=this.keys[0];
  this.el=el;this.track=start||'app';this.os=/Win/.test(navigator.platform)?'win':'mac';this.token=0;this.paused=true;this.ch=0;
  this.reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  el.className='wt'+((opt&&opt.tracks&&opt.tracks.length<2)?' one':'');
  el.innerHTML=`<div class="wt-tabs" role="tablist">${this.keys.map(k=>[k,T[k]]).map(([k,t])=>`<button type="button" role="tab" data-t="${k}">${t.label}${t.hint?`<small>${t.hint}</small>`:''}</button>`).join('')}</div>
  <div class="wt-view"><div class="wt-stage"><div class="wt-world"></div><div class="wt-keys" aria-hidden="true"></div></div></div>
  <div class="wt-cap" aria-live="polite"><div class="wt-main"><span class="n"></span><h4></h4><p></p><div class="wt-copy" hidden><div class="wt-copyh"><span>Copy this</span><button type="button" data-a="copy">Copy</button></div><pre></pre></div></div><aside class="wt-why" hidden><b>Why this step</b><p></p></aside></div>
  <div class="wt-ctl"><button type="button" data-a="play" aria-label="Play">▶ Play</button><button type="button" data-a="prev" aria-label="Previous step">‹</button><button type="button" data-a="next" aria-label="Next step">›</button><div class="wt-steps"></div><button type="button" data-a="restart">Restart</button></div>
  <p class="wt-note">A drawn walkthrough, not a screen recording. Command output is shortened.</p>`;
  this.view=el.querySelector('.wt-view');this.stage=el.querySelector('.wt-stage');this.world=el.querySelector('.wt-world');this.keysEl=el.querySelector('.wt-keys');
  el.querySelectorAll('.wt-tabs button').forEach(b=>b.addEventListener('click',()=>this.load(b.dataset.t,0,!this.paused)));
  el.querySelector('[data-a=play]').addEventListener('click',()=>this.paused?this.play():this.pause());
  el.querySelector('[data-a=prev]').addEventListener('click',()=>this.load(this.track,Math.max(0,this.ch-1),!this.paused));
  el.querySelector('[data-a=next]').addEventListener('click',()=>this.load(this.track,Math.min(T[this.track].chapters.length-1,this.ch+1),!this.paused));
  el.querySelector('[data-a=restart]').addEventListener('click',()=>this.load(this.track,0,true));
  new ResizeObserver(()=>this.fit()).observe(this.view);this.fit();
  this.load(this.track,0,this.auto);
 }
 fit(){const s=this.view.clientWidth/960;this.stage.style.transform=`scale(${s})`}
 $(k){return this.world.querySelector(`[data-el="${k}"]`)}
 load(track,ch,autoplay){
  this.track=track;const t=T[track];const os=t.os||this.os;this.curOS=os;
  this.el.querySelectorAll('.wt-tabs button').forEach(b=>b.classList.toggle('on',b.dataset.t===track));
  this.world.innerHTML=scene(os,track==='app');if(t.start)this.cwd=t.start;this.world.style.transform='none';this.tbuf=[];this.line='';this.cwd='~';
  this.el.querySelector('.wt-steps').innerHTML=t.chapters.map((c,i)=>`<button type="button" aria-label="Step ${i+1}: ${c[0]}" title="${c[0]}"><i></i></button>`).join('');
  this.el.querySelectorAll('.wt-steps button').forEach((b,i)=>b.addEventListener('click',()=>this.load(this.track,i,!this.paused)));
  const tok=++this.token;this.ch=ch;
  // fast-forward earlier chapters
  this.el.classList.add('fast');this.fast=true;
  (async()=>{try{for(let i=0;i<ch;i++)await this.chapter(i,tok);}catch(e){if(e!=='abort')throw e}
   this.fast=false;this.el.classList.remove('fast');void this.world.offsetWidth;
   if(tok!==this.token)return;this.caption(ch);this.paused=!autoplay;this.btn();if(autoplay)this.run(tok);else this.runWhenPlayed=tok;})();
 }
 caption(i){const c=T[this.track].chapters[i];this.el.querySelector('.wt-cap .n').textContent=`Step ${i+1} of ${T[this.track].chapters.length}`;this.el.querySelector('.wt-cap h4').textContent=c[0];this.el.querySelector('.wt-main>p').textContent=c[1];{const w=this.el.querySelector('.wt-why');w.hidden=!c[4];w.querySelector('p').textContent=c[4]||'';this.el.querySelector('.wt-cap').classList.toggle('has-why',!!c[4])}{const cb=this.el.querySelector('.wt-copy');cb.hidden=!c[3];cb.querySelector('pre').textContent=c[3]||'';const b=cb.querySelector('button');b.textContent='Copy';b.onclick=()=>{const v=c[3];const ok=()=>{b.textContent='Copied';setTimeout(()=>b.textContent='Copy',1600)};const fb=()=>{const t=document.createElement('textarea');t.value=v;t.style.position='fixed';t.style.opacity='0';document.body.appendChild(t);t.select();try{document.execCommand('copy')}catch(e){}t.remove();ok()};navigator.clipboard&&navigator.clipboard.writeText?navigator.clipboard.writeText(v).then(ok,fb):fb()}}
  this.el.querySelectorAll('.wt-steps button').forEach((b,k)=>{b.classList.toggle('done',k<i);b.querySelector('i').style.transform=k<i?'none':'scaleX(0)'})}
 btn(){const b=this.el.querySelector('[data-a=play]');b.textContent=this.paused?'▶ Play':'❚❚ Pause';b.setAttribute('aria-label',this.paused?'Play':'Pause')}
 play(){this.paused=false;this.btn();if(this.runWhenPlayed===this.token){this.runWhenPlayed=null;this.run(this.token)}if(this.ended){this.ended=false;this.load(this.track,0,true)}}
 pause(){this.paused=true;this.btn()}
 async run(tok){try{for(let i=this.ch;i<T[this.track].chapters.length;i++){this.ch=i;this.caption(i);const bar=this.el.querySelectorAll('.wt-steps button i')[i];this.cbar=bar;await this.chapter(i,tok);bar.style.transform='none';await this.wait(900,tok)}
  this.ended=true;this.paused=true;this.btn();this.el.querySelector('[data-a=play]').textContent='↻ Replay';this.el.dispatchEvent(new CustomEvent('wt-end'));}catch(e){if(e!=='abort')throw e}}
 async wait(ms,tok){if(!this.el.isConnected){this.token++;throw 'abort'}if(this.fast){if(tok!==this.token)throw 'abort';return}let left=ms;while(left>0){if(tok!==this.token)throw 'abort';await new Promise(r=>setTimeout(r,50));if(!this.paused)left-=50}if(tok!==this.token)throw 'abort'}
 async chapter(i,tok){const acts=T[this.track].chapters[i][2];for(const a of acts){await this.act(a,tok)}}
 term(){const b=this.$('tbody');b.innerHTML=this.tbuf.join('\n')+(this.tbuf.length?'\n':'')+this.line+'<span class="wt-caret"></span>';}
 ps(){return this.curOS==='mac'?`<span class="g">you@mac</span> <span class="b">${this.cwd}</span> % `:`PS C:\\Users\\you${this.cwd==='~'?'':'\\'+this.cwd}&gt; `}
 async act(a,tok){const [k,...p]=a,W=(ms)=>this.wait(ms,tok);
  switch(k){
  case 'show':this.$(p[0]).classList.add('on');await W(400);break;
  case 'hide':this.$(p[0]).classList.remove('on');await W(200);break;
  case 'on':this.$(p[0]).classList.add('on');break;
  case 'off':this.$(p[0]).classList.remove('on');break;
  case 'vis':this.$(p[0]).style.visibility='visible';this.$(p[0]).style.display='';break;
  case 'addc':this.$(p[0]).classList.add(p[1]);break;
  case 'text':this.$(p[0]).textContent=p[1];break;
  case 'wait':await W(p[0]);break;
  case 'focus':{if(this.reduce&&!this.fast){break}const [x,y,s]=p;let tx=480-x*s,ty=270-y*s;tx=Math.min(0,Math.max(960-960*s,tx));ty=Math.min(0,Math.max(540-540*s,ty));this.world.style.transform=s===1?'none':`translate(${tx}px,${ty}px) scale(${s})`;await W(s===1?700:1100);break}
  case 'cur':{const c=this.$('cur');c.classList.add('on');c.style.transform=`translate(${p[0]}px,${p[1]}px)`;this.cx=p[0];this.cy=p[1];await W(850);break}
  case 'click':{const el=p[0]==='askyes'?this.world.querySelector('.ask .yes'):this.$(p[0]);if(el){const r=el.getBoundingClientRect(),w=this.world.getBoundingClientRect(),sc=w.width/960;const x=(r.left-w.left+r.width/2)/sc,y=(r.top-w.top+r.height/2)/sc;const c=this.$('cur');c.classList.add('on');c.style.transform=`translate(${x}px,${y}px)`;await W(800)}
   await this.act(['clickxy'],tok);if(p[0]==='askyes'&&el){el.parentElement.parentElement.innerHTML='Allowed: <b>pip install clawbio</b>';}break}
  case 'clickxy':{const c=this.$('cur');c.classList.remove('click');void c.offsetWidth;c.classList.add('click');await W(450);break}
  case 'keys':{const combo=(this.curOS==='win'&&p[1])?p[1]:p[0];this.keysEl.innerHTML=combo.split('|').map(x=>`<kbd>${x}</kbd>`).join('<span>+</span>');this.keysEl.classList.add('on');await W(900);this.keysEl.classList.remove('on');await W(200);break}
  case 'type':{const el=this.$(p[0]);el.textContent='';for(const ch of p[1]){el.textContent+=ch;await W(90)}break}
  case 'prompt':{if(p[0])this.cwd=p[0];if(this.line)this.tbuf.push(this.line);this.line=this.ps();this.term();await W(300);break}
  case 'typeln':{for(const ch of p[0]){this.line+=ch.replace('<','&lt;');this.term();await W(55)}await W(250);break}
  case 'pasteln':{await this.act(['keys','⌘|V','Ctrl|V'],tok);this.line+=p[0];this.term();await W(600);break}
  case 'out':{if(this.line)this.tbuf.push(this.line);this.line='';this.tbuf.push(p[0]);this.term();await W(700);break}
  case 'clear':this.tbuf=[];this.line='';this.term();break;
  case 'instant':{const f=this.fast;this.fast=true;try{for(const x of p[0])await this.act(x,tok)}finally{this.fast=f}break}
  case 'cwd':this.cwd=p[0];break;
  case 'agentPrompt':this.line='<span class="m">────────────────────────────────────────</span>\n<span class="w">&gt;</span> ';this.term();await W(300);break;
  case 'pasteprompt':{await this.act(['keys','⌘|V','Ctrl|V'],tok);this.line+=PROMPT_LINES.slice(0,7).join('\n  ')+'\n  <span class="m">… (5 more lines)</span>';this.term();await W(1600);break}
  case 'paste':{const b=this.$(p[0]);b.textContent=PROMPT_LINES.slice(0,6).join('\n')+'\n…';await W(300);break}
  case 'send':{const b=this.$('abox');this.$('hello').style.display='none';const m=document.createElement('div');m.className='u';m.textContent=PROMPT_LINES.slice(0,2).join(' ')+' …';this.$('msgs').appendChild(m);b.innerHTML='<span class="ph">Reply to Claude…</span>';await W(700);break}
  case 'msg':{const m=document.createElement('div');m.className=p[0];if(p[0]==='ask'){m.innerHTML=p[1]+'<div class="row"><span class="yes">Allow</span><span>Deny</span></div>'}else if(p[0]==='tool'){m.textContent=p[1]}else m.innerHTML=p[1];const box=this.$('msgs');box.appendChild(m);while(box.scrollHeight>box.clientHeight&&box.children.length>2)box.removeChild(box.firstChild);await W(p[0]==='ask'?500:900);break}
  }
 }
}
window.ClawWalkthrough=Walk;
})();
