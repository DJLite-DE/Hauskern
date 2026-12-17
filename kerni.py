# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Die Hauskern-Autoren
"""Kerni – der Hausgeist als kleines Maskottchen (ab 8.24.0).

Ein Geist mit Hausdach als Hut und leuchtendem „Kern“ am Bauch. Am Tablet (Wand-Display) wuselt er herum und
schläft im Ruhemodus, am Handy schaut er vom Rand herein, am PC meldet er sich in der Ecke.
Alles ist reines SVG/CSS/JavaScript – keine Bilder, kein Internet. Pro Gerät ein Schalter (Standard: AUS).

Dieses Modul liefert nur Text (CSS/JS/SVG), die Seiten setzen ihn ein: kerni.CSS, kerni.JS_COMMON.
Texte der Sprechblase: kerni.sprueche() im Browser, kerni.satz() am PC.
"""
import random
import time

# Die Figur. Ausdruck wird über CSS-Klassen am <svg> geschaltet: k-happy, k-sleep, k-rain.
SVG = r"""<svg class="k-svg" viewBox="0 0 120 150" width="100%" height="100%" aria-hidden="true">
<g class="k-body">
 <ellipse cx="60" cy="144" rx="30" ry="4.5" fill="#000" opacity=".18"/>
 <path d="M20 74C20 44 38 30 60 30s40 14 40 44v52q-10 10-20 0t-20 0t-20 0t-20 0Z" fill="#EEEDFE" stroke="#7F77DD" stroke-width="3" stroke-linejoin="round"/>
 <path d="M34 38L60 12l26 26Z" fill="#D85A30" stroke="#993C1D" stroke-width="3" stroke-linejoin="round"/>
 <rect x="68" y="14" width="7" height="12" rx="1.5" fill="#993C1D"/>
 <g class="k-eyes-open" fill="#26215C"><ellipse cx="46" cy="70" rx="5" ry="7"/><ellipse cx="74" cy="70" rx="5" ry="7"/>
  <circle cx="47.6" cy="67" r="1.7" fill="#fff"/><circle cx="75.6" cy="67" r="1.7" fill="#fff"/></g>
 <g class="k-eyes-happy" fill="none" stroke="#26215C" stroke-width="3.2" stroke-linecap="round"><path d="M40 72q6-9 12 0M68 72q6-9 12 0"/></g>
 <g class="k-eyes-shut" fill="none" stroke="#26215C" stroke-width="3" stroke-linecap="round"><path d="M40 71q6 5 12 0M68 71q6 5 12 0"/></g>
 <ellipse cx="36" cy="84" rx="6" ry="4" fill="#F4A6C0" opacity=".75"/><ellipse cx="84" cy="84" rx="6" ry="4" fill="#F4A6C0" opacity=".75"/>
 <path class="k-mouth" d="M52 86q8 7 16 0" fill="none" stroke="#26215C" stroke-width="3" stroke-linecap="round"/>
 <path class="k-mouth-big" d="M50 84q10 14 20 0Z" fill="#7a2f4a" stroke="#26215C" stroke-width="2.5" stroke-linejoin="round"/>
 <circle class="k-core" cx="60" cy="108" r="9" fill="#FFD27A"/><circle cx="60" cy="108" r="4.5" fill="#FFF3C9"/>
 <path d="M24 92q-10 4-12 14M96 92q10 4 12 14" fill="none" stroke="#7F77DD" stroke-width="3" stroke-linecap="round"/>
</g>
<g class="k-umbrella"><path d="M16 42q44-46 88 0z" fill="#4a8df8" stroke="#22519c" stroke-width="3" stroke-linejoin="round"/><path d="M60 42v26" stroke="#22519c" stroke-width="3" stroke-linecap="round"/></g>
<g class="k-zzz" fill="#7F77DD" font-family="sans-serif" font-weight="700"><text x="92" y="30" font-size="16">z</text><text x="102" y="16" font-size="12">z</text></g>
</svg>"""

CSS = r"""
#kerni{position:fixed;z-index:60;width:var(--kw,84px);height:calc(var(--kw,84px)*1.25);left:0;bottom:0;display:none;touch-action:manipulation;
 -webkit-tap-highlight-color:transparent;cursor:pointer;transition:transform 3.2s cubic-bezier(.45,.05,.4,1)}
#kerni.on{display:block}
#kerni .k-in{width:100%;height:100%;animation:kbob 3.2s ease-in-out infinite;transform-origin:50% 100%}
#kerni .k-flip{width:100%;height:100%;transition:transform .25s}
#kerni.jump .k-in{animation:kjump .8s ease}
@keyframes kbob{50%{transform:translateY(-6%)}}
@keyframes kjump{0%{transform:translateY(0)}35%{transform:translateY(-38%) rotate(7deg)}70%{transform:translateY(0) rotate(-5deg)}100%{transform:translateY(0)}}
#kerni .k-eyes-happy,#kerni .k-eyes-shut,#kerni .k-mouth-big,#kerni .k-umbrella,#kerni .k-zzz{display:none}
#kerni.happy .k-eyes-open,#kerni.sleep .k-eyes-open{display:none}
#kerni.happy .k-eyes-happy{display:inline}#kerni.sleep .k-eyes-shut{display:inline}
#kerni.happy .k-mouth{display:none}#kerni.happy .k-mouth-big{display:inline}
#kerni.sleep .k-zzz{display:inline;animation:kz 2.4s ease-in-out infinite}
#kerni.rain .k-umbrella{display:inline}
#kerni .k-core{animation:kcore 2.6s ease-in-out infinite;transform-origin:60px 108px}
#kerni.sleep .k-core{animation-duration:5s}
@keyframes kcore{50%{opacity:.55;transform:scale(1.18)}}
@keyframes kz{50%{transform:translate(3px,-5px);opacity:.5}}
#kerni.sleep .k-in{animation-duration:5.5s}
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
#kcfg .kp{background:#191b21;color:#f2f3f5;border-radius:20px;padding:22px 24px;width:min(420px,92vw);font-family:-apple-system,"Segoe UI",Roboto,sans-serif}
#kcfg h3{font-size:19px;margin-bottom:12px}#kcfg label{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:12px 0;font-size:15px}
#kcfg select,#kcfg textarea{background:#22252d;color:#f2f3f5;border:1px solid #333845;border-radius:10px;padding:8px;font:inherit}
#kcfg textarea{width:100%;height:84px;margin-top:6px}#kcfg small{color:#8b919c;display:block;margin-top:4px}
#kcfg .kb{display:flex;gap:10px;justify-content:flex-end;margin-top:16px}#kcfg button{background:#4a8df8;color:#fff;border:0;border-radius:12px;padding:10px 18px;font:inherit;font-size:15px}
#kcfg button.g{background:#22252d}
"""

# Gemeinsame Logik (Tablet + Handy). Aufruf: Kerni.init({mode:"wall"|"phone", state:()=>S})
JS_COMMON = r"""
const Kerni=(()=>{
 const K={on:false,mode:"wall",st:()=>null,x:0,idleAt:0,sleeping:false,timers:[]};
 const LS=(k,d)=>{try{const v=localStorage.getItem("kerni_"+k);return v===null?d:JSON.parse(v)}catch(e){return d}};
 const SS=(k,v)=>{try{localStorage.setItem("kerni_"+k,JSON.stringify(v))}catch(e){}};
 K.cfg=()=>({on:LS("on",false),idle:LS("idle",mode0()),own:LS("own","")});
 function mode0(){return K.mode==="wall"?10:0}
 const $k=s=>document.querySelector(s);
 const rnd=(a,b)=>a+Math.random()*(b-a);
 const pick=a=>a[Math.floor(Math.random()*a.length)];
 let el,bub,deck,bt;
 function build(){
  if($k("#kerni"))return;
  el=document.createElement("div");el.id="kerni";el.innerHTML='<div class="k-in"><div class="k-flip">'+KERNI_SVG+'</div></div>';
  bub=document.createElement("div");bub.id="kbub";
  deck=document.createElement("div");deck.id="kdeck";deck.innerHTML='<div class="kc" id="kclock">--:--</div><div class="kd" id="kdate"></div><div style="width:min(110px,22vw);height:calc(min(110px,22vw)*1.25);margin-top:4vh" id="kslot"></div><div class="kt">Antippen weckt Kerni</div>';
  document.body.append(deck,el,bub);
  el.addEventListener("click",e=>{e.stopPropagation();poke()});
  deck.addEventListener("click",e=>{e.stopPropagation();wake()});
 }
 function setMood(m){el.classList.remove("happy","sleep","rain");if(m)for(const x of m.split(" "))el.classList.add(x)}
 function say(t,ms){if(!K.on||!t)return;bub.textContent=t;bub.classList.add("show");place();clearTimeout(bt);bt=setTimeout(()=>bub.classList.remove("show"),ms||6500)}
 function place(){const r=el.getBoundingClientRect();const w=bub.offsetWidth||200;let x=r.left+r.width/2-w/2;x=Math.max(8,Math.min(innerWidth-w-8,x));
  bub.style.left=x+"px";bub.style.top=Math.max(8,r.top-bub.offsetHeight-14)+"px";bub.style.setProperty("--ka",Math.max(14,Math.min(w-28,r.left+r.width/2-x-7))+"px")}
 function jump(){el.classList.remove("jump");void el.offsetWidth;el.classList.add("jump");setTimeout(()=>el.classList.remove("jump"),850)}
 function happy(ms){setMood("happy");jump();setTimeout(()=>{if(!K.sleeping)setMood(rainNow()?"rain":"")},ms||2200)}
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
  const fun=["Ich pass auf, dass alles läuft 👀","Hier ist alles ruhig. Verdächtig ruhig … 😄","Ich bin der Kern vom Haus – im wahrsten Sinn! ✨","Kleiner Tipp: Trink mal ein Glas Wasser 💧","Ich hab dich lieb, Hauskern auch 💜"];
  const pool=out.slice(0,3).concat(own,own,fun);
  return {first:hello()+(out.length?" "+out[0]:""),more:pool.length?pool:fun};
 }
 function poke(){reset();if(K.sleeping){wake();return}happy();const s=sprueche();say(Math.random()<.5?s.first:pick(s.more),7000)}
 // Bewegung (nur Wand): wuselt am unteren Rand entlang
 function walk(){
  if(!K.on||K.mode!=="wall"||K.sleeping)return;
  const w=el.offsetWidth,max=Math.max(40,innerWidth-w-16);const nx=Math.round(rnd(16,max));
  el.querySelector(".k-flip").style.transform=nx<K.x?"scaleX(-1)":"scaleX(1)";
  K.x=nx;el.style.transform="translateX("+nx+"px)";
  if(bub.classList.contains("show"))setTimeout(place,3300);
  K.timers.push(setTimeout(walk,rnd(7000,15000)));
 }
 function mid(){if(K.mode==="wall"){const w=el.offsetWidth;K.x=Math.round(innerWidth/2-w/2);el.style.transform="translateX("+K.x+"px)"}}
 // Ruhemodus (Wand)
 function reset(){K.idleAt=Date.now()}
 function checkIdle(){
  const c=K.cfg();if(!K.on||K.mode!=="wall"||!c.idle||K.sleeping)return;
  if(Date.now()-K.idleAt>c.idle*60000)sleep();
 }
 function sleep(){
  K.sleeping=true;K.timers.forEach(clearTimeout);K.timers=[];bub.classList.remove("show");
  deck.classList.add("on");$k("#kslot").appendChild(el);el.style.cssText="position:static;width:100%;height:100%;transform:none;display:block";el.classList.add("on");setMood("sleep");tickDeck();
 }
 function wake(){
  if(!K.sleeping)return;K.sleeping=false;deck.classList.remove("on");document.body.append(el);el.style.cssText="";el.classList.add("on");
  mid();reset();setMood("");happy(2600);setTimeout(()=>{const s=sprueche();say(s.first,8000)},500);
  K.timers.push(setTimeout(walk,9000));
 }
 function tickDeck(){if(!K.sleeping)return;const d=new Date();$k("#kclock").textContent=d.toLocaleTimeString("de-DE",{hour:"2-digit",minute:"2-digit"});
  $k("#kdate").textContent=d.toLocaleDateString("de-DE",{weekday:"long",day:"numeric",month:"long"});setTimeout(tickDeck,10000)}
 // Phone: schaut vom unteren Rand herein
 function peek(){
  if(!K.on||K.mode!=="phone")return;
  el.style.setProperty("--kw","64px");el.style.left="auto";el.style.right="8px";el.style.bottom=(document.getElementById("bn")?64:6)+"px";
  setMood(rainNow()?"rain":"");
 }
 K.init=(o)=>{K.mode=o.mode;K.st=o.state||(()=>null);build();K.apply()};
 K.apply=()=>{
  const c=K.cfg();K.on=!!c.on;if(!el)return;
  if(!K.on){el.classList.remove("on");bub.classList.remove("show");deck.classList.remove("on");K.timers.forEach(clearTimeout);K.timers=[];K.sleeping=false;return}
  el.classList.add("on");reset();
  if(K.mode==="wall"){el.style.left="0";el.style.bottom="calc(env(safe-area-inset-bottom) + 1vh)";el.style.setProperty("--kw","clamp(70px,9vw,130px)");mid();K.timers.push(setTimeout(walk,4000));setInterval(checkIdle,15000)}
  else{peek();setInterval(()=>{if(K.on&&!document.hidden&&Math.random()<.35)el.classList.toggle("peek")},20000)}
  setTimeout(()=>say(sprueche().first,5500),1200);
 };
 K.activity=reset;K.tick=()=>{if(K.on&&!K.sleeping){setMood(rainNow()?"rain":"");const S=K.st();
   const fin=S&&(S.printers||[]).find(p=>p.state==="FINISH");if(fin&&K._fin!==fin.name){K._fin=fin.name;happy(3500);say("Dein Druck ist fertig! 🎉 "+(fin.name||""),9000)}else if(!fin)K._fin=null}};
 K.settings=()=>{
  const c=K.cfg();let d=$k("#kcfg");if(d)d.remove();d=document.createElement("div");d.id="kcfg";d.className="on";
  d.innerHTML='<div class="kp"><h3>👻 Kerni</h3><label>Kerni anzeigen<input type="checkbox" id="kc_on" '+(c.on?"checked":"")+' style="width:22px;height:22px"></label>'+
   (K.mode==="wall"?'<label>Ruhemodus nach<select id="kc_idle">'+[[0,"nie"],[3,"3 Min."],[5,"5 Min."],[10,"10 Min."],[20,"20 Min."],[30,"30 Min."]].map(a=>'<option value="'+a[0]+'" '+(c.idle==a[0]?"selected":"")+'>'+a[1]+'</option>').join("")+'</select></label><small>Dann wird der Bildschirm dunkel (Uhr, Kerni schläft). Das Tablet muss am Strom bleiben und darf den Bildschirm nicht selbst ausschalten.</small>':"")+
   '<label style="display:block">Eigene Sprüche<textarea id="kc_own" placeholder="Einer pro Zeile …">'+(c.own||"").replace(/&/g,"&amp;").replace(/</g,"&lt;")+'</textarea></label><small>Gelten nur auf diesem Gerät.</small>'+
   '<div class="kb"><button class="g" id="kc_x">Abbrechen</button><button id="kc_ok">Speichern</button></div></div>';
  document.body.append(d);d.addEventListener("click",e=>{if(e.target===d)d.remove()});
  $k("#kc_x").onclick=()=>d.remove();
  $k("#kc_ok").onclick=()=>{SS("on",$k("#kc_on").checked);if($k("#kc_idle"))SS("idle",+$k("#kc_idle").value);SS("own",$k("#kc_own").value);d.remove();location.reload()};
 };
 return K})();
"""

JS_SVG = "const KERNI_SVG=" + repr(SVG).replace("\\n", "\\n") + ";\n"

# ---------------------------------------------------------------- PC (Tk) -------------------------------------------
PC_MOODS = ("ruhig", "freut", "schlaf", "regen")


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


def bild_svg(mood="ruhig"):
    """SVG für die PNG-Bilder am PC (wird beim Entwickeln mit rsvg-convert nach assets/kerni-<mood>.png gerendert)."""
    s = SVG.replace('class="k-svg"', 'xmlns="http://www.w3.org/2000/svg"').replace(' width="100%" height="100%"', ' width="240" height="300"')
    hide = {"k-eyes-happy", "k-eyes-shut", "k-mouth-big", "k-umbrella", "k-zzz"}
    show = {"ruhig": set(), "freut": {"k-eyes-happy", "k-mouth-big"}, "schlaf": {"k-eyes-shut", "k-zzz"}, "regen": {"k-umbrella"}}[mood]
    for c in hide:
        disp = "inline" if c in show else "none"
        s = s.replace(f'class="{c}"', f'class="{c}" style="display:{disp}"')
    if mood in ("freut", "schlaf"):
        s = s.replace('class="k-eyes-open"', 'class="k-eyes-open" style="display:none"').replace('class="k-mouth"', 'class="k-mouth" style="display:none"') if mood == "freut" else s.replace('class="k-eyes-open"', 'class="k-eyes-open" style="display:none"')
    return s


def einsetzen(html):
    """Setzt CSS + JS in eine Seite ein (Platzhalter {{KERNI_CSS}} und {{KERNI_JS}})."""
    return html.replace("{{KERNI_CSS}}", CSS).replace("{{KERNI_JS}}", JS_SVG + JS_COMMON)
