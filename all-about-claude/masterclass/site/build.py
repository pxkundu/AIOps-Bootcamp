#!/usr/bin/env python3
"""
build.py — generate the interactive week landing pages.

Reads weeks.json and writes a self-contained index.html into each week folder,
a hub page at masterclass/index.html, and a redirect at the repository root.

The pages carry no external dependencies — no CDN, no fonts, no analytics — so
the same file works from a local checkout, from htmlpreview, and from GitHub
Pages without changing anything.

    python3 site/build.py            # write the pages
    python3 site/build.py --check    # verify every link target exists
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
MASTERCLASS = SITE.parent
REPO_ROOT = MASTERCLASS.parent.parent

CSS = """
*,*::before,*::after{box-sizing:border-box}
:root{
  --bg:#0b0d13; --panel:#141824; --panel2:#1b2030; --line:#262c3d;
  --ink:#e8ebf2; --mute:#99a1b8;
  --accent:ACCENT; --accent2:ACCENT2;
  --radius:14px;
}
html{scroll-behavior:smooth}
body{
  margin:0;background:var(--bg);color:var(--ink);
  font:16px/1.65 ui-sans-serif,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  -webkit-font-smoothing:antialiased;
}
a{color:var(--accent2);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1080px;margin:0 auto;padding:0 22px}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.88em;
  background:#0006;border:1px solid var(--line);border-radius:5px;padding:.1em .38em}

/* hero */
.hero{position:relative;overflow:hidden;border-bottom:1px solid var(--line);
  background:radial-gradient(1100px 420px at 12% -8%,color-mix(in srgb,var(--accent) 34%,transparent),transparent 60%),
             radial-gradient(900px 400px at 92% 0%,color-mix(in srgb,var(--accent2) 20%,transparent),transparent 62%),
             linear-gradient(180deg,#10131d,#0b0d13)}
.hero::after{content:"";position:absolute;inset:0;pointer-events:none;
  background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);
  background-size:52px 52px;opacity:.16;mask-image:linear-gradient(180deg,#000,transparent 72%)}
.hero .wrap{position:relative;z-index:1;padding:40px 22px 34px}
.crumb{font-size:13px;color:var(--mute);margin-bottom:20px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.crumb a{color:var(--mute)}
.badges{display:flex;gap:9px;align-items:center;flex-wrap:wrap;margin-bottom:14px}
.pill{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:650;letter-spacing:.3px;
  padding:5px 11px;border-radius:999px;border:1px solid var(--line);background:#ffffff08;color:var(--mute)}
.pill.on{border-color:color-mix(in srgb,var(--accent) 55%,transparent);
  background:color-mix(in srgb,var(--accent) 17%,transparent);color:#fff}
h1{margin:0 0 12px;font-size:clamp(30px,5vw,46px);line-height:1.1;letter-spacing:-.025em;font-weight:800}
.theme{margin:0;max-width:72ch;font-size:clamp(16px,2vw,19px);color:#c6cce0;
  border-left:3px solid var(--accent);padding-left:16px}

/* stats */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin-top:30px}
.stat{background:#ffffff07;border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
.stat b{display:block;font-size:25px;font-weight:800;letter-spacing:-.02em;line-height:1.2}
.stat span{font-size:11.5px;color:var(--mute);text-transform:uppercase;letter-spacing:.9px;font-weight:650}

/* progress */
.prog{display:flex;align-items:center;gap:18px;margin-top:26px;background:#ffffff07;
  border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;flex-wrap:wrap}
.ring{width:62px;height:62px;flex:0 0 auto}
.ring circle{fill:none;stroke-width:7}
.ring .bgc{stroke:#ffffff14}
.ring .fg{stroke:var(--accent);stroke-linecap:round;transition:stroke-dashoffset .5s ease}
.ring text{fill:var(--ink);font-size:15px;font-weight:800;text-anchor:middle}
.prog .t{flex:1;min-width:190px}
.prog .t b{display:block;font-size:15px}
.prog .t span{font-size:13px;color:var(--mute)}
.btn{font:inherit;font-size:13px;font-weight:650;cursor:pointer;color:var(--ink);
  background:#ffffff0d;border:1px solid var(--line);border-radius:9px;padding:8px 13px}
.btn:hover{background:#ffffff18;border-color:var(--accent)}

/* tabs */
.tabs{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 97%,transparent);
  backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
.tabs .wrap{display:flex;gap:4px;overflow-x:auto}
.tab{font:inherit;font-size:14px;font-weight:650;cursor:pointer;white-space:nowrap;
  background:none;border:0;border-bottom:2px solid transparent;color:var(--mute);padding:14px 15px}
.tab:hover{color:var(--ink)}
.tab[aria-selected=true]{color:#fff;border-bottom-color:var(--accent)}

section.panel{display:none;padding:34px 0 10px}
section.panel.show{display:block}
h2{font-size:21px;margin:0 0 6px;letter-spacing:-.015em}
.sub{color:var(--mute);font-size:14.5px;margin:0 0 20px}

/* prose */
.why{background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:var(--radius);padding:20px 22px;margin-bottom:18px}
.why p{margin:0 0 12px;color:#c6cce0}.why p:last-child{margin:0}
.payoff{background:color-mix(in srgb,var(--accent) 11%,var(--panel));
  border:1px solid color-mix(in srgb,var(--accent) 34%,transparent);
  border-radius:var(--radius);padding:18px 22px;margin-bottom:24px}
.payoff b{display:block;font-size:11.5px;text-transform:uppercase;letter-spacing:1px;
  color:var(--accent2);margin-bottom:7px}
.payoff p{margin:0;font-size:16.5px}

/* day cards */
.days{display:flex;flex-direction:column;gap:10px}
.day{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  overflow:hidden;transition:border-color .18s,transform .18s}
.day:hover{border-color:color-mix(in srgb,var(--accent) 48%,transparent)}
.day.done{border-color:color-mix(in srgb,var(--accent) 40%,transparent);
  background:color-mix(in srgb,var(--accent) 7%,var(--panel))}
.dhead{display:flex;align-items:center;gap:14px;padding:15px 18px;cursor:pointer;user-select:none}
.dnum{flex:0 0 auto;width:40px;height:40px;border-radius:11px;display:grid;place-items:center;
  font-weight:800;font-size:15px;background:color-mix(in srgb,var(--accent) 22%,transparent);
  color:#fff;border:1px solid color-mix(in srgb,var(--accent) 42%,transparent)}
.dmeta{flex:1;min-width:0}
.dmeta b{display:block;font-size:16px;font-weight:700;letter-spacing:-.01em}
.dmeta span{font-size:13.5px;color:var(--mute)}
.chev{flex:0 0 auto;color:var(--mute);transition:transform .2s;font-size:13px}
.day[open-state=true] .chev{transform:rotate(90deg)}
.dbody{display:none;padding:0 18px 17px 72px;border-top:1px solid var(--line);margin-top:2px;padding-top:15px}
.day[open-state=true] .dbody{display:block}
.kv{display:flex;gap:9px;font-size:14px;flex-wrap:wrap}
.kv b{color:var(--mute);font-weight:650}
.dsum{display:flex;gap:28px;flex-wrap:wrap;margin-bottom:15px}

/* the per-day learning index, read out of the day guide at build time */
.dindex{display:grid;grid-template-columns:repeat(auto-fit,minmax(212px,1fr));gap:18px;
  background:#00000038;border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.idx h4{margin:0 0 9px;font-size:11.5px;text-transform:uppercase;letter-spacing:.9px;
  color:var(--mute);display:flex;align-items:center;gap:7px}
.idx h4 i{font-style:normal;color:var(--accent2);font-size:14px}
.idx h4 em{font-style:normal;margin-left:auto;text-transform:none;letter-spacing:0;font-size:11px;opacity:.75}
.idx ol,.idx ul{margin:0;padding-left:17px;display:flex;flex-direction:column;gap:5px}
.idx li{font-size:13.5px;line-height:1.45;color:#c6cce0}
.idx li::marker{color:var(--mute)}
.idx ul.dw{list-style:none;padding-left:0}
.idx ul.dw li{padding-left:19px;position:relative}
.idx ul.dw li::before{content:"\\2610";position:absolute;left:0;color:var(--accent2)}
.drefs{margin-top:15px}
.drefs h4{margin:0 0 9px;font-size:11.5px;text-transform:uppercase;letter-spacing:.9px;color:var(--mute)}
.reflist{display:flex;flex-wrap:wrap;gap:7px}
.ref{display:inline-flex;align-items:center;gap:7px;font-size:12.5px;padding:5px 10px;
  border-radius:8px;background:#ffffff08;border:1px solid var(--line);color:var(--ink);text-decoration:none}
.ref:hover{border-color:var(--accent);text-decoration:none}
.ref code{background:none;border:0;padding:0;font-size:12.5px}
.rk{font-size:10px;font-weight:750;letter-spacing:.5px;text-transform:uppercase;
  color:var(--accent2);background:color-mix(in srgb,var(--accent) 20%,transparent);
  border-radius:4px;padding:1px 5px}
.qn{font-size:12.5px;color:var(--mute)}
.dact{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:15px}
.lnk{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:650;
  padding:8px 13px;border-radius:9px;text-decoration:none;
  background:color-mix(in srgb,var(--accent) 20%,transparent);color:#fff;
  border:1px solid color-mix(in srgb,var(--accent) 40%,transparent)}
.lnk:hover{background:color-mix(in srgb,var(--accent) 32%,transparent);text-decoration:none}
.chk{display:inline-flex;align-items:center;gap:7px;font-size:13px;color:var(--mute);cursor:pointer}
.chk input{width:16px;height:16px;accent-color:var(--accent);cursor:pointer}

/* grids */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(258px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:15px 17px}
.card b{display:block;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  font-size:13.5px;color:var(--accent2);margin-bottom:5px;word-break:break-all}
.card span{font-size:13.5px;color:var(--mute)}
.olist{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:10px}
.olist li{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  padding:14px 17px 14px 46px;position:relative;font-size:15px}
.olist li::before{content:"✓";position:absolute;left:17px;top:13px;font-weight:800;color:var(--accent)}

/* callout */
.note{background:var(--panel2);border:1px solid var(--line);border-radius:var(--radius);
  padding:16px 19px;font-size:14.5px;color:var(--mute);margin-top:22px}
.note b{color:var(--ink)}

/* scroll reveal — only armed when JS is running, so no-JS still shows content */
.js .reveal{opacity:0;transform:translateY(14px)}
.js .reveal.in{opacity:1;transform:none;
  transition:opacity .55s ease,transform .55s cubic-bezier(.2,.7,.3,1)}

/* guided tour */
.tour-ov{position:fixed;inset:0;z-index:900;background:transparent;cursor:default}
.tour-spot{position:fixed;z-index:901;border-radius:14px;pointer-events:none;
  box-shadow:0 0 0 9999px rgba(4,6,11,.82),0 0 0 2px var(--accent),
             0 0 30px color-mix(in srgb,var(--accent) 55%,transparent);
  transition:top .5s cubic-bezier(.4,0,.2,1),left .5s cubic-bezier(.4,0,.2,1),
             width .5s cubic-bezier(.4,0,.2,1),height .5s cubic-bezier(.4,0,.2,1)}
.tour-spot::after{content:"";position:absolute;inset:-3px;border-radius:16px;
  border:2px solid var(--accent);animation:tpulse 2.1s ease-out infinite}
@keyframes tpulse{0%{transform:scale(1);opacity:.85}70%{transform:scale(1.035);opacity:0}100%{opacity:0}}
.tour-tip{position:fixed;z-index:902;width:min(360px,calc(100vw - 32px));
  background:var(--panel2);border:1px solid var(--line);border-radius:14px;padding:17px 19px;
  box-shadow:0 24px 64px rgba(0,0,0,.62);opacity:0;transform:translateY(9px);
  transition:opacity .32s ease,transform .32s cubic-bezier(.2,.7,.3,1)}
.tour-tip.in{opacity:1;transform:none}
.tour-tip .tstep{font-size:11px;letter-spacing:1px;text-transform:uppercase;
  font-weight:750;color:var(--accent2)}
.tour-tip h5{margin:7px 0;font-size:16.5px;letter-spacing:-.012em;font-weight:750}
.tour-tip p{margin:0 0 15px;font-size:14px;color:var(--mute);line-height:1.6}
.tour-nav{display:flex;align-items:center;gap:8px}
.tdots{display:flex;gap:5px;margin-right:auto}
.tdots i{width:6px;height:6px;border-radius:50%;background:#ffffff26;
  display:block;transition:width .3s,background .3s,border-radius .3s}
.tdots i.on{background:var(--accent);width:18px;border-radius:3px}
.btn.go{background:var(--accent);border-color:var(--accent);color:#fff}
.btn.go:hover{filter:brightness(1.12)}
.tcaret{position:absolute;width:12px;height:12px;background:var(--panel2);
  border-left:1px solid var(--line);border-top:1px solid var(--line)}
.tour-tip.below .tcaret{top:-7px;transform:rotate(45deg)}
.tour-tip.above .tcaret{bottom:-7px;transform:rotate(225deg)}
.tour-tip.free .tcaret{display:none}
/* keep tour targets clear of the sticky tab bar when scrolled to */
.day,.dindex,.drefs,.grid,.olist,.why,.payoff,.stats,.prog,.fnav,.tabs{scroll-margin-top:84px}
@media(prefers-reduced-motion:reduce){
  .js .reveal{opacity:1;transform:none}
  .tour-spot,.tour-tip{transition:none}
  .tour-spot::after{animation:none}
}

/* footer */
footer{border-top:1px solid var(--line);margin-top:46px;padding:26px 0 48px}
.fnav{display:flex;gap:12px;justify-content:space-between;flex-wrap:wrap}
.fnav a{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  padding:13px 17px;font-size:14px;font-weight:650;color:var(--ink);flex:1;min-width:210px}
.fnav a:hover{border-color:var(--accent);text-decoration:none}
.fnav span{display:block;font-size:11.5px;color:var(--mute);text-transform:uppercase;letter-spacing:.9px}
.credit{text-align:center;color:var(--mute);font-size:13px;margin-top:24px}
@media(max-width:620px){.dbody{padding-left:18px}.hero .wrap{padding:28px 22px 26px}}
"""

ENGINE_JS = """
var RM = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

function mcReveal(){
  var els=[].slice.call(document.querySelectorAll('.reveal'));
  if(RM || !window.IntersectionObserver){
    els.forEach(function(e){e.classList.add('in')}); return;
  }
  var io=new IntersectionObserver(function(entries){
    entries.forEach(function(en){
      if(!en.isIntersecting) return;
      var el=en.target;
      var sibs=[].slice.call(el.parentElement.children).filter(function(c){
        return c.classList.contains('reveal')});
      el.style.transitionDelay=Math.min(sibs.indexOf(el),6)*45+'ms';
      el.classList.add('in'); io.unobserve(el);
    });
  },{threshold:.08,rootMargin:'0px 0px -40px 0px'});
  els.forEach(function(e){io.observe(e)});
}

/* A spotlight that travels between sections, with a card explaining each one. */
function mcTour(steps,key,switchTab,btn){
  var i=0, ov, spot, tip, live=false;

  // Smooth scrolling has no completion event, so wait for the offset to settle.
  function settle(cb){
    if(RM) return cb();
    var last=-1, same=0, frames=0;
    (function poll(){
      var y=Math.round(window.scrollY);
      same = y===last ? same+1 : 0; last=y; frames++;
      if(same>2 || frames>60) return cb();
      requestAnimationFrame(poll);
    })();
  }

  function place(){
    var s=steps[i];
    if(s.tab && switchTab) switchTab(s.tab);
    if(s.pre) s.pre();
    var el=document.querySelector(s.el);
    if(!el) return i<steps.length-1 ? (i++, place()) : end();
    // Tall targets (an expanded day card) read better anchored at their top.
    var tall=el.getBoundingClientRect().height > innerHeight*0.6;
    el.scrollIntoView({block:s.block||(tall?'start':'center'),
                       behavior:RM?'auto':'smooth'});
    tip.classList.remove('in');
    settle(function(){
      var r=el.getBoundingClientRect(), p=s.pad==null?10:s.pad;
      spot.style.left=(r.left-p)+'px';     spot.style.top=(r.top-p)+'px';
      spot.style.width=(r.width+p*2)+'px'; spot.style.height=(r.height+p*2)+'px';

      var dots=''; for(var n=0;n<steps.length;n++) dots+='<i class="'+(n===i?'on':'')+'"></i>';
      tip.innerHTML='<div class="tcaret"></div>'+
        '<div class="tstep">Step '+(i+1)+' of '+steps.length+'</div>'+
        '<h5>'+s.title+'</h5><p>'+s.body+'</p>'+
        '<div class="tour-nav"><div class="tdots">'+dots+'</div>'+
        (i? '<button class="btn" data-t="back">Back</button>'
          : '<button class="btn" data-t="skip">Skip</button>')+
        '<button class="btn go" data-t="next">'+
        (i===steps.length-1?'Finish':'Next')+'</button></div>';

      // Anchor the card under or over the target when it fits entirely on
      // screen; otherwise float it in a corner rather than let it run off.
      var th=tip.offsetHeight, tw=tip.offsetWidth;
      var belowTop=r.bottom+p+14, aboveTop=r.top-p-14-th;
      var fitsBelow=belowTop+th<=innerHeight-12, fitsAbove=aboveTop>=12;
      if(fitsBelow||fitsAbove){
        var below=fitsBelow, top=below?belowTop:aboveTop;
        var left=Math.max(16,Math.min(r.left+r.width/2-tw/2, innerWidth-tw-16));
        tip.style.top=top+'px'; tip.style.left=left+'px';
        tip.className='tour-tip '+(below?'below':'above');
        tip.querySelector('.tcaret').style.left=
          Math.max(14,Math.min(r.left+r.width/2-left-6, tw-26))+'px';
      } else {
        tip.style.top=(innerHeight-th-22)+'px';
        tip.style.left=Math.max(16,innerWidth-tw-24)+'px';
        tip.className='tour-tip free';
      }
      requestAnimationFrame(function(){tip.classList.add('in')});
    });
  }

  function next(){ i<steps.length-1 ? (i++, place()) : end(); }
  function back(){ if(i){ i--; place(); } }

  function end(){
    live=false;
    document.removeEventListener('keydown',keys);
    window.removeEventListener('resize',place);
    [ov,spot,tip].forEach(function(n){ if(n) n.remove() });
    try{localStorage.setItem(key,'1')}catch(e){}
    if(btn) btn.textContent='Guided tour';
  }

  function keys(e){
    if(e.key==='Escape') end();
    else if(e.key==='ArrowRight') next();
    else if(e.key==='ArrowLeft') back();
  }

  function start(){
    if(live) return; live=true;
    ov=document.createElement('div');   ov.className='tour-ov';
    spot=document.createElement('div'); spot.className='tour-spot';
    tip=document.createElement('div');  tip.className='tour-tip';
    document.body.appendChild(ov); document.body.appendChild(spot);
    document.body.appendChild(tip);
    ov.addEventListener('click',end);
    tip.addEventListener('click',function(e){
      var a=e.target.getAttribute && e.target.getAttribute('data-t');
      if(a==='next') next(); else if(a==='back') back(); else if(a==='skip') end();
    });
    document.addEventListener('keydown',keys);
    window.addEventListener('resize',place);
    i=0; place();
    if(btn) btn.textContent='End tour';
  }

  if(btn) btn.addEventListener('click',function(){ live?end():start() });
  var seen; try{ seen=localStorage.getItem(key) }catch(e){ seen='1' }
  if(!seen) setTimeout(start,900);
}
"""

JS = """
(function(){
  var KEY='mc-progress-w'+WEEKNUM, TOTAL=TOTALDAYS;
  function read(){try{return JSON.parse(localStorage.getItem(KEY))||[]}catch(e){return[]}}
  function write(v){try{localStorage.setItem(KEY,JSON.stringify(v))}catch(e){}}

  // tabs
  var tabs=[].slice.call(document.querySelectorAll('.tab'));
  function switchTab(name){
    tabs.forEach(function(x){x.setAttribute('aria-selected',x.dataset.panel===name)});
    document.querySelectorAll('section.panel').forEach(function(p){
      p.classList.toggle('show',p.id===name)});
    history.replaceState(null,'','#'+name);
  }
  tabs.forEach(function(t){
    t.addEventListener('click',function(){switchTab(t.dataset.panel)})});
  var h=location.hash.slice(1);
  if(h && tabs.some(function(t){return t.dataset.panel===h})) switchTab(h);

  // day expand
  document.querySelectorAll('.dhead').forEach(function(hd){
    hd.addEventListener('click',function(e){
      if(e.target.closest('.chk')||e.target.closest('a'))return;
      var d=hd.parentElement;
      d.setAttribute('open-state', d.getAttribute('open-state')==='true'?'false':'true');
    });
  });

  var xa=document.getElementById('expandall');
  xa.addEventListener('click',function(){
    var days=[].slice.call(document.querySelectorAll('.day'));
    var open=days.every(function(d){return d.getAttribute('open-state')==='true'});
    days.forEach(function(d){d.setAttribute('open-state',open?'false':'true')});
    xa.textContent = open ? 'Expand all days' : 'Collapse all days';
  });

  // progress
  var done=read();
  function paint(){
    var n=done.length, pct=TOTAL?Math.round(n/TOTAL*100):0, C=2*Math.PI*26;
    var fg=document.querySelector('.ring .fg');
    fg.style.strokeDasharray=C; fg.style.strokeDashoffset=C*(1-pct/100);
    document.querySelector('.ring text').textContent=pct+'%';
    document.getElementById('ptxt').textContent=
      n===0?'Not started — '+TOTAL+' days ahead of you':
      n===TOTAL?'Week complete. Every day checked off.':
      n+' of '+TOTAL+' days complete';
    document.querySelectorAll('.day').forEach(function(d){
      var k=+d.dataset.day, on=done.indexOf(k)>-1;
      d.classList.toggle('done',on);
      d.querySelector('.chk input').checked=on;
    });
  }
  document.querySelectorAll('.chk input').forEach(function(cb){
    cb.addEventListener('change',function(){
      var k=+cb.closest('.day').dataset.day, i=done.indexOf(k);
      if(cb.checked&&i<0)done.push(k); else if(!cb.checked&&i>-1)done.splice(i,1);
      write(done); paint();
    });
  });
  document.getElementById('reset').addEventListener('click',function(){
    done=[]; write(done); paint();
  });
  paint();

  // link mode: github (renders markdown) vs local files
  var LK='mc-linkmode', mode=localStorage.getItem(LK)||'github';
  function applyLinks(){
    document.querySelectorAll('a[data-gh]').forEach(function(a){
      a.href = mode==='github' ? a.dataset.gh : a.dataset.local;
    });
    var b=document.getElementById('linkmode');
    b.textContent = mode==='github' ? 'Links: GitHub' : 'Links: local files';
    b.title = mode==='github'
      ? 'Day guides open on GitHub, which renders the markdown. Click to switch to local files.'
      : 'Day guides open as local files. Click to switch back to GitHub.';
  }
  document.getElementById('linkmode').addEventListener('click',function(){
    mode = mode==='github' ? 'local' : 'github';
    try{localStorage.setItem(LK,mode)}catch(e){}
    applyLinks();
  });
  applyLinks();

  function openFirstDay(){
    document.querySelectorAll('.day').forEach(function(d){
      d.setAttribute('open-state', d.dataset.day==='FIRSTDAY' ? 'true' : 'false');
    });
  }

  mcReveal();
  mcTour([
    {el:'.hero h1', pad:14,
     title:'Start with what the week is for',
     body:'Every week page opens with one sentence explaining why the week exists and which failure it prevents. Read that before anything else.'},
    {el:'.stats',
     title:'How big a commitment this is',
     body:'Lab days, hands-on hours, how many index entries sit behind those days, and how many ready-made lab files ship with the week.'},
    {el:'.prog',
     title:'Your progress follows you',
     body:'Tick days off as you finish them. The ring fills here and the course hub adds it to your overall total. It is stored in this browser only — nothing is uploaded.'},
    {el:'.tabs',
     title:'Four sections to move between',
     body:'These are the week\\'s sections: why it exists, the day-by-day index, the files you will edit, and what you can do afterwards. The tour opens each one in turn.'},
    {el:'#overview .payoff', tab:'overview',
     title:'Section 1 — what you walk away with',
     body:'The overview ends with the concrete payoff, so you can judge whether this week is the one you need right now.'},
    {el:'.day[data-day="FIRSTDAY"]', tab:'days', pre:openFirstDay,
     title:'Section 2 — the day-by-day index',
     body:'Each day is a card. Click anywhere on it to expand, or use "Expand all days" to scan the whole week at once.'},
    {el:'.day[data-day="FIRSTDAY"] .dindex', tab:'days', pre:openFirstDay,
     title:'Every day opens to its full contents',
     body:'The concepts taught, the numbered lab steps, what breaks at enterprise scale, and the checklist you must satisfy — pulled straight from the day guide.'},
    {el:'.day[data-day="FIRSTDAY"] .drefs', tab:'days', pre:openFirstDay,
     title:'Every day cites its sources',
     body:'Badges tell you what a link is before you click: a lab file you will edit, official docs, an upstream Anthropic repo, or another day in the course.'},
    {el:'#assets .grid', tab:'assets',
     title:'Section 3 — the files you will edit',
     body:'Each week ships working lab assets. Nothing here needs a cloud account to run; it all works against a local checkout.'},
    {el:'#outcomes .olist', tab:'outcomes',
     title:'Section 4 — how you will be assessed',
     body:'Outcomes are written as capabilities rather than topics, because that is how the assessment rubric scores them.'},
    {el:'#linkmode', pad:8,
     title:'Working offline?',
     body:'Links open on GitHub by default, which renders the markdown properly. Flip this to point every link at your local files instead.'},
    {el:'.fnav',
     title:'Then move to the next week',
     body:'Weeks build on each other in order. When the ring is full, this is your way forward. Press Escape any time to close this tour, or reopen it from the top of the page.'}
  ], 'mc-tour-week', switchTab, document.getElementById('tour'));
})();
"""

HUB_JS = """
(function(){
  var total=0, done=0;
  document.querySelectorAll('.wcard').forEach(function(c){
    var n=+c.dataset.num, d=+c.dataset.days, got=0;
    try{got=(JSON.parse(localStorage.getItem('mc-progress-w'+n))||[]).length}catch(e){}
    total+=d; done+=got;
    var pct=d?Math.round(got/d*100):0;
    c.querySelector('.wbar i').style.width=pct+'%';
    c.querySelector('.wbar span').textContent = got===0 ? 'Not started' : got+'/'+d+' days';
    if(got===d&&d) c.classList.add('complete');
  });
  var pct=total?Math.round(done/total*100):0;
  document.getElementById('obar').style.width=pct+'%';
  document.getElementById('otxt').textContent =
    done===0 ? 'Nothing checked off yet — start with Week 1'
             : done+' of '+total+' days complete ('+pct+'%)';
  var LK='mc-linkmode', mode=localStorage.getItem(LK)||'github';
  function apply(){
    document.querySelectorAll('a[data-gh]').forEach(function(a){
      a.href = mode==='github' ? a.dataset.gh : a.dataset.local;});
    document.getElementById('linkmode').textContent =
      mode==='github' ? 'Links: GitHub' : 'Links: local files';
  }
  document.getElementById('linkmode').addEventListener('click',function(){
    mode = mode==='github'?'local':'github';
    try{localStorage.setItem(LK,mode)}catch(e){}
    apply();
  });
  apply();

  mcReveal();
  mcTour([
    {el:'.hero h1', pad:14,
     title:'This is the course map',
     body:'Thirty-five lab days across seven weeks, all built against one company: Northwind Commerce. You are building a single system, one day at a time.'},
    {el:'.stats',
     title:'What you are signing up for',
     body:'Roughly ninety hours of hands-on work, ending in a capstone graded out of a hundred points you do not award yourself.'},
    {el:'.prog',
     title:'One progress bar for everything',
     body:'This fills as you tick days off inside each week. It is stored in this browser, so it follows you between week pages but is not shared anywhere.'},
    {el:'.wgrid',
     title:'Six weeks, each its own page',
     body:'Every card opens an interactive week page with a day-by-day index. Weeks build on each other, so work through them in order.'},
    {el:'.wcard[data-num="1"]',
     title:'Start here',
     body:'Week 1 builds the control plane — routing, permissions and telemetry — because the later weeks assume it exists.'},
    {el:'#linkmode', pad:8,
     title:'GitHub or local files',
     body:'Links open on GitHub by default so markdown renders properly. Flip this if you are working from a local checkout without a connection.'},
    {el:'main .grid',
     title:'Read these three first',
     body:'Ten minutes each. The scenario document in particular is what the capstone board holds you to. Press Escape to close this tour at any time.'}
  ], 'mc-tour-hub', null, document.getElementById('tour'));
})();
"""


MD_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
STEP_PREFIX = re.compile(r"^Step\s+\d+\s*[—–-]\s*")


def md_inline(s: str) -> str:
    """Render the small subset of inline markdown that appears in headings."""
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = MD_LINK.sub(r"\1", s)
    return s


def parse_day(path: Path) -> dict:
    """Pull the learning index out of a day guide.

    Every day follows the same five beats, so the H3s under each beat are the
    day's real table of contents. Reading them here keeps the landing pages
    honest: if a day guide gains a section, the page gains it on next build.
    """
    out = {"concepts": [], "steps": [], "hardening": [], "done": [],
           "questions": 0, "refs": [], "lab_minutes": 90}
    beat = None
    sub = None
    fence = False

    def add_ref(label: str, url: str, kind: str | None = None) -> None:
        """Record a reference, resolving repo-relative links so they can be
        rendered as either a GitHub link or a local file link."""
        if url.startswith("http"):
            out["refs"].append({"label": md_inline(label), "kind": kind or ref_kind(url),
                                "href": url, "rel": None, "raw": url})
            return
        if url.startswith("#"):
            return
        target = (path.parent / url.split("#")[0]).resolve()
        try:
            rel = target.relative_to(MASTERCLASS)
        except ValueError:
            return
        out["refs"].append({"label": md_inline(label),
                            "kind": kind or ("Asset" if "lab-assets" in url else "Course"),
                            "href": None, "rel": str(rel) + ("/" if url.endswith("/") else ""),
                            "raw": url})

    for line in path.read_text().splitlines():
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            fence = not fence
            continue
        if fence:
            continue

        if stripped.startswith("## "):
            head = stripped[3:].strip()
            sub = None
            beat = ("why" if "①" in head else
                    "concept" if "②" in head else
                    "lab" if "③" in head else
                    "harden" if "④" in head else
                    "artifact" if "⑤" in head else
                    "deeper" if "Going deeper" in head else None)
            if beat == "lab":
                m = re.search(r"(\d+)\s*min", head)
                if m:
                    out["lab_minutes"] = int(m.group(1))
            continue

        if stripped.startswith("### "):
            sub = stripped[4:].strip()
            if beat == "concept":
                out["concepts"].append(md_inline(sub))
            elif beat == "lab":
                out["steps"].append(md_inline(STEP_PREFIX.sub("", sub)))
            elif beat == "harden":
                out["hardening"].append(md_inline(sub))
            continue

        # Checklist and checkpoint questions live under ⑤.
        if beat == "artifact" and sub:
            if sub.startswith("Done when") and re.match(r"^- \[[ x]\]", stripped):
                out["done"].append(md_inline(re.sub(r"^- \[[ x]\]\s*", "", stripped)))
            elif sub.startswith("Checkpoint question") and re.match(r"^\d+\.", stripped):
                out["questions"] += 1

        if beat == "deeper" and stripped.startswith("-"):
            for label, url in MD_LINK.findall(stripped):
                add_ref(label, url)

        # Day guides point at the week's lab assets; surface those too.
        for label, url in MD_LINK.findall(line):
            if "lab-assets/" in url and not url.startswith("http"):
                add_ref(label, url, "Asset")

    # Assets first, then source material; de-duplicated, order preserved.
    seen, uniq = set(), []
    for r in sorted(out["refs"], key=lambda r: r["kind"] != "Asset"):
        key = r["rel"] or r["href"]
        if key not in seen:
            seen.add(key)
            uniq.append(r)
    out["refs"] = uniq
    return out


DOC_HOSTS = ("claude.com", "anthropic.com", "agentskills.io", "modelcontextprotocol.io")


def ref_kind(url: str) -> str:
    if "github.com" in url:
        return "GitHub"
    if "glean.com" in url:
        return "Glean"
    if any(h in url for h in DOC_HOSTS):
        return "Docs"
    return "Link"


def gh_url(repo: dict, *parts: str) -> str:
    path = "/".join(p.strip("/") for p in parts if p)
    return (f"https://github.com/{repo['owner']}/{repo['name']}/blob/"
            f"{repo['branch']}/{path}")


def build_week(w: dict, repo: dict, prev: dict | None, nxt: dict | None,
               total_weeks: int = 0) -> str:
    root, slug = repo["root"], w["slug"]
    days = w["days"]
    n_assets = len(w.get("assets", []))
    extras = w.get("extras", [])

    parsed = {d["n"]: parse_day(MASTERCLASS / slug / d["file"]) for d in days}

    def ref_link(r: dict) -> str:
        badge = f'<span class="rk">{r["kind"]}</span>{r["label"]}'
        if r["href"]:
            return (f'<a class="ref" href="{r["href"]}" target="_blank" '
                    f'rel="noopener">{badge}</a>')
        kind = "tree" if r["rel"].endswith("/") else "blob"
        gh = (f"https://github.com/{repo['owner']}/{repo['name']}/{kind}/"
              f"{repo['branch']}/{root}/{r['rel'].rstrip('/')}"
              f"{'/' if r['rel'].endswith('/') else ''}")
        return (f'<a class="ref" data-gh="{gh}" data-local="{r["raw"]}" '
                f'href="{gh}">{badge}</a>')

    def block(mark: str, label: str, items: list[str], tag: str,
              aside: str = "", cls: str = "") -> str:
        if not items:
            return ""
        lis = "".join(f"<li>{i}</li>" for i in items)
        return (f'<div class="idx"><h4><i>{mark}</i> {label}'
                f'{f"<em>{aside}</em>" if aside else ""}</h4>'
                f'<{tag}{f" class={cls}" if cls else ""}>{lis}</{tag}></div>')

    n_index = sum(len(p["concepts"]) + len(p["steps"]) + len(p["hardening"])
                  for p in parsed.values())
    n_refs = sum(len(p["refs"]) for p in parsed.values())

    def day_card(d: dict) -> str:
        p = parsed[d["n"]]
        day_gh = gh_url(repo, root, slug, d["file"])

        refs = "".join(ref_link(r) for r in p["refs"])
        refs_html = (f'<div class="drefs"><h4>References &amp; source material</h4>'
                     f'<div class="reflist">{refs}</div></div>') if refs else ""

        qn = (f'<span class="qn">{p["questions"]} checkpoint questions</span>'
              if p["questions"] else "")

        return f"""
        <article class="day reveal" data-day="{d['n']}" open-state="false">
          <div class="dhead">
            <div class="dnum">{d['n']}</div>
            <div class="dmeta"><b>{d['title']}</b><span>{d['q']}</span></div>
            <label class="chk" title="Mark day {d['n']} complete">
              <input type="checkbox"><span>done</span></label>
            <div class="chev">▶</div>
          </div>
          <div class="dbody">
            <div class="dsum">
              <div class="kv"><b>You ask</b><div>{d['q']}</div></div>
              <div class="kv"><b>You ship</b><div><code>{d['artifact']}</code></div></div>
            </div>
            <div class="dindex">
              {block('②', 'Concept brief', p['concepts'], 'ol')}
              {block('③', 'Guided lab', p['steps'], 'ol', f"{p['lab_minutes']} min")}
              {block('④', 'Hardening', p['hardening'], 'ul')}
              {block('⑤', 'Done when', p['done'], 'ul', cls='dw')}
            </div>
            {refs_html}
            <div class="dact">
              <a class="lnk" data-gh="{day_gh}" data-local="./{d['file']}" href="{day_gh}">
                 Read the full Day {d['n']} guide →</a>
              {qn}
            </div>
          </div>
        </article>"""

    extras_html = ""
    if extras:
        items = "".join(
            f"""<a class="card reveal" style="display:block" data-gh="{gh_url(repo, root, slug, e['file'])}"
                   data-local="./{e['file']}" href="{gh_url(repo, root, slug, e['file'])}">
                 <b>{e['label']}</b><span>{e.get('desc','')}</span></a>""" for e in extras)
        extras_html = f"""
        <h2 style="margin-top:30px">Also in this week</h2>
        <p class="sub">Beyond the five day guides.</p>
        <div class="grid">{items}</div>"""

    opt = '<span class="pill">Optional project</span>' if w.get("optional") else ""
    prev_a = (f"""<a href="../{prev['slug']}/index.html">
                   <span>← Previous</span>Week {prev['num']} · {prev['title']}</a>"""
              if prev else
              f"""<a href="{gh_url(repo, root, 'SCENARIO.md')}">
                   <span>← Before you start</span>The Northwind scenario</a>""")
    next_a = (f"""<a style="text-align:right" href="../{nxt['slug']}/index.html">
                   <span>Next →</span>Week {nxt['num']} · {nxt['title']}</a>"""
              if nxt else
              f"""<a style="text-align:right" href="{gh_url(repo, root, 'ASSESSMENT.md')}">
                   <span>Next →</span>Assessment &amp; certification</a>""")

    css = CSS.replace("ACCENT2", w["accent2"]).replace("ACCENT", w["accent"])
    js = (JS.replace("WEEKNUM", str(w["num"]))
            .replace("TOTALDAYS", str(len(days)))
            .replace("FIRSTDAY", str(days[0]["n"])))

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Week {w['num']} · {w['title']} — Claude Master Class</title>
<meta name="description" content="{w['theme']}">
<script>document.documentElement.className="js"</script>
<meta property="og:title" content="Week {w['num']} — {w['title']}">
<meta property="og:description" content="{w['theme']}">
<style>{css}</style>
</head>
<body>

<header class="hero">
  <div class="wrap">
    <nav class="crumb">
      <a href="../index.html">Master Class</a> <span>/</span>
      <span>Week {w['num']}</span>
      <span style="flex:1"></span>
      <button class="btn go" id="tour" type="button">Guided tour</button>
      <button class="btn" id="linkmode" type="button">Links: GitHub</button>
    </nav>
    <div class="badges">
      <span class="pill on">Week {w['num']}</span>
      <span class="pill">{w['difficulty']}</span>
      <span class="pill">Days {days[0]['n']}–{days[-1]['n']}</span>
      {opt}
    </div>
    <h1>{w['title']}</h1>
    <p class="theme">{w['theme']}</p>

    <div class="stats">
      <div class="stat reveal"><b>{len(days)}</b><span>Lab days</span></div>
      <div class="stat reveal"><b>~{len(days)*3}h</b><span>Hands on</span></div>
      <div class="stat reveal"><b>{n_index}</b><span>Index entries</span></div>
      <div class="stat reveal"><b>{n_assets}</b><span>Lab assets</span></div>
    </div>

    <div class="prog">
      <svg class="ring" viewBox="0 0 60 60">
        <circle class="bgc" cx="30" cy="30" r="26"></circle>
        <circle class="fg" cx="30" cy="30" r="26" transform="rotate(-90 30 30)"></circle>
        <text x="30" y="35">0%</text>
      </svg>
      <div class="t"><b>Your progress</b><span id="ptxt">Not started</span></div>
      <button class="btn" id="reset" type="button">Reset</button>
    </div>
  </div>
</header>

<nav class="tabs"><div class="wrap">
  <button class="tab" data-panel="overview" aria-selected="true">Overview</button>
  <button class="tab" data-panel="days" aria-selected="false">The {len(days)} days</button>
  <button class="tab" data-panel="assets" aria-selected="false">Lab assets</button>
  <button class="tab" data-panel="outcomes" aria-selected="false">What you can do after</button>
</div></nav>

<main class="wrap">

  <section class="panel show" id="overview">
    <h2>Why this week exists</h2>
    <p class="sub">The failure mode it prevents, and why it is sequenced here.</p>
    <div class="why reveal">{''.join(f'<p>{p}</p>' for p in w['why'])}</div>
    <div class="payoff reveal"><b>What you walk away with</b><p>{w['payoff']}</p></div>

    <h2>The rhythm</h2>
    <p class="sub">Every day follows the same five beats, so you spend attention on the material rather than on navigating it.</p>
    <div class="grid">
      <div class="card reveal"><b>① Why it matters</b><span>~10 min — the failure mode this day prevents</span></div>
      <div class="card reveal"><b>② Concept brief</b><span>~30 min — the mental model, with real repo references</span></div>
      <div class="card reveal"><b>③ Guided lab</b><span>~90 min — hands on keyboard against the Northwind stack</span></div>
      <div class="card reveal"><b>④ Enterprise hardening</b><span>~45 min — what breaks at 500 engineers</span></div>
      <div class="card reveal"><b>⑤ Artifact &amp; checkpoint</b><span>~15 min — a file you commit, and a "done when"</span></div>
    </div>
    {extras_html}
    <div class="note"><b>One scenario, thirty days.</b> Every lab in the program runs against
      Northwind Commerce — the same five services, the same incident history, the same
      constraints. You are building one system, one day at a time, not twenty unrelated toys.</div>
  </section>

  <section class="panel" id="days">
    <h2>Days {days[0]['n']}–{days[-1]['n']}</h2>
    <p class="sub">Click a day to open its full index — every concept, lab step, hardening
      topic and checkpoint, read straight out of the guide, with {n_refs} source links.
      Tick days off as you go; progress is saved in this browser.</p>
    <div class="dact" style="margin:0 0 16px">
      <button class="btn" id="expandall" type="button">Expand all days</button>
    </div>
    <div class="days">{''.join(day_card(d) for d in days)}</div>
  </section>

  <section class="panel" id="assets">
    <h2>Lab assets</h2>
    <p class="sub">Copy-pasteable files that ship with the week. Everything runs locally.</p>
    <div class="grid">
      {''.join(f'<div class="card reveal"><b>{a["name"]}</b><span>{a["desc"]}</span></div>' for a in w.get("assets", []))}
    </div>
    <div class="note">Browse the full folder on
      <a href="{gh_url(repo, root, slug, 'lab-assets')}">GitHub</a>,
      or open <code>{slug}/lab-assets/</code> in your checkout.</div>
  </section>

  <section class="panel" id="outcomes">
    <h2>What you can do after this week</h2>
    <p class="sub">Stated as capabilities, because that is how the assessment is written.</p>
    <ul class="olist">{''.join(f'<li class="reveal">{o}</li>' for o in w["outcomes"])}</ul>
    <div class="note">Full rubrics live in
      <a href="{gh_url(repo, root, 'ASSESSMENT.md')}">ASSESSMENT.md</a> —
      three bands, from "a peer would merge this" down to "this is the sample with the names changed".</div>
  </section>

</main>

<footer><div class="wrap">
  <div class="fnav">{prev_a}{next_a}</div>
  <p class="credit">Claude Master Class for Enterprise AIOps · Week {w['num']} of {total_weeks} ·
    <a data-gh="{gh_url(repo, root, slug, 'README.md')}" data-local="./README.md"
       href="{gh_url(repo, root, slug, 'README.md')}">week README</a></p>
</div></footer>

<script>{ENGINE_JS}{js}</script>
</body>
</html>
"""


def build_hub(data: dict) -> str:
    repo, root = data["repo"], data["repo"]["root"]
    prog, weeks = data["program"], data["weeks"]
    n_weeks = len(weeks)
    n_days = sum(len(w["days"]) for w in weeks)
    n_weeks_word = {5: "five", 6: "six", 7: "seven", 8: "eight"}.get(n_weeks, str(n_weeks))

    def wcard(w):
        return f"""
      <a class="wcard reveal" data-num="{w['num']}" data-days="{len(w['days'])}"
         style="--a:{w['accent']};--a2:{w['accent2']}"
         href="./{w['slug']}/index.html">
        <div class="wtop">
          <span class="wnum">{w['num']}</span>
          <span class="wdays">Days {w['days'][0]['n']}–{w['days'][-1]['n']}
            {'· optional' if w.get('optional') else ''}</span>
        </div>
        <b>{w['title']}</b>
        <p>{w['theme']}</p>
        <div class="wbar"><i></i><span>Not started</span></div>
      </a>"""

    css = CSS.replace("ACCENT2", "#a29bfe").replace("ACCENT", "#6c5ce7")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{prog['title']}</title>
<meta name="description" content="{prog['subtitle']}">
<script>document.documentElement.className="js"</script>
<style>{css}
.wgrid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:14px}}
.wcard{{display:block;background:var(--panel);border:1px solid var(--line);
  border-radius:var(--radius);padding:19px 21px;color:var(--ink);text-decoration:none;
  border-top:3px solid var(--a);transition:transform .18s,border-color .18s}}
.wcard:hover{{transform:translateY(-3px);border-color:var(--a);text-decoration:none}}
.wcard.complete{{background:color-mix(in srgb,var(--a) 10%,var(--panel))}}
.wtop{{display:flex;align-items:center;gap:10px;margin-bottom:11px}}
.wnum{{width:31px;height:31px;border-radius:9px;display:grid;place-items:center;font-weight:800;
  font-size:14px;background:color-mix(in srgb,var(--a) 26%,transparent);
  border:1px solid color-mix(in srgb,var(--a) 48%,transparent)}}
.wdays{{font-size:11.5px;color:var(--mute);text-transform:uppercase;letter-spacing:.9px;font-weight:650}}
.wcard b{{display:block;font-size:17px;margin-bottom:7px;letter-spacing:-.015em}}
.wcard p{{margin:0 0 15px;font-size:14px;color:var(--mute);line-height:1.55}}
.wbar{{position:relative;height:5px;background:#ffffff14;border-radius:4px}}
.wbar i{{position:absolute;inset:0;width:0;background:var(--a);border-radius:4px;transition:width .5s}}
.wbar span{{position:absolute;top:10px;left:0;font-size:11.5px;color:var(--mute)}}
.obar{{height:8px;background:#ffffff14;border-radius:5px;overflow:hidden;margin:12px 0 7px}}
.obar i{{display:block;height:100%;width:0;background:linear-gradient(90deg,#6c5ce7,#00b894);transition:width .6s}}
</style>
</head>
<body>

<header class="hero">
  <div class="wrap">
    <nav class="crumb"><span>Claude Master Class</span><span style="flex:1"></span>
      <button class="btn go" id="tour" type="button">Guided tour</button>
      <button class="btn" id="linkmode" type="button">Links: GitHub</button></nav>
    <div class="badges">
      <span class="pill on">{n_weeks} weeks</span><span class="pill">{n_days} lab days</span>
      <span class="pill">1 capstone</span>
    </div>
    <h1>{prog['title']}</h1>
    <p class="theme">{prog['scenario']}</p>
    <div class="stats">
      <div class="stat reveal"><b>{n_days}</b><span>Lab days</span></div>
      <div class="stat reveal"><b>~{n_days * 3}h</b><span>Hands on</span></div>
      <div class="stat reveal"><b>{n_weeks}</b><span>Weeks</span></div>
      <div class="stat reveal"><b>100</b><span>Capstone points</span></div>
    </div>
    <div class="prog" style="display:block">
      <b style="font-size:15px">Your progress across the program</b>
      <div class="obar"><i id="obar"></i></div>
      <span id="otxt" style="font-size:13px;color:var(--mute)">Not started</span>
    </div>
  </div>
</header>

<main class="wrap" style="padding-top:34px">
  <h2>The {n_weeks_word} weeks</h2>
  <p class="sub">Each week has its own interactive page. Progress is remembered in this browser.</p>
  <div class="wgrid">{''.join(wcard(w) for w in weeks)}</div>

  <h2 style="margin-top:34px">Before you start</h2>
  <p class="sub">Three documents worth ten minutes each.</p>
  <div class="grid">
    <a class="card reveal" style="display:block" href="{gh_url(repo, root, 'SETUP.md')}">
      <b>SETUP.md</b><span>Week 0 preflight — accounts, CLI, the Northwind stack</span></a>
    <a class="card reveal" style="display:block" href="{gh_url(repo, root, 'SCENARIO.md')}">
      <b>SCENARIO.md</b><span>The company, the five services, the incidents, the constraints</span></a>
    <a class="card reveal" style="display:block" href="{gh_url(repo, root, 'ASSESSMENT.md')}">
      <b>ASSESSMENT.md</b><span>Rubrics, checkpoints and the capstone grading</span></a>
  </div>

  <div class="note" style="margin-top:28px"><b>Reading this on GitHub?</b>
    GitHub shows HTML as source rather than rendering it. Use the
    <a href="https://pxkundu.github.io/AIOps-Bootcamp/{root}/">GitHub Pages site</a>,
    or clone the repo and open any <code>index.html</code> in a browser.</div>
</main>

<footer><div class="wrap">
  <p class="credit">Built on Anthropic's official open-source repositories ·
    <a href="https://github.com/{repo['owner']}/{repo['name']}">source on GitHub</a></p>
</div></footer>

<script>{ENGINE_JS}{HUB_JS}</script>
</body>
</html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="verify link targets and day titles, write nothing")
    args = ap.parse_args()

    data = json.loads((SITE / "weeks.json").read_text())
    repo, weeks = data["repo"], data["weeks"]
    problems: list[str] = []

    # Every referenced file must exist, and day titles must match the week README.
    for w in weeks:
        wd = MASTERCLASS / w["slug"]
        if not wd.is_dir():
            problems.append(f"missing week folder {w['slug']}")
            continue
        readme = (wd / "README.md").read_text()
        for d in w["days"]:
            if not (wd / d["file"]).exists():
                problems.append(f"{w['slug']}: missing {d['file']}")
            elif f"]({d['file']})" not in readme:
                problems.append(f"{w['slug']}: README does not link {d['file']}")
        for e in w.get("extras", []):
            if not (wd / e["file"]).exists():
                problems.append(f"{w['slug']}: missing extra {e['file']}")

        # The index and its links are scraped from the guides, so a guide that
        # loses its structure, or gains a dead cross-reference, must fail loudly
        # rather than quietly emptying a card.
        for d in w["days"]:
            if not (wd / d["file"]).exists():
                continue
            p = parse_day(wd / d["file"])
            for beat in ("concepts", "steps", "done"):
                if not p[beat]:
                    problems.append(f"{w['slug']} day {d['n']}: no {beat} parsed")
            for r in p["refs"]:
                if r["rel"] and not (MASTERCLASS / r["rel"].rstrip("/")).exists():
                    problems.append(f"{w['slug']} day {d['n']}: dead ref {r['raw']}")

    if problems:
        print("Problems found:")
        for p in problems:
            print(f"  - {p}")
        if args.check:
            return 1
        print()

    if args.check:
        idx = [parse_day(MASTERCLASS / w["slug"] / d["file"])
               for w in weeks for d in w["days"]]
        print(f"OK — {len(idx)} days across {len(weeks)} weeks parsed; "
              f"{sum(len(p['concepts']) + len(p['steps']) + len(p['hardening']) for p in idx)} "
              f"index entries and {sum(len(p['refs']) for p in idx)} references all resolve.")
        return 0

    written = []
    for i, w in enumerate(weeks):
        out = MASTERCLASS / w["slug"] / "index.html"
        out.write_text(build_week(w, repo, weeks[i - 1] if i else None,
                                  weeks[i + 1] if i + 1 < len(weeks) else None,
                                  len(weeks)))
        written.append(out)

    hub = MASTERCLASS / "index.html"
    hub.write_text(build_hub(data))
    written.append(hub)

    # Repo-root entry point so the bare Pages URL lands somewhere useful.
    redirect = REPO_ROOT / "index.html"
    target = f"{repo['root']}/index.html"
    redirect.write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="0; url={target}">
<link rel="canonical" href="{target}">
<title>Claude Master Class for Enterprise AIOps</title>
<style>body{{background:#0b0d13;color:#e8ebf2;font-family:ui-sans-serif,-apple-system,"Segoe UI",Roboto,sans-serif;
display:grid;place-items:center;height:100vh;margin:0;text-align:center}}
a{{color:#a29bfe}}</style></head>
<body><div><p>Redirecting to the Master Class…</p>
<p><a href="{target}">Open it now →</a></p></div></body></html>
""")
    written.append(redirect)
    (REPO_ROOT / ".nojekyll").write_text("")

    for p in written:
        rel = p.relative_to(REPO_ROOT)
        print(f"  wrote {rel}  ({p.stat().st_size // 1024} KB)")
    print(f"\n{len(written)} pages written. Open one with:")
    print(f"  open {(MASTERCLASS / 'index.html').relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
