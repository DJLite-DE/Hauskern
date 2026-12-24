# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Die Hauskern-Autoren
"""Kerni – der Hausgeist als kleines Maskottchen (ab 8.24.0, lebendiger ab 8.25.0).

Ein Geist mit Hausdach als Hut und leuchtendem „Kern“ am Bauch. Seit 8.25.0 mit Schattierung, Glanzlichtern, Bodenschatten,
Tiefe (läuft nach vorn und hinten, dreht den Kopf, Augen folgen dem Finger) und kleinen Zufalls-Auftritten
(„Buh!“, Pirouette, Looping, Kuckuck, Niesen, Staubkorn jagen, Gähnen, Winken). Am Tablet (Wand-Display) wuselt er herum und
schläft im Ruhemodus, am Handy schaut er vom Rand herein, am PC meldet er sich in der Ecke.
Alles ist reines SVG/CSS/JavaScript – keine Bilder, kein Internet. Pro Gerät ein Schalter (Standard: AUS).

Dieses Modul liefert nur Text (CSS/JS/SVG), die Seiten setzen ihn ein: kerni.CSS, kerni.JS_COMMON.
Texte der Sprechblase: kerni.sprueche() im Browser, kerni.satz() am PC.
"""
import json
import random
import time

# Die Figur. Ausdruck wird über CSS-Klassen am #kerni geschaltet: happy, sleep, rain, oh, yawn, sneeze, wave, xmas.
SVG = r"""<svg class="k-svg" viewBox="0 0 120 150" width="100%" height="100%" aria-hidden="true">
<defs>
 <radialGradient id="kgb" cx=".34" cy=".28" r=".95"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#EEEBFF"/><stop offset="1" stop-color="#B7AEF2"/></radialGradient>
 <radialGradient id="kgs" cx=".3" cy=".25" r="1"><stop offset=".55" stop-color="#4b3fb0" stop-opacity="0"/><stop offset="1" stop-color="#4b3fb0" stop-opacity=".42"/></radialGradient>
 <linearGradient id="kgr" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F7A27B"/><stop offset="1" stop-color="#B8431B"/></linearGradient>
 <radialGradient id="kgc"><stop offset="0" stop-color="#FFFBE6"/><stop offset=".45" stop-color="#FFD27A"/><stop offset="1" stop-color="#F2A33A"/></radialGradient>
 <radialGradient id="kgg"><stop offset="0" stop-color="#FFD27A" stop-opacity=".8"/><stop offset="1" stop-color="#FFD27A" stop-opacity="0"/></radialGradient>
 <radialGradient id="kge" cx=".4" cy=".35"><stop offset="0" stop-color="#5a54c4"/><stop offset="1" stop-color="#1d1a4a"/></radialGradient>
 <linearGradient id="kgx" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ff5a5a"/><stop offset="1" stop-color="#b01f2a"/></linearGradient>
 <linearGradient id="kgu" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7db0ff"/><stop offset="1" stop-color="#2a5db8"/></linearGradient>
</defs>
<ellipse class="k-shsvg" cx="60" cy="143" rx="31" ry="5" fill="#000" opacity=".2"/>
<g class="k-body">
 <path d="M20 74C20 44 38 30 60 30s40 14 40 44v52q-10 10-20 0t-20 0t-20 0t-20 0Z" fill="url(#kgb)" stroke="#8F86E6" stroke-width="2.2" stroke-linejoin="round"/>
 <path d="M20 74C20 44 38 30 60 30s40 14 40 44v52q-10 10-20 0t-20 0t-20 0t-20 0Z" fill="url(#kgs)"/>
 <circle class="k-glow" cx="60" cy="108" r="25" fill="url(#kgg)"/>
 <ellipse cx="44" cy="45" rx="9" ry="4.5" transform="rotate(-32 44 45)" fill="#fff" opacity=".75"/><circle cx="31" cy="62" r="2.2" fill="#fff" opacity=".6"/>
 <g class="k-arm-l"><ellipse cx="21" cy="99" rx="6" ry="10" transform="rotate(16 21 99)" fill="url(#kgb)" stroke="#8F86E6" stroke-width="2"/></g>
 <g class="k-arm-r"><ellipse cx="99" cy="99" rx="6" ry="10" transform="rotate(-16 99 99)" fill="url(#kgb)" stroke="#8F86E6" stroke-width="2"/></g>
 <g class="k-roof"><ellipse cx="60" cy="40" rx="27" ry="3.4" fill="#4b3fb0" opacity=".2"/>
  <rect x="68" y="14" width="7" height="12" rx="1.5" fill="#A7401D"/><rect x="66.5" y="12.5" width="10" height="3.5" rx="1.5" fill="#7d2d12"/>
  <path d="M34 38L60 12l26 26Z" fill="url(#kgr)" stroke="#9A3A17" stroke-width="2.5" stroke-linejoin="round"/>
  <path d="M37 36L60 14.5V36Z" fill="#fff" opacity=".16"/></g>
 <g class="k-look"><g class="k-eyes-open"><ellipse cx="46" cy="70" rx="5.8" ry="7.8" fill="url(#kge)"/><ellipse cx="74" cy="70" rx="5.8" ry="7.8" fill="url(#kge)"/>
  <circle cx="47.8" cy="66.6" r="2.3" fill="#fff"/><circle cx="75.8" cy="66.6" r="2.3" fill="#fff"/><circle cx="44.6" cy="73.4" r="1.1" fill="#fff" opacity=".8"/><circle cx="72.6" cy="73.4" r="1.1" fill="#fff" opacity=".8"/></g></g>
 <g class="k-eyes-happy" fill="none" stroke="#26215C" stroke-width="3.2" stroke-linecap="round"><path d="M40 72q6-9 12 0M68 72q6-9 12 0"/></g>
 <g class="k-eyes-shut" fill="none" stroke="#26215C" stroke-width="3" stroke-linecap="round"><path d="M40 71q6 5 12 0M68 71q6 5 12 0"/></g>
 <ellipse cx="35" cy="84" rx="6.5" ry="4.2" fill="#F4A6C0" opacity=".8"/><ellipse cx="85" cy="84" rx="6.5" ry="4.2" fill="#F4A6C0" opacity=".8"/>
 <path class="k-mouth" d="M52 86q8 7 16 0" fill="none" stroke="#26215C" stroke-width="3" stroke-linecap="round"/>
 <path class="k-mouth-big" d="M50 84q10 14 20 0Z" fill="#7a2f4a" stroke="#26215C" stroke-width="2.5" stroke-linejoin="round"/>
 <circle class="k-core" cx="60" cy="108" r="9" fill="url(#kgc)" stroke="#E8902A" stroke-width="1"/><circle cx="57.4" cy="105.4" r="2.6" fill="#fff" opacity=".9"/>
 <g class="k-xmas"><path d="M32 41C36 19 52 5 70 6C79 7 83 15 77 19C86 26 89 33 89 41Z" fill="url(#kgx)" stroke="#8c1f1f" stroke-width="2.4" stroke-linejoin="round"/>
  <path d="M40 38C44 24 54 14 66 11" fill="none" stroke="#fff" stroke-width="2" opacity=".28" stroke-linecap="round"/>
  <rect x="28" y="35" width="64" height="11" rx="5.5" fill="#fff" stroke="#d6d2f2" stroke-width="1.6"/><circle cx="78" cy="19" r="6.2" fill="#fff" stroke="#d6d2f2" stroke-width="1.6"/></g>
</g>
<g class="k-umbrella"><path d="M14 44q46-48 92 0z" fill="url(#kgu)" stroke="#22519c" stroke-width="3" stroke-linejoin="round"/><path d="M60 44v28" stroke="#22519c" stroke-width="3" stroke-linecap="round"/><path d="M30 38q12-16 26-20" fill="none" stroke="#fff" stroke-width="2.4" opacity=".4" stroke-linecap="round"/></g>
<g class="k-zzz" fill="#7F77DD" font-family="sans-serif" font-weight="700"><text x="92" y="30" font-size="16">z</text><text x="102" y="16" font-size="12">z</text></g>
</svg>"""

CSS = r"""
#kerni{position:fixed;z-index:60;width:var(--kw,84px);height:calc(var(--kw,84px)*1.3);left:0;bottom:0;display:none;touch-action:manipulation;
 -webkit-tap-highlight-color:transparent;cursor:pointer;transform-origin:50% 100%;transition:transform 3.4s cubic-bezier(.45,.05,.4,1)}
#kerni.on{display:block}
#kerni .k-fx{position:absolute;left:0;top:0;width:100%;height:100%}
#kerni .k-in{width:100%;height:100%;animation:kbob 3.4s ease-in-out infinite;transform-origin:50% 100%;perspective:520px}
#kerni .k-flip{width:100%;height:100%;transition:transform .7s cubic-bezier(.3,.7,.3,1);transform-origin:50% 60%}
#kerni .k-sh{position:absolute;left:10%;right:10%;bottom:-3%;height:9%;border-radius:50%;pointer-events:none;
 background:radial-gradient(ellipse at center,rgba(0,0,0,.42),rgba(0,0,0,0) 70%);animation:ksh 3.4s ease-in-out infinite}
#kerni .k-shsvg{display:none}
#kerni.jump .k-in{animation:kjump .85s ease}
#kerni.jump .k-sh{animation:kshj .85s ease}
@keyframes kbob{0%,100%{transform:translateY(0) scale(1.02,.98)}50%{transform:translateY(-6%) scale(.985,1.015)}}
@keyframes ksh{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(.82);opacity:.7}}
@keyframes kjump{0%{transform:scale(1.1,.88)}12%{transform:scale(1.14,.84)}38%{transform:translateY(-42%) scale(.92,1.1) rotate(6deg)}70%{transform:translateY(0) scale(1.13,.87) rotate(-3deg)}85%{transform:scale(.97,1.04)}100%{transform:none}}
@keyframes kshj{0%{transform:scale(1.1)}38%{transform:scale(.5);opacity:.35}70%{transform:scale(1.15)}100%{transform:scale(1)}}
#kerni .k-eyes-happy,#kerni .k-eyes-shut,#kerni .k-mouth-big,#kerni .k-umbrella,#kerni .k-zzz,#kerni .k-xmas{display:none}
#kerni.happy .k-eyes-open,#kerni.sleep .k-eyes-open,#kerni.yawn .k-eyes-open,#kerni.sneeze .k-eyes-open{display:none}
#kerni.happy .k-eyes-happy{display:inline}
#kerni.sleep .k-eyes-shut,#kerni.yawn .k-eyes-shut,#kerni.sneeze .k-eyes-shut{display:inline}
#kerni.happy .k-mouth,#kerni.oh .k-mouth,#kerni.yawn .k-mouth,#kerni.sneeze .k-mouth{display:none}
#kerni.happy .k-mouth-big,#kerni.oh .k-mouth-big,#kerni.yawn .k-mouth-big,#kerni.sneeze .k-mouth-big{display:inline}
#kerni.sleep .k-zzz{display:inline;animation:kz 2.4s ease-in-out infinite}
#kerni.rain .k-umbrella{display:inline}
#kerni.xmas .k-xmas{display:inline}#kerni.xmas .k-roof{display:none}
#kerni .k-core{animation:kcore 2.6s ease-in-out infinite;transform-origin:60px 108px}
#kerni .k-glow{animation:kglow 2.6s ease-in-out infinite;transform-origin:60px 108px}
#kerni.sleep .k-core,#kerni.sleep .k-glow{animation-duration:5s}
#kerni .k-arm-r{transform-origin:97px 90px}#kerni .k-arm-l{transform-origin:23px 90px}
#kerni.wave .k-arm-r{animation:kwave .45s ease-in-out 5}
@keyframes kwave{0%,100%{transform:rotate(-125deg)}50%{transform:rotate(-95deg)}}
@keyframes kcore{50%{opacity:.6;transform:scale(1.18)}}
@keyframes kglow{50%{opacity:.5;transform:scale(1.25)}}
@keyframes kz{50%{transform:translate(3px,-5px);opacity:.5}}
#kerni.sleep .k-in{animation-duration:5.5s}
.k-mote{position:fixed;z-index:59;width:8px;height:8px;border-radius:50%;background:#cfd2da;box-shadow:0 0 6px 2px rgba(255,255,255,.45);left:0;top:0;pointer-events:none}
#kbub{position:fixed;z-index:61;max-width:min(300px,70vw);background:#fff;color:#26215C;border-radius:16px;padding:9px 13px;font-size:14px;
 line-height:1.35;box-shadow:0 6px 22px rgba(0,0,0,.28);display:none;pointer-events:none;font-family:-apple-system,"Segoe UI",Roboto,sans-serif}
#kbub::after{content:"";position:absolute;left:var(--ka,24px);bottom:-7px;width:14px;height:14px;background:#fff;transform:rotate(45deg);border-radius:3px}
#kbub.show{display:block;animation:kpop .25s ease}
@keyframes kpop{from{opacity:0;transform:scale(.85)}}
#kdeck{position:fixed;inset:0;z-index:58;background:#05060a;display:none;align-items:center;justify-content:center;flex-direction:column;color:#8b919c}
#kdeck.on{display:flex}
#kdeck .kc{font-size:clamp(60px,12vw,190px);font-weight:200;color:#c9ccd4;font-variant-numeric:tabular-nums;letter-spacing:-.02em}
#kdeck .kd{font-size:clamp(14px,2vw,30px);margin-top:1vh}
#kdeck .kt{font-size:clamp(12px,1.4vw,18px);margin-top:5vh;opacity:.55}
#kcfg{position:fixed;z-index:70;inset:0;background:rgba(0,0,0,.55);display:none;align-items:center;justify-content:center}
#kcfg.on{display:flex}
#kcfg .kp{background:#191b21;color:#f2f3f5;border-radius:20px;padding:22px 24px;width:min(420px,92vw);font-family:-apple-system,"Segoe UI",Roboto,sans-serif;max-height:92vh;overflow:auto}
#kcfg h3{font-size:19px;margin-bottom:12px}#kcfg label{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:12px 0;font-size:15px}
#kcfg select,#kcfg textarea{background:#22252d;color:#f2f3f5;border:1px solid #333845;border-radius:10px;padding:8px;font:inherit}
#kcfg textarea{width:100%;height:84px;margin-top:6px}#kcfg small{color:#8b919c;display:block;margin-top:4px}
#kcfg .kb{display:flex;gap:10px;justify-content:flex-end;margin-top:16px}#kcfg button{background:#4a8df8;color:#fff;border:0;border-radius:12px;padding:10px 18px;font:inherit;font-size:15px}
#kcfg button.g{background:#22252d}
"""

# Gemeinsame Logik (Tablet + Handy). Aufruf: Kerni.init({mode:"wall"|"phone", state:()=>S})
JS_COMMON = r"""
const Kerni=(()=>{
 const K={on:false,mode:"wall",st:()=>null,x:0,idleAt:0,sleeping:false,timers:[],busy:false,tok:0,anims:[],pokes:[],last:""};
 const LS=(k,d)=>{try{const v=localStorage.getItem("kerni_"+k);return v===null?d:JSON.parse(v)}catch(e){return d}};
 const SS=(k,v)=>{try{localStorage.setItem("kerni_"+k,JSON.stringify(v))}catch(e){}};
 K.cfg=()=>({on:LS("on",false),idle:LS("idle",mode0()),own:LS("own",""),freq:LS("freq",1)});
 function mode0(){return K.mode==="wall"?10:0}
 const $k=s=>document.querySelector(s);
 const rnd=(a,b)=>a+Math.random()*(b-a);
 const pick=a=>a[Math.floor(Math.random()*a.length)];
 const xmasTime=()=>{const d=new Date(),m=d.getMonth();return m===11||(m===0&&d.getDate()<=6)};
 let el,fx,flip,look,bub,deck,bt;
 function build(){
  if($k("#kerni"))return;
  el=document.createElement("div");el.id="kerni";
  el.innerHTML='<div class="k-sh"></div><div class="k-fx"><div class="k-in"><div class="k-flip">'+KERNI_SVG+'</div></div></div>';
  if(xmasTime())el.classList.add("xmas");
  fx=el.querySelector(".k-fx");flip=el.querySelector(".k-flip");look=el.querySelector(".k-look");
  bub=document.createElement("div");bub.id="kbub";
  deck=document.createElement("div");deck.id="kdeck";deck.innerHTML='<div class="kc" id="kclock">--:--</div><div class="kd" id="kdate"></div><div style="width:min(110px,22vw);height:calc(min(110px,22vw)*1.3);margin-top:4vh" id="kslot"></div><div class="kt">Antippen weckt Kerni</div>';
  document.body.append(deck,el,bub);
  el.addEventListener("click",e=>{e.stopPropagation();poke()});
  deck.addEventListener("click",e=>{e.stopPropagation();wake()});
 }
 function setMood(m){["happy","sleep","rain","oh","yawn","sneeze"].forEach(c=>el.classList.remove(c));if(m)for(const x of m.split(" "))el.classList.add(x)}
 function say(t,ms){if(!K.on||!t)return;bub.textContent=t;bub.classList.add("show");place();clearTimeout(bt);bt=setTimeout(()=>bub.classList.remove("show"),ms||6500)}
 function place(){const r=(fx||el).getBoundingClientRect();const w=bub.offsetWidth||200;let x=r.left+r.width/2-w/2;x=Math.max(8,Math.min(innerWidth-w-8,x));
  bub.style.left=x+"px";bub.style.top=Math.max(8,r.top-bub.offsetHeight-14)+"px";bub.style.setProperty("--ka",Math.max(14,Math.min(w-28,r.left+r.width/2-x-7))+"px")}
 function jump(){el.classList.remove("jump");void el.offsetWidth;el.classList.add("jump");setTimeout(()=>el.classList.remove("jump"),900)}
 function happy(ms){setMood("happy");jump();setTimeout(()=>{if(!K.sleeping&&!K.busy)setMood(rainNow()?"rain":"")},ms||2200)}
 function rainNow(){const S=K.st();const W=S&&S.weather;return !!(W&&W.rain&&!/trocken/i.test(W.rain)&&/(regen|schauer|nieselt|regnet)/i.test(W.rain))}
 function hello(){const h=new Date().getHours();return h<5?"Noch wach? 🌙":h<10?"Guten Morgen! ☀️":h<12?"Guten Vormittag!":h<14?"Mahlzeit! 🍽️":h<18?"Schönen Nachmittag! ☕":h<22?"Guten Abend! 🌆":"Gute Nacht bald 😴"}
 // Sätze nach Lage: wichtigste zuerst
 function sprueche(){
  const S=K.st()||{},out=[],W=S.weather;
  (S.printers||[]).forEach(p=>{if(p.state==="FINISH")out.push("Dein Druck „"+(p.name||"")+"“ ist fertig! 🎉")});
  const run=(S.printers||[]).find(p=>["RUNNING","PREPARE"].includes(p.state));if(run)out.push("Der Drucker schafft: "+(run.percent||0)+" % – "+(run.eta?"fertig "+run.eta+" ⏱️":"läuft 🖨️"));
  if(S.alltag&&S.alltag.muell&&S.alltag.muell.tage<=1)out.push((S.alltag.muell.tage===0?"Heute":"Morgen")+": "+(S.alltag.muell.was||"Müll")+" rausstellen 🗑️");
  if(rainNow())out.push("Gleich regnet’s – Schirm mit! ☂️");
  if(W&&W.current){const t=Math.round(W.current.temp);out.push(t<=0?t+" Grad – ganz schön frostig ❄️":t>=28?t+" Grad – trink genug! 💧":"Draußen sind es "+t+" Grad.")}
  const C=S.calls;if(C&&C.missed_today)out.push("Du hast "+C.missed_today+" verpassten Anruf 📞");
  if(S.net&&S.net.online===false)out.push("Hm, das Internet ist weg … 🌐");
  const B=S.battery;if(B&&B.low)out.push("Eine Batterie ist fast leer 🔋");
  const own=(K.cfg().own||"").split("\n").map(x=>x.trim()).filter(Boolean);
  const fun=["Ich pass auf, dass alles läuft 👀","Hier ist alles ruhig. Verdächtig ruhig … 😄","Ich bin der Kern vom Haus – im wahrsten Sinn! ✨","Kleiner Tipp: Trink mal ein Glas Wasser 💧","Ich hab dich lieb, Hauskern auch 💜","Hast du das Knarzen gehört? Ich war’s nicht 👻","Ich zähl grad die Kacheln … 🧮"];
  if(xmasTime())fun.push("Ho ho ho! Ich glaub, da liegt was unterm Baum 🎄","Plätzchen wären jetzt toll 🍪");
  const pool=out.slice(0,3).concat(own,own,fun);
  return {first:hello()+(out.length?" "+out[0]:""),more:pool.length?pool:fun};
 }
 function poke(){reset();if(K.sleeping){wake();return}
  const n=Date.now();K.pokes=K.pokes.filter(t=>n-t<4000);K.pokes.push(n);
  if(K.pokes.length>=3&&!K.busy){K.pokes=[];K.show();return}
  if(K.busy)return;happy();const s=sprueche();say(Math.random()<.5?s.first:pick(s.more),7000)}
 // ---------- Bewegung (nur Wand): wuselt am unteren Rand entlang, mal nach vorn (größer), mal nach hinten (kleiner) ----------
 function walk(){
  if(!K.on||K.mode!=="wall"||K.sleeping)return;
  if(K.busy){K.timers.push(setTimeout(walk,4000));return}
  const w=el.offsetWidth,max=Math.max(40,innerWidth-w*1.4-16);const nx=Math.round(rnd(16,max));
  const d=Math.random(),s=(0.78+0.5*d).toFixed(2),y=Math.round((1-d)*innerHeight*.09);
  const dir=nx<K.x?-1:1;
  flip.style.transform="rotateY("+(dir*28)+"deg) rotateZ("+(dir*3)+"deg)";
  K.x=nx;el.style.transform="translate3d("+nx+"px,"+(-y)+"px,0) scale("+s+")";
  if(bub.classList.contains("show"))setTimeout(place,3500);
  K.timers.push(setTimeout(()=>{if(!K.busy&&!K.sleeping)flip.style.transform="rotateY("+(dir*10)+"deg)"},3500));
  K.timers.push(setTimeout(()=>{if(!K.busy&&!K.sleeping)flip.style.transform="none"},6500));
  K.timers.push(setTimeout(walk,rnd(6500,13000)));
 }
 function mid(){if(K.mode==="wall"){const w=el.offsetWidth;K.x=Math.round(innerWidth/2-w/2);el.style.transform="translate3d("+K.x+"px,0,0) scale(1)"}}
 // ---------- Zufalls-Auftritte ----------
 function A(node,kf,o){if(!node||!node.animate)return null;try{const a=node.animate(kf,o);K.anims.push(a);return a}catch(e){return null}}
 function run(node,kf,o){const a=A(node,kf,Object.assign({fill:"forwards"},o));if(!a)return wait(o.duration||300);return new Promise(r=>{a.onfinish=r;a.oncancel=r})}
 function wait(ms){return new Promise(r=>setTimeout(r,ms))}
 function toCenter(){const r=fx.getBoundingClientRect();return {dx:innerWidth/2-(r.left+r.width/2),dy:innerHeight*.45-(r.top+r.height/2)}}
 function cleanup(){K.anims.forEach(a=>{try{a.cancel()}catch(e){}});K.anims=[];el.style.pointerEvents="";fx.style.transform="";
  document.querySelectorAll(".k-mote").forEach(m=>m.remove());el.classList.remove("wave");
  if(!K.sleeping){setMood(rainNow()?"rain":"")}}
 function cancelShow(){K.tok++;K.busy=false;if(el)cleanup()}
 const SHOWS={
  async buh(ok){const c=toCenter(),sc=K.mode==="wall"?2.6:2;
   await run(fx,[{transform:"none"},{transform:"translate("+c.dx+"px,"+c.dy+"px) scale("+sc+")"}],{duration:560,easing:"cubic-bezier(.2,.9,.3,1.15)"});if(!ok())return;
   setMood("oh");say("BUH! 👻",1500);await wait(1250);if(!ok())return;setMood("happy");
   await run(fx,[{transform:"translate("+c.dx+"px,"+c.dy+"px) scale("+sc+")"},{transform:"none"}],{duration:520,easing:"ease-in"});},
  async spin(ok){setMood("happy");say("Wheee! 🌀",2200);
   run(fx,[{transform:"none"},{transform:"translateY(-22%)",offset:.5},{transform:"none"}],{duration:1700,easing:"ease-in-out"});
   await run(flip,[{transform:"rotateY(0deg)"},{transform:"rotateY(720deg)"}],{duration:1700,easing:"ease-in-out"});},
  async loop(ok){const R=Math.min(innerHeight*.26,innerWidth*.2,170),kf=[],r0=fx.getBoundingClientRect(),sg=r0.left+r0.width/2<innerWidth/2?1:-1;
   for(let i=0;i<=10;i++){const a=i/10*Math.PI*2;kf.push({transform:"translate("+(sg*R*Math.sin(a)).toFixed(0)+"px,"+(R*(Math.cos(a)-1)).toFixed(0)+"px) rotate("+(i/10*360)+"deg)"})}
   setMood("happy");say("Looping! 🎢",1800);await run(fx,kf,{duration:1500,easing:"ease-in-out"});},
  async sneeze(ok){setMood("oh");say("Hm … hm …",1000);
   await run(fx,[{transform:"none"},{transform:"scale(.93,1.1) rotate(-9deg)"}],{duration:650,easing:"ease-out"});if(!ok())return;
   setMood("sneeze");say("Hatschi! 🤧",1800);
   const sh=document.getElementById("main")||document.getElementById("wrap");
   if(sh)A(sh,[{transform:"none"},{transform:"translateX(-6px)"},{transform:"translateX(6px)"},{transform:"translateX(-4px)"},{transform:"translateX(3px)"},{transform:"none"}],{duration:420});
   await run(fx,[{transform:"scale(.93,1.1) rotate(-9deg)"},{transform:"scale(1.2,.8) translateY(4%) rotate(5deg)"},{transform:"scale(.98,1.02)"},{transform:"none"}],{duration:700});if(!ok())return;
   setMood("");say("Entschuldigung 🙈",2200);await wait(900);},
  async peek(ok){const r=fx.getBoundingClientRect(),left=r.left+r.width/2<innerWidth/2,w=r.width;
   const out=left?-(r.left+w*.9):(innerWidth-r.left-w*.1),half=left?-(r.left+w*.45):(innerWidth-r.left-w*.55),rot=left?14:-14;
   await run(fx,[{transform:"none"},{transform:"translateX("+out+"px)"}],{duration:650,easing:"ease-in"});if(!ok())return;await wait(900);if(!ok())return;
   await run(fx,[{transform:"translateX("+out+"px)"},{transform:"translateX("+half+"px) rotate("+rot+"deg)"}],{duration:600,easing:"ease-out"});if(!ok())return;
   await wait(1000);if(!ok())return;setMood("happy");say("Kuckuck! 🙈",2000);
   await run(fx,[{transform:"translateX("+half+"px) rotate("+rot+"deg)"},{transform:"none"}],{duration:500,easing:"cubic-bezier(.2,.9,.3,1.3)"});jump();},
  async chase(ok){const r=fx.getBoundingClientRect(),cx=r.left+r.width/2,base=innerHeight-r.height*.75;
   const pts=[0,1,2,3].map(i=>({x:Math.max(30,Math.min(innerWidth-30,cx+(i%2?1:-1)*rnd(110,Math.min(320,innerWidth*.35)))),y:base-rnd(10,r.height*.9)}));
   const m=document.createElement("div");m.className="k-mote";document.body.append(m);
   const kfm=[{transform:"translate("+(cx+60)+"px,"+(base-30)+"px)"}].concat(pts.map(p=>({transform:"translate("+p.x+"px,"+p.y+"px)"})));
   const kfk=[{transform:"none"}].concat(pts.map(p=>({transform:"translateX("+(p.x-cx)+"px)"})));
   say("Ein Staubkorn! 🧹",1600);setMood("oh");
   A(m,kfm,{duration:2500,easing:"ease-in-out",fill:"forwards"});
   await run(fx,kfk,{duration:2500,delay:260,easing:"ease-in-out"});if(!ok())return;
   m.remove();setMood("happy");say("Hab ihn! ✨",2000);jump();await wait(1100);
   await run(fx,[{transform:"translateX("+(pts[3].x-cx)+"px)"},{transform:"none"}],{duration:1100,easing:"ease-in-out"});},
  async yawn(ok){setMood("yawn");say("Gääähn … 🥱",2200);
   await run(fx,[{transform:"none"},{transform:"scale(.94,1.12)"},{transform:"none"}],{duration:2000,easing:"ease-in-out"});if(!ok())return;
   setMood("sleep");await wait(2600);if(!ok())return;happy(1800);say("Huch! Kurz eingenickt 😅",2400);await wait(1200);},
  async wave(ok){el.classList.add("wave");say(xmasTime()&&Math.random()<.5?"Frohe Weihnachten! 🎄":pick(["Hallo! 👋","Huhu! 👋","Alles gut bei dir? 😊"]),2600);setMood("happy");
   await wait(2400);el.classList.remove("wave");}
 };
 const WEIGHTS=[["wave",3],["spin",2],["peek",2],["chase",2],["sneeze",2],["yawn",1],["loop",2],["buh",2]];
 K.show=async function(name){
  if(!K.on||K.sleeping||K.busy||!el)return;
  if(!name){const pool=[];WEIGHTS.forEach(w=>{if(w[0]!==K.last)for(let i=0;i<w[1];i++)pool.push(w[0])});name=pick(pool)}
  if(!SHOWS[name])return;K.last=name;K.busy=true;const tok=++K.tok;const ok=()=>tok===K.tok&&K.on&&!K.sleeping;
  el.style.pointerEvents="none";bub.classList.remove("show");
  try{await SHOWS[name](ok)}catch(e){}
  if(tok===K.tok){bub.classList.remove("show");cleanup();K.busy=false}
 };
 const RANGE={1:[300,600],2:[120,240],3:[60,120]};
 function schedule(first){clearTimeout(K.showT);const f=K.cfg().freq;if(!K.on||!f||!RANGE[f])return;const r=RANGE[f];
  K.showT=setTimeout(tryShow,(first?rnd(40,90):rnd(r[0],r[1]))*1000)}
 function tryShow(){if(!K.on)return;
  if(K.sleeping||document.hidden||K.busy||bub.classList.contains("show")||$k("#kcfg")){K.showT=setTimeout(tryShow,15000);return}
  K.show().then(()=>schedule())}
 // Augen folgen dem Finger / der Maus, Blinzeln
 let lookRaf=0,lookT=0;
 function lookAt(x,y){if(!K.on||K.sleeping||K.busy||lookRaf)return;lookRaf=requestAnimationFrame(()=>{lookRaf=0;
  const r=el.getBoundingClientRect(),dx=x-(r.left+r.width/2),dy=y-(r.top+r.height*.4),d=Math.hypot(dx,dy)||1,m=Math.min(1,d/280)*3.4;
  look.setAttribute("transform","translate("+(dx/d*m).toFixed(1)+" "+(dy/d*m*.8).toFixed(1)+")");clearTimeout(lookT);lookT=setTimeout(()=>look.setAttribute("transform","translate(0 0)"),7000)})}
 function blink(){if(K.on&&!K.sleeping&&!K.busy){const e=el.querySelector(".k-eyes-open");if(e){e.style.transformOrigin="60px 70px";A(e,[{transform:"scaleY(1)"},{transform:"scaleY(.08)"},{transform:"scaleY(1)"}],{duration:170})}}setTimeout(blink,rnd(2600,6200))}
 // ---------- Ruhemodus (Wand) ----------
 function reset(){K.idleAt=Date.now()}
 function checkIdle(){
  const c=K.cfg();if(!K.on||K.mode!=="wall"||!c.idle||K.sleeping)return;
  if(Date.now()-K.idleAt>c.idle*60000)sleep();
 }
 function sleep(){
  cancelShow();K.sleeping=true;K.timers.forEach(clearTimeout);K.timers=[];clearTimeout(K.showT);bub.classList.remove("show");
  flip.style.transform="none";
  deck.classList.add("on");$k("#kslot").appendChild(el);el.style.cssText="position:static;width:100%;height:100%;transform:none;display:block";el.classList.add("on");setMood("sleep");tickDeck();
 }
 function wake(){
  if(!K.sleeping)return;K.sleeping=false;deck.classList.remove("on");document.body.append(el);el.style.cssText="";el.classList.add("on");
  mid();reset();setMood("");happy(2600);setTimeout(()=>{const s=sprueche();say(s.first,8000)},500);
  K.timers.push(setTimeout(walk,9000));schedule(true);
 }
 function tickDeck(){if(!K.sleeping)return;const d=new Date();$k("#kclock").textContent=d.toLocaleTimeString("de-DE",{hour:"2-digit",minute:"2-digit"});
  $k("#kdate").textContent=d.toLocaleDateString("de-DE",{weekday:"long",day:"numeric",month:"long"});setTimeout(tickDeck,10000)}
 // Phone: schaut unten rechts herein
 function peek(){
  if(!K.on||K.mode!=="phone")return;
  el.style.setProperty("--kw","64px");el.style.left="auto";el.style.right="8px";el.style.bottom=(document.getElementById("bn")?64:6)+"px";
  setMood(rainNow()?"rain":"");
 }
 K.init=(o)=>{K.mode=o.mode;K.st=o.state||(()=>null);build();K.apply()};
 K.apply=()=>{
  const c=K.cfg();K.on=!!c.on;if(!el)return;
  if(!K.on){cancelShow();el.classList.remove("on");bub.classList.remove("show");deck.classList.remove("on");K.timers.forEach(clearTimeout);K.timers=[];clearTimeout(K.showT);K.sleeping=false;return}
  el.classList.add("on");reset();
  if(K.mode==="wall"){el.style.left="0";el.style.bottom="calc(env(safe-area-inset-bottom) + 1vh)";el.style.setProperty("--kw","clamp(70px,9vw,130px)");mid();K.timers.push(setTimeout(walk,4000));setInterval(checkIdle,15000)}
  else{peek()}
  ["pointermove","touchstart"].forEach(n=>document.addEventListener(n,ev=>{const p=ev.touches&&ev.touches[0]?ev.touches[0]:ev;lookAt(p.clientX,p.clientY)},{passive:true}));
  setTimeout(blink,2500);schedule(true);
  setTimeout(()=>say(sprueche().first,5500),1200);
 };
 K.activity=reset;K.tick=()=>{if(K.on&&!K.sleeping){if(!K.busy)setMood(rainNow()?"rain":"");const S=K.st();
   const fin=S&&(S.printers||[]).find(p=>p.state==="FINISH");if(fin&&K._fin!==fin.name){K._fin=fin.name;if(K.busy)cancelShow();happy(3500);say("Dein Druck ist fertig! 🎉 "+(fin.name||""),9000)}else if(!fin)K._fin=null}};
 K.settings=()=>{
  const c=K.cfg();let d=$k("#kcfg");if(d)d.remove();d=document.createElement("div");d.id="kcfg";d.className="on";
  d.innerHTML='<div class="kp"><h3>👻 Kerni</h3><label>Kerni anzeigen<input type="checkbox" id="kc_on" '+(c.on?"checked":"")+' style="width:22px;height:22px"></label>'+
   '<label>Rumspinnen zwischendurch<select id="kc_freq">'+[[0,"nie"],[1,"selten (alle 5–10 Min.)"],[2,"normal (alle 2–4 Min.)"],[3,"oft (jede Minute)"]].map(a=>'<option value="'+a[0]+'" '+(c.freq==a[0]?"selected":"")+'>'+a[1]+'</option>').join("")+'</select></label><small>Kerni zeigt dann mal was: „Buh!“, Pirouette, Looping, Kuckuck, Niesen, Staubkorn jagen, Gähnen, Winken.</small>'+
   (K.mode==="wall"?'<label>Ruhemodus nach<select id="kc_idle">'+[[0,"nie"],[3,"3 Min."],[5,"5 Min."],[10,"10 Min."],[20,"20 Min."],[30,"30 Min."]].map(a=>'<option value="'+a[0]+'" '+(c.idle==a[0]?"selected":"")+'>'+a[1]+'</option>').join("")+'</select></label><small>Dann wird der Bildschirm dunkel (Uhr, Kerni schläft). Das Tablet muss am Strom bleiben und darf den Bildschirm nicht selbst ausschalten.</small>':"")+
   '<label style="display:block">Eigene Sprüche<textarea id="kc_own" placeholder="Einer pro Zeile …">'+(c.own||"").replace(/&/g,"&amp;").replace(/</g,"&lt;")+'</textarea></label><small>Gelten nur auf diesem Gerät.</small>'+
   '<div class="kb"><button class="g" id="kc_show">Zeig was!</button><button class="g" id="kc_x">Abbrechen</button><button id="kc_ok">Speichern</button></div><small id="kc_hint"></small></div>';
  document.body.append(d);d.addEventListener("click",e=>{if(e.target===d)d.remove()});
  $k("#kc_x").onclick=()=>d.remove();
  $k("#kc_show").onclick=()=>{if(!K.on){$k("#kc_hint").textContent="Erst einschalten und speichern, dann zeigt Kerni was.";return}d.remove();setTimeout(()=>K.show(),400)};
  $k("#kc_ok").onclick=()=>{SS("on",$k("#kc_on").checked);SS("freq",+$k("#kc_freq").value);if($k("#kc_idle"))SS("idle",+$k("#kc_idle").value);SS("own",$k("#kc_own").value);d.remove();location.reload()};
 };
 return K})();
"""

JS_SVG = "const KERNI_SVG=" + json.dumps(SVG) + ";\n"

# ---------------------------------------------------------------- PC (Tk) -------------------------------------------
PC_MOODS = ("ruhig", "freut", "schlaf", "regen", "oh", "winkt", "gaehn")


def satz(kind, title="", text="", now=None):
    """Was Kerni am PC zu einer Meldung sagt (kurz, freundlich). kind = Meldungsart aus NOTIFY_KINDS."""
    now = now or time.localtime()
    t = (title or "").strip()
    if kind == "printer":
        return random.choice(["Dein Druck ist fertig! 🎉", "Fertig gedruckt! 🖨️"]) if "fertig" in (t + text).lower() else t[:80]
    if kind == "muell":
        return t or "Müll rausstellen! 🗑️"
    if kind in ("briefing", "hausgeist"):
        return t[:80] or "Neues vom Haus 👻"
    if kind == "internet":
        return "Hm, das Internet zickt … 🌐"
    if kind == "wxalert":
        return "Wetterwarnung! ⛈️"
    return t[:80]


def gruss(now=None):
    h = (now or time.localtime()).tm_hour
    return ("Noch wach? 🌙" if h < 5 else "Guten Morgen! ☀️" if h < 10 else "Hallo! 👋" if h < 18 else "Guten Abend! 🌆")


def weihnachtszeit(now=None):
    n = now or time.localtime()
    return n.tm_mon == 12 or (n.tm_mon == 1 and n.tm_mday <= 6)


ZUFALL = [("winkt", "Hallo! 👋"), ("winkt", "Huhu! Alles gut bei dir? 😊"), ("oh", "BUH! 👻 … Hab dich erschreckt, oder? 😄"),
          ("freut", "Ich zähl grad die Kacheln … 🧮"), ("gaehn", "Gääähn … 🥱 Zeit für einen Kaffee?"),
          ("freut", "Kleiner Tipp: Trink mal ein Glas Wasser 💧"), ("ruhig", "Hier ist alles ruhig. Verdächtig ruhig … 😄"),
          ("oh", "Hast du das Knarzen gehört? Ich war’s nicht 👻"), ("freut", "Ich bin der Kern vom Haus – im wahrsten Sinn! ✨"),
          ("freut", "Ich pass auf, dass alles läuft 👀")]
ZUFALL_XMAS = [("freut", "Ho ho ho! Ich glaub, da liegt was unterm Baum 🎄"), ("winkt", "Frohe Weihnachten! 🎄"), ("freut", "Plätzchen wären jetzt toll 🍪")]


def zufall_satz(now=None):
    """Ein Spruch für einen Zufalls-Auftritt am PC: (Stimmung, Text)."""
    pool = list(ZUFALL) + (list(ZUFALL_XMAS) * 2 if weihnachtszeit(now) else [])
    return random.choice(pool)


_HIDE = ("k-eyes-happy", "k-eyes-shut", "k-mouth-big", "k-umbrella", "k-zzz", "k-xmas")
_SHOW = {"ruhig": (), "freut": ("k-eyes-happy", "k-mouth-big"), "schlaf": ("k-eyes-shut", "k-zzz"), "regen": ("k-umbrella",),
         "oh": ("k-mouth-big",), "winkt": (), "gaehn": ("k-eyes-shut", "k-mouth-big")}


def bild_svg(mood="ruhig", xmas=False):
    """SVG für die PNG-Bilder am PC (wird beim Entwickeln mit rsvg-convert nach kerni_png.py gerendert)."""
    s = SVG.replace('class="k-svg"', 'xmlns="http://www.w3.org/2000/svg"').replace(' width="100%" height="100%"', ' width="216" height="270"')
    show = set(_SHOW[mood]) | ({"k-xmas"} if xmas else set())
    for c in _HIDE:
        s = s.replace(f'class="{c}"', f'class="{c}" style="display:{"inline" if c in show else "none"}"')
    if mood in ("freut", "schlaf", "gaehn"):
        s = s.replace('class="k-eyes-open"', 'class="k-eyes-open" style="display:none"')
    if mood in ("freut", "oh", "gaehn"):
        s = s.replace('class="k-mouth"', 'class="k-mouth" style="display:none"')
    if mood == "winkt":
        s = s.replace('class="k-arm-r"', 'class="k-arm-r" transform="rotate(-125 97 90)"')
    if xmas:
        s = s.replace('class="k-roof"', 'class="k-roof" style="display:none"')
    return s


def einsetzen(html):
    """Setzt CSS + JS in eine Seite ein (Platzhalter {{KERNI_CSS}} und {{KERNI_JS}})."""
    return html.replace("{{KERNI_CSS}}", CSS).replace("{{KERNI_JS}}", JS_SVG + JS_COMMON)
