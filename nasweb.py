# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
nasweb.py – die Oberfläche „Speicher & NAS“ (Seite /nas, gleiche Anmeldung wie die Handy-Oberfläche).

Für Einsteiger gebaut: Ampel statt Fachbegriffe, jede Einstellung mit einem Satz erklärt, gefährliche Dinge
(Platte leeren) nur mit eingetippter Bestätigung.
"""

PAGE = r"""<!DOCTYPE html>
<html lang="de"{{LOOK}}><head>
{{LOOKJS}}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="{{THEMECOLOR}}">
<link rel="icon" href="/favicon.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<title>Speicher & NAS · {{APP}}</title>
<style>
:root{--bg:#0e1015;--bg2:#13161d;--card:#181b23;--card2:#21252f;--line:rgba(255,255,255,.07);--fg:#eef0f4;--mut:#8f97a6;
 --acc:#5b8cff;--acc2:#8a6bff;--ok:#36d399;--warn:#f5b544;--bad:#f87272;--unk:#6b7280;--r:20px;--ease:cubic-bezier(.2,.8,.2,1)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}
body{background:radial-gradient(1200px 500px at 85% -10%,rgba(91,140,255,.13),transparent 60%),radial-gradient(900px 400px at -10% 0%,rgba(138,107,255,.10),transparent 60%),var(--bg);min-height:100vh}
a{color:var(--acc);text-decoration:none}
header{position:sticky;top:0;z-index:10;display:flex;align-items:center;gap:12px;padding:calc(env(safe-area-inset-top) + 12px) 18px 12px;
 background:rgba(14,16,21,.75);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border-bottom:1px solid var(--line)}
header .back{width:36px;height:36px;border-radius:12px;background:var(--card2);display:grid;place-items:center;color:var(--fg);font-size:18px}
header h1{margin:0;font-size:18px;font-weight:700;letter-spacing:-.01em}header h1 small{display:block;font-size:12px;font-weight:500;color:var(--mut)}
header .sp{flex:1}
.pill{display:inline-flex;align-items:center;gap:6px;padding:5px 10px;border-radius:999px;font-size:12.5px;font-weight:600;background:var(--card2);color:var(--mut);white-space:nowrap}
.pill i{width:8px;height:8px;border-radius:50%;background:currentColor}
.c-gut{color:var(--ok)}.c-beobachten{color:var(--warn)}.c-kritisch{color:var(--bad)}.c-unbekannt{color:var(--unk)}
main{max-width:1040px;margin:0 auto;padding:16px 14px calc(env(safe-area-inset-bottom) + 40px)}
h2{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);margin:26px 6px 10px;font-weight:700;display:flex;align-items:center;gap:8px}
h2 .x{margin-left:auto;text-transform:none;letter-spacing:0;font-weight:600}
.card{background:linear-gradient(180deg,rgba(255,255,255,.025),transparent),var(--card);border:1px solid var(--line);border-radius:var(--r);padding:16px;position:relative;overflow:hidden}
.grid{display:grid;gap:12px;grid-template-columns:1fr}
@media(min-width:760px){.grid.two{grid-template-columns:1fr 1fr}.grid.three{grid-template-columns:repeat(3,1fr)}}
.hero{display:flex;gap:18px;align-items:center;padding:20px}
.ring{--p:0;--col:var(--ok);width:92px;height:92px;border-radius:50%;flex:none;display:grid;place-items:center;
 background:conic-gradient(var(--col) calc(var(--p)*1%),rgba(255,255,255,.07) 0)}
.ring>div{width:74px;height:74px;border-radius:50%;background:var(--card);display:grid;place-items:center;text-align:center;font-size:12px;color:var(--mut)}
.ring b{display:block;font-size:20px;color:var(--fg);font-weight:750;line-height:1.1}
.hero h3{margin:0 0 4px;font-size:20px;letter-spacing:-.01em}.hero p{margin:0;color:var(--mut);font-size:14px}
.facts{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.fact{background:var(--card2);border-radius:12px;padding:7px 11px;font-size:12.5px;color:var(--mut)}.fact b{color:var(--fg);font-weight:650}
.disk{display:flex;flex-direction:column;gap:12px}
.dh{display:flex;gap:12px;align-items:flex-start}
.di{width:46px;height:46px;border-radius:14px;flex:none;display:grid;place-items:center;font-size:22px;background:var(--card2)}
.dn{font-weight:700;font-size:15.5px;line-height:1.25;word-break:break-word}.ds{color:var(--mut);font-size:12.5px;margin-top:2px}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.tag{font-size:11.5px;font-weight:650;padding:3px 8px;border-radius:8px;background:var(--card2);color:var(--mut)}
.tag.role-daten{background:rgba(91,140,255,.18);color:#9db8ff}.tag.role-sicherung{background:rgba(138,107,255,.18);color:#bba8ff}.tag.sys{background:rgba(255,255,255,.08)}
.health{display:flex;gap:10px;align-items:center;padding:10px 12px;border-radius:14px;background:var(--bg2)}
.lamp{width:12px;height:12px;border-radius:50%;flex:none;box-shadow:0 0 0 4px rgba(255,255,255,.04)}
.lamp.gut{background:var(--ok);box-shadow:0 0 12px rgba(54,211,153,.55)}.lamp.beobachten{background:var(--warn);box-shadow:0 0 12px rgba(245,181,68,.5)}
.lamp.kritisch{background:var(--bad);box-shadow:0 0 14px rgba(248,114,114,.6);animation:pulse 1.6s infinite}.lamp.unbekannt{background:var(--unk)}
@keyframes pulse{50%{box-shadow:0 0 2px rgba(248,114,114,.2)}}
.health b{font-size:14px}.health .why{color:var(--mut);font-size:12.5px;margin-top:1px}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.m{background:var(--bg2);border-radius:12px;padding:8px 10px}.m span{display:block;font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.05em}.m b{font-size:15px}
.bar{height:8px;border-radius:5px;background:rgba(255,255,255,.07);overflow:hidden}.bar i{display:block;height:100%;border-radius:5px;background:linear-gradient(90deg,var(--acc),var(--acc2))}
.bar.hi i{background:linear-gradient(90deg,var(--warn),var(--bad))}
.part{display:flex;flex-direction:column;gap:5px;font-size:12.5px;color:var(--mut)}
.part .l{display:flex;justify-content:space-between;gap:8px}.part .l b{color:var(--fg);font-weight:600}
.btns{display:flex;gap:8px;flex-wrap:wrap}
button,.btn{font:600 14px inherit;font-family:inherit;border:0;border-radius:12px;padding:10px 14px;background:var(--card2);color:var(--fg);cursor:pointer;transition:transform .12s var(--ease),opacity .2s;display:inline-flex;align-items:center;gap:6px}
button:active{transform:scale(.97)}button:disabled{opacity:.45;cursor:default}
button.pri{background:linear-gradient(135deg,var(--acc),var(--acc2));color:#fff;box-shadow:0 6px 18px rgba(91,140,255,.25)}
button.ghost{background:transparent;border:1px solid var(--line)}button.dang{background:rgba(248,114,114,.14);color:#ffb4b4}
button.sm{padding:7px 11px;font-size:13px;border-radius:10px}
details{border-top:1px solid var(--line);padding-top:10px}summary{cursor:pointer;color:var(--mut);font-size:13px;font-weight:600;list-style:none}summary::-webkit-details-marker{display:none}
summary:after{content:" ›";}details[open] summary:after{content:" ‹"}
.kv{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;font-size:13px;margin-top:8px}.kv span{color:var(--mut)}
.reasons{margin:8px 0 0;padding-left:18px;font-size:13px;color:var(--fg)}.reasons li{margin:3px 0}
.fold{display:flex;gap:12px;align-items:flex-start}
.fold .fi{width:42px;height:42px;border-radius:13px;background:var(--card2);display:grid;place-items:center;font-size:20px;flex:none}
.fold .fb{flex:1;min-width:0}.fold .fn{font-weight:700}.fold .fs{color:var(--mut);font-size:12.5px}
.opts{display:flex;flex-direction:column;gap:2px;margin-top:10px}
.opt{display:flex;align-items:center;gap:10px;padding:8px 0;border-top:1px solid var(--line);font-size:13.5px}
.opt .t{flex:1}.opt small{display:block;color:var(--mut);font-size:12px}
.sw{position:relative;width:46px;height:28px;border-radius:14px;background:#3a3f4b;flex:none;border:0;padding:0;transition:background .2s}
.sw:after{content:"";position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:50%;background:#fff;transition:left .2s var(--ease)}
.sw.on{background:var(--ok)}.sw.on:after{left:21px}.sw:disabled{opacity:.5}
.steps{display:flex;gap:8px;margin:2px 0 14px}.steps i{flex:1;height:5px;border-radius:3px;background:rgba(255,255,255,.08)}.steps i.on{background:linear-gradient(90deg,var(--acc),var(--acc2))}
.choice{display:flex;gap:12px;align-items:center;padding:12px;border-radius:14px;background:var(--bg2);border:1.5px solid transparent;cursor:pointer;margin-top:8px}
.choice.sel{border-color:var(--acc);background:rgba(91,140,255,.08)}.choice .dn{font-size:14.5px}
.note{font-size:13px;color:var(--mut);background:var(--bg2);border-radius:14px;padding:11px 13px;margin-top:10px}
.note.ok{color:#b6f0d6;background:rgba(54,211,153,.09)}.note.warn{color:#ffe0a6;background:rgba(245,181,68,.10)}.note.bad{color:#ffc7c7;background:rgba(248,114,114,.10)}
input,select{font:15px inherit;font-family:inherit;background:var(--bg2);color:var(--fg);border:1px solid var(--line);border-radius:12px;padding:10px 12px;width:100%}
input:focus,select:focus{outline:2px solid rgba(91,140,255,.5);border-color:transparent}
label.f{display:block;font-size:12.5px;color:var(--mut);margin:10px 0 5px}
.seg{display:flex;background:var(--bg2);border-radius:12px;padding:3px;gap:3px}.seg button{flex:1;background:transparent;border-radius:9px;padding:8px;font-size:13px;color:var(--mut)}.seg button.on{background:var(--card2);color:var(--fg)}
.os{display:flex;gap:10px;align-items:flex-start;padding:10px 0;border-top:1px solid var(--line);font-size:13.5px}.os:first-of-type{border:0}
.os b{display:block}.os code{background:var(--bg2);padding:2px 7px;border-radius:7px;font-size:13px;color:#cfd8ff;user-select:all}
.empty{text-align:center;padding:26px 12px;color:var(--mut)}.empty .big{font-size:40px}
.prog{margin-top:10px}.spin{display:inline-block;width:14px;height:14px;border:2px solid rgba(255,255,255,.25);border-top-color:#fff;border-radius:50%;animation:sp 1s linear infinite;vertical-align:-2px}
@keyframes sp{to{transform:rotate(360deg)}}
#toast{position:fixed;left:50%;bottom:calc(env(safe-area-inset-bottom) + 22px);transform:translateX(-50%) translateY(30px);opacity:0;background:#2a2f3b;color:#fff;padding:11px 16px;border-radius:14px;font-size:14px;box-shadow:0 10px 30px rgba(0,0,0,.4);transition:.3s var(--ease);max-width:90vw;z-index:50}
#toast.on{opacity:1;transform:translateX(-50%) translateY(0)}
.modal{position:fixed;inset:0;background:rgba(0,0,0,.55);backdrop-filter:blur(4px);display:none;align-items:flex-end;justify-content:center;z-index:40}
.modal.on{display:flex}.sheet{background:var(--card);border:1px solid var(--line);border-radius:24px 24px 0 0;padding:20px 18px calc(env(safe-area-inset-bottom) + 20px);width:100%;max-width:560px;max-height:88vh;overflow:auto}
@media(min-width:760px){.modal{align-items:center}.sheet{border-radius:24px}}
.sheet h3{margin:0 0 6px;font-size:19px}.sheet p{color:var(--mut);margin:0 0 6px;font-size:14px}
.login{max-width:380px;margin:12vh auto;text-align:center}
{{LOOKCSS}}
</style></head><body>
<header><a class="back" href="/" title="Zurück zu Hauskern">‹</a><h1>Speicher &amp; NAS<small id="sub">{{APP}}</small></h1><span class="sp"></span><span class="pill" id="pill"><i></i><span>…</span></span></header>
<main id="m"><div class="empty"><span class="spin"></span></div></main>
<div class="modal" id="md" onclick="if(event.target===this)closeM()"><div class="sheet" id="mdc"></div></div>
<div id="toast"></div>
<script>
const $=s=>document.querySelector(s);let S=null,W={step:0,data:"",backup:""},busy=false,timer=null;
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const ST={gut:"Gesund",beobachten:"Im Blick behalten",kritisch:"Bitte handeln",unbekannt:"Keine Werte"};
const KIND={HDD:"🖴",SSD:"⚡",NVMe:"⚡",SD:"💾"};
const ROLE={daten:"Datenplatte",sicherung:"Sicherungsplatte"};
function toast(t){const e=$("#toast");e.textContent=t;e.classList.add("on");clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove("on"),3600)}
async function api(p,b){const r=await fetch(p,b?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b),credentials:"same-origin"}:{credentials:"same-origin"});
 if(r.status==401){showLogin();throw new Error("login")}const j=await r.json().catch(()=>({ok:false,msg:"Antwort nicht lesbar"}));if(r.status==403)throw new Error(j.error||j.msg||"Keine Berechtigung");return j}
async function load(){try{S=await api("/api/nas/state");render()}catch(e){if(e.message!="login")$("#m").innerHTML=`<div class="card empty"><div class="big">⚠️</div>${esc(e.message)}</div>`}
 clearTimeout(timer);timer=setTimeout(load,S&&(S.mirror.running||S.scanning)?2500:20000)}
async function act(op,args,okmsg){if(busy)return;busy=true;document.body.style.cursor="progress";
 try{const j=await api("/api/nas/action",Object.assign({op},args||{}));toast((j.ok?"":"⚠ ")+(j.msg||okmsg||"Erledigt"));if(j.state){S=j.state;render()}else load();return j}
 catch(e){if(e.message!="login")toast("⚠ "+e.message)}finally{busy=false;document.body.style.cursor=""}}
function showLogin(){$("#m").innerHTML=`<div class="card login"><div style="font-size:42px">🔐</div><h3 style="margin:8px 0">Bitte anmelden</h3><p style="color:var(--mut)">Melde dich zuerst in Hauskern an – dann geht es hier direkt weiter.</p><a class="btn pri" style="justify-content:center;margin-top:10px;background:linear-gradient(135deg,var(--acc),var(--acc2));color:#fff" href="/?weiter=nas">Zu Hauskern</a></div>`}
function nf(v){return String(v).replace(".",",")}
function lamp(s){return `<span class="lamp ${s}"></span>`}
function edit(){return S.can_edit&&S.platform=="server"}

function render(){const s=S;let h="";
 const w=s.worst,n=s.disks.length,probs=s.disks.filter(d=>d.health.status=="kritisch"||d.health.status=="beobachten").length;
 $("#pill").className="pill c-"+(n?w:"unbekannt");$("#pill span").textContent=n?(probs?probs+" Hinweis"+(probs>1?"e":""):"Alles gesund"):"keine Platten";
 $("#sub").textContent=s.platform=="windows"?"Dieser PC":(s.host||"Heimserver");
 h+=hero();
 if(s.platform=="windows")h+=`<div class="note" style="margin-top:12px">💡 <b>Das hier ist dein Windows-PC.</b> Du siehst die Gesundheit seiner Platten – auch von angeschlossenen USB-Platten. Das eigentliche NAS (Freigaben, nächtliche Sicherung) läuft später auf dem <b>Heimserver</b>. Dort sieht diese Seite genauso aus, nur mit allen Knöpfen.</div>`;
 if(s.platform=="linux-ohne-helfer")h+=`<div class="note warn" style="margin-top:12px">🔧 <b>Der NAS-Helfer fehlt noch.</b> Bitte am Heimserver einmal <code>bash install.sh</code> im Hauskern-Ordner ausführen – danach kann diese Seite Platten einbinden und freigeben.</div>`;
 if(s.platform=="server"&&!s.roles.daten&&s.can_edit)h+=wizardCard();
 h+=`<h2>Platten <span class="x"><button class="sm ghost" onclick="act('rescan')" ${s.scanning?"disabled":""}>${s.scanning?'<span class="spin"></span>':"↻"} Neu suchen</button>${s.can_edit||s.platform=="windows"?` <button class="sm ghost" onclick="smartNow()">🩺 Genau prüfen</button>`:""}</span></h2>`;
 h+=n?`<div class="grid two">${s.disks.map(diskCard).join("")}</div>`:`<div class="card empty"><div class="big">🔌</div>Keine Platten gefunden. Ist das Gehäuse eingeschaltet und per USB verbunden?</div>`;
 if(s.platform!="windows"){h+=foldersSec();h+=mirrorSec();h+=netSec();h+=settingsSec()}
 else h+=previewSec();
 $("#m").innerHTML=h}

function hero(){const s=S,d=s.roles.daten,b=s.roles.sicherung,l=s.mirror.last;let ring="",t,p;
 const n=s.disks.length,w=s.worst,col={gut:"var(--ok)",beobachten:"var(--warn)",kritisch:"var(--bad)",unbekannt:"var(--unk)"}[w];
 if(d&&d.online){ring=`<div class="ring" style="--p:${d.used_pct||0};--col:${d.used_pct>=90?"var(--bad)":d.used_pct>=80?"var(--warn)":"var(--acc)"}"><div><b>${d.used_pct}%</b>belegt</div></div>`;
  t=w=="kritisch"?"Eine Platte braucht Hilfe":w=="beobachten"?"Läuft – mit einem Hinweis":"Dein NAS läuft rund";
  p=`${esc(d.free_text)} frei von ${esc(d.total_text)} auf der Datenplatte`}
 else{const ok=s.disks.filter(x=>x.health.status=="gut").length;ring=`<div class="ring" style="--p:${n?Math.round(ok/n*100):0};--col:${col}"><div><b>${ok}/${n}</b>gesund</div></div>`;
  t=!n?"Noch keine Platten":w=="kritisch"?"Eine Platte braucht Hilfe":w=="beobachten"?"Fast alles gut":"Alle Platten sind gesund";
  p=s.platform=="windows"?"Gesundheit der Platten an diesem PC":"Das NAS ist noch nicht eingerichtet"}
 let f="";if(d)f+=`<span class="fact">📂 Daten: <b>${esc(d.name)}</b>${d.online?"":" · ⚠ nicht da"}</span>`;
 if(b)f+=`<span class="fact">🛟 Sicherung: <b>${esc(b.name)}</b>${b.online?" · "+esc(b.free_text)+" frei":" · ⚠ nicht da"}</span>`;
 if(l)f+=`<span class="fact">${l.ok?"✅":"⚠️"} Letzte Sicherung <b>${when(l.ts)}</b></span>`;else if(d&&b)f+=`<span class="fact">🕒 Erste Sicherung <b>heute ${esc(s.mirror.time)} Uhr</b></span>`;
 return `<div class="card hero">${ring}<div style="min-width:0"><h3>${t}</h3><p>${p}</p>${f?`<div class="facts">${f}</div>`:""}</div></div>`}
function when(ts){const d=new Date(ts*1000),n=new Date(),y=new Date(n-864e5);const hm=d.toLocaleTimeString("de-DE",{hour:"2-digit",minute:"2-digit"});
 if(d.toDateString()==n.toDateString())return"heute "+hm;if(d.toDateString()==y.toDateString())return"gestern "+hm;return d.toLocaleDateString("de-DE",{day:"numeric",month:"short"})+" "+hm}

function diskCard(d){const hs=d.health;let tags=`<span class="tag">${esc(d.size_text)}</span><span class="tag">${esc(d.kind=="?"?"Laufwerk":d.kind=="HDD"?"Festplatte":d.kind)}</span>${d.conn!=d.kind?`<span class="tag">${esc(d.conn)}</span>`:""}`;
 if(d.power=="standby")tags+=`<span class="tag">😴 schläft</span>`;else if(d.power=="active")tags+=`<span class="tag">⚡ aktiv</span>`;
 if(d.system)tags+=`<span class="tag sys">System</span>`;if(d.role)tags+=`<span class="tag role-${d.role}">${ROLE[d.role]}</span>`;
 const met=[];met.push(["Temperatur",d.temp!=null?d.temp+" °C":"–"]);met.push(["In Betrieb",d.age_text||"–"]);
 met.push(d.life!=null?["Lebensdauer",d.life+" %"]:["Fehlerstellen",(d.pending||0)+(d.uncorrectable||0)+(d.realloc||0)||(d.detail?"0":"–")]);
 let parts=d.parts.filter(p=>p.size&&!(d.system&&p.size<4e9)).map(p=>`<div class="part"><div class="l"><span><b>${esc(p.role?ROLE[p.role]:(p.name||"Partition"))}${p.mount&&p.mount.length<=3?" ("+esc(p.mount)+")":""}</b> ${esc((p.fs||"").toUpperCase())}</span><span>${p.free!=null?esc(p.free_text)+" frei":esc(p.size_text)}</span></div>${p.used_pct!=null?`<div class="bar ${p.used_pct>=90?"hi":""}"><i style="width:${p.used_pct}%"></i></div>`:""}</div>`).join("");
 let act="";if(edit()&&!d.system){const pp=bigPart(d);
  if(d.role)act=`<button class="sm ghost" onclick="unassign('${d.role}')">Aus dem NAS nehmen</button>`;
  else if(pp)act=`${S.roles.daten?"":`<button class="sm" onclick="assign('${pp.uuid}','daten')">📂 Als Datenplatte</button>`}${S.roles.sicherung?"":`<button class="sm" onclick="assign('${pp.uuid}','sicherung')">🛟 Als Sicherung</button>`}`;
  if(!d.role)act+=`<button class="sm dang" onclick="prep('${esc(d.dev)}','${esc(d.name)}','${esc(d.size_text)}')">🧹 Leeren…</button>`}
 const why=hs.reasons&&hs.reasons.length?hs.reasons[0]:(d.detail?"":S.platform=="windows"?"Für Temperatur & Fehlerzähler: „Genau prüfen“":(d.power=="standby"?"Die Platte schläft – Werte kommen, wenn sie das nächste Mal wach ist":"Werte kommen beim nächsten Durchlauf (alle 6 Stunden)"));
 return `<div class="card disk"><div class="dh"><div class="di">${KIND[d.kind]||"💽"}</div><div style="min-width:0;flex:1"><div class="dn">${esc(d.name)}</div><div class="tags">${tags}</div></div></div>
 <div class="health">${lamp(hs.status)}<div><b class="c-${hs.status}">${esc(hs.title)}</b><div class="why">${esc(why)}</div></div></div>
 <div class="metrics">${met.map(m=>`<div class="m"><span>${m[0]}</span><b>${esc(m[1])}</b></div>`).join("")}</div>${parts}${(d.awake&&d.awake.length)?`<details class="why" style="margin-top:8px"><summary style="cursor:pointer">🕒 Wann war die Platte wach? (${d.awake.length} letzte Phasen)</summary>${d.awake.map(a=>`<div style="margin:3px 0">${when(a.von)}${a.bis?" – "+new Date(a.bis*1000).toLocaleTimeString("de-DE",{hour:"2-digit",minute:"2-digit"}):" – <b>jetzt noch wach</b>"} · ${a.min>=60?Math.floor(a.min/60)+" Std. "+(a.min%60)+" Min.":a.min+" Min."}</div>`).join("")}<div style="margin-top:6px;opacity:.75">Wacht sie oft ohne Grund auf? Dann greift etwas regelmäßig auf die Platte zu (z. B. Fotos, Sicherung, Indexdienst).</div></details>`:""}
 ${act?`<div class="btns">${act}</div>`:""}
 <details><summary>Details</summary>${hs.reasons&&hs.reasons.length>1?`<ul class="reasons">${hs.reasons.map(r=>`<li>${esc(r)}</li>`).join("")}</ul>`:""}
 <div class="kv"><span>Gerät</span><b>${esc(d.dev)}</b><span>Seriennummer</span><b>${esc(d.serial||"–")}</b>
 ${d.realloc!=null?`<span>Ersetzte Stellen</span><b>${d.realloc}</b>`:""}${d.pending!=null?`<span>Wackelige Stellen</span><b>${d.pending}</b>`:""}${d.uncorrectable!=null?`<span>Lesefehler</span><b>${d.uncorrectable}</b>`:""}${d.crc!=null?`<span>Kabelfehler</span><b>${d.crc}</b>`:""}
 ${d.hours!=null?`<span>Betriebsstunden</span><b>${d.hours.toLocaleString("de-DE")}</b>`:""}<span>Quelle</span><b>${esc({smartctl:"Selbstdiagnose (SMART)","windows-admin":"Windows (genau)",windows:"Windows (einfach)"}[d.source]||"–")}</b></div></details></div>`}
function bigPart(d){let b=null;for(const p of d.parts)if(p.uuid&&p.fs&&(!b||(p.size||0)>(b.size||0)))b=p;return b}

function wizardCard(){const s=S,cands=s.disks.filter(d=>!d.system&&bigPart(d));
 const step=W.step;let h=`<h2>Einrichten</h2><div class="card"><div class="steps">${[0,1,2].map(i=>`<i class="${i<=step?"on":""}"></i>`).join("")}</div>`;
 if(!cands.length)return h+`<div class="empty" style="padding:8px"><div class="big">🔌</div><b>Schließ die Platten an</b><br>Sobald Hauskern sie sieht, geht es hier weiter.</div></div>`;
 if(step==0){h+=`<h3 style="margin:0 0 4px">1 · Welche Platte speichert eure Daten?</h3><p style="color:var(--mut);margin:0">Am besten die größte. Was schon darauf liegt, <b>bleibt unverändert</b> – Hauskern legt nur einen neuen Ordner „NAS“ an.</p>`;
  h+=cands.map(d=>choice(d,"data")).join("");h+=`<div class="btns" style="margin-top:14px"><button class="pri" ${W.data?"":"disabled"} onclick="W.step=1;render()">Weiter</button></div>`}
 else if(step==1){h+=`<h3 style="margin:0 0 4px">2 · Und welche Platte sichert sie?</h3><p style="color:var(--mut);margin:0">Jede Nacht kopiert Hauskern das Wichtige dorthin. Fällt eine Platte aus, ist alles noch auf der anderen. Du kannst das auch später machen.</p>`;
  h+=cands.filter(d=>bigPart(d).uuid!=W.data).map(d=>choice(d,"backup")).join("");
  const dd=cands.find(d=>bigPart(d).uuid==W.data),bb=cands.find(d=>bigPart(d).uuid==W.backup);
  if(dd&&bb&&parseSize(bb.size_text)<parseSize(dd.size_text))h+=`<div class="note warn">💡 Die Sicherungsplatte ist kleiner als die Datenplatte. Kein Problem: Hauskern sichert dann nur die wichtigen Bereiche (Fotos, Familie, Sicherungen) – und warnt, bevor es zu eng wird.</div>`;
  h+=`<div class="btns" style="margin-top:14px"><button class="ghost" onclick="W.step=0;render()">Zurück</button><button class="ghost" onclick="W.backup='';W.step=2;render()">Später</button><button class="pri" ${W.backup?"":"disabled"} onclick="W.step=2;render()">Weiter</button></div>`}
 else{const dd=cands.find(d=>bigPart(d).uuid==W.data),bb=cands.find(d=>bigPart(d).uuid==W.backup);
  h+=`<h3 style="margin:0 0 4px">3 · Alles klar?</h3><div class="facts"><span class="fact">📂 Daten: <b>${esc(dd?dd.name+" · "+dd.size_text:"–")}</b></span><span class="fact">🛟 Sicherung: <b>${esc(bb?bb.name+" · "+bb.size_text:"später")}</b></span></div>
  <div class="note ok">✅ Es wird nichts formatiert und nichts gelöscht.</div><label class="f">Passwort für den Zugriff im Heimnetz (Benutzer „${esc(s.share_user)}“, mind. 8 Zeichen)</label><input id="wpw" type="password" autocomplete="new-password" placeholder="z. B. ein Satz, den ihr euch merkt">
  <div class="btns" style="margin-top:14px"><button class="ghost" onclick="W.step=1;render()">Zurück</button><button class="pri" onclick="finishWiz()">NAS einrichten</button></div>`}
 return h+`</div>`}
function parseSize(t){const m=/([\d,]+)\s*(TB|GB|MB)/.exec(t||"");if(!m)return 0;return parseFloat(m[1].replace(",","."))*{TB:1e12,GB:1e9,MB:1e6}[m[2]]}
function choice(d,k){const p=bigPart(d),sel=W[k]==p.uuid;return `<div class="choice ${sel?"sel":""}" onclick="W['${k}']='${p.uuid}';render()"><div class="di">${KIND[d.kind]||"💽"}</div><div style="flex:1;min-width:0"><div class="dn">${esc(d.name)}</div><div class="ds">${esc(d.size_text)} · ${esc((p.fs||"").toUpperCase())} · ${p.used!=null?esc(fmtB(p.used))+" belegt":""}</div></div>${lamp(d.health.status)}</div>`}
function fmtB(b){if(b>=1e12)return nf((b/1e12).toFixed(1))+" TB";if(b>=1e9)return Math.round(b/1e9)+" GB";return Math.round(b/1e6)+" MB"}
async function finishWiz(){const pw=$("#wpw").value;if(pw&&pw.length<8){toast("⚠ Passwort: mindestens 8 Zeichen");return}
 const a=await act("assign",{uuid:W.data,role:"daten"});if(!a||!a.ok)return;
 if(W.backup)await act("assign",{uuid:W.backup,role:"sicherung"});if(pw)await act("login",{user:S.share_user,pw});W={step:0,data:"",backup:""};load()}
function assign(u,role){confirmM(role=="daten"?"Als Datenplatte nehmen?":"Als Sicherungsplatte nehmen?",role=="daten"?"Hauskern bindet die Platte ein und legt den Ordner „NAS“ an. Vorhandene Dateien bleiben genau, wie sie sind.":"Hauskern legt den Ordner „Hauskern-Sicherung“ an und kopiert jede Nacht dorthin. Vorhandene Dateien bleiben.","Ja, einbinden",()=>act("assign",{uuid:u,role}))}
function unassign(role){confirmM("Aus dem NAS nehmen?","Die Platte wird sauber gelöst. Auf ihr wird nichts gelöscht – danach kannst du sie abziehen.","Lösen",()=>act("unassign",{role}))}
function prep(dev,name,size){openM(`<h3>🧹 Platte leeren und neu einrichten</h3><p><b>${esc(name)}</b> (${esc(size)})</p><div class="note bad">⚠️ Dabei wird <b>alles auf dieser Platte gelöscht</b>. Das lässt sich nicht rückgängig machen. Nur machen, wenn wirklich nichts Wichtiges mehr darauf ist.</div><label class="f">Zur Sicherheit bitte <b>LÖSCHEN</b> eintippen</label><input id="cf" autocomplete="off" autocapitalize="characters"><div class="btns" style="margin-top:14px"><button class="ghost" onclick="closeM()">Abbrechen</button><button class="dang" onclick="const c=$('#cf').value;closeM();act('prepare',{dev:'${esc(dev)}',confirm:c})">Endgültig leeren</button></div>`)}

function foldersSec(){const s=S,on=edit()&&s.roles.daten;let h=`<h2>Bereiche ${on?`<span class="x"><button class="sm ghost" onclick="addFolder()">＋ Neuer Bereich</button></span>`:""}</h2>`;
 if(!s.folders.length)return h+`<div class="card empty"><div class="big">📂</div>Sobald eine Datenplatte eingebunden ist, erscheinen hier eure Bereiche – Fotos, Familie, Sicherungen …</div>`;
 h+=`<div class="grid two">`+s.folders.map(f=>`<div class="card"><div class="fold"><div class="fi">${esc(f.icon)}</div><div class="fb"><div class="fn">${esc(f.name)}</div><div class="fs">${esc(f.info)}${f.size_text?` · <b style="color:var(--fg)">${esc(f.size_text)}</b>`:""}</div></div>${on&&f.id!="bestand"?`<button class="sm ghost" onclick="folderMenu('${f.id}')">⋯</button>`:""}</div>
 <div class="opts">${opt(f,"share","Im Heimnetz freigegeben","Am PC, Mac und iPhone sichtbar",on)}${opt(f,"readonly","Nur lesen","Niemand kann hier versehentlich etwas löschen",on&&f.id!="bestand"||on)}${opt(f,"backup","Nachts sichern",f.id=="bestand"?"Nur wenn die Sicherungsplatte groß genug ist":"Kopie auf die Sicherungsplatte",on&&(f.id!="bestand"||s.mirror.mode=="alles"))}</div></div>`).join("")+`</div>`;
 return h}
function opt(f,k,t,sub,en){const v=k=="backup"?f.in_backup:f[k];return `<div class="opt"><div class="t">${t}<small>${sub}</small></div><button class="sw ${v?"on":""}" ${en?"":"disabled"} onclick="tog('${f.id}','${k}',${!v})" aria-label="${t}"></button></div>`}
function tog(id,k,v){const b={};b[k]=v;act("folder",{id,values:b})}
function addFolder(){openM(`<h3>Neuer Bereich</h3><p>Zum Beispiel „Musik“, „Filme“ oder „Steuer“.</p><label class="f">Name</label><input id="fn" maxlength="40"><div class="btns" style="margin-top:14px"><button class="ghost" onclick="closeM()">Abbrechen</button><button class="pri" onclick="const n=$('#fn').value;closeM();act('add_folder',{name:n})">Anlegen</button></div>`);setTimeout(()=>$("#fn").focus(),50)}
function folderMenu(id){const f=S.folders.find(x=>x.id==id);openM(`<h3>${esc(f.icon)} ${esc(f.name)}</h3><p>Liegt auf dem Heimserver unter <code>${esc(f.path)}</code></p><label class="f">Umbenennen</label><input id="rn" value="${esc(f.name)}" maxlength="40"><div class="btns" style="margin-top:14px"><button class="pri" onclick="const n=$('#rn').value;closeM();act('folder',{id:'${id}',values:{name:n}})">Speichern</button><button class="dang" onclick="closeM();confirmM('Bereich ausblenden?','Die Dateien bleiben auf der Platte – der Bereich verschwindet nur hier und aus dem Heimnetz.','Ausblenden',()=>act('remove_folder',{id:'${id}'}))">Ausblenden</button></div>`)}

function mirrorSec(){const s=S,m=s.mirror,on=edit();let h=`<h2>Nächtliche Sicherung</h2><div class="card">`;
 if(!s.roles.sicherung)return h+`<div class="empty" style="padding:6px"><div class="big">🛟</div><b>Noch keine Sicherungsplatte</b><br>Ohne zweite Platte gibt es nur eine Kopie eurer Daten. Wähl oben bei „Platten“ eine aus.</div></div>`;
 if(m.running){const p=m.progress;h+=`<div style="display:flex;gap:10px;align-items:center"><span class="spin"></span><b>Sichert gerade „${esc(p.folder)}“ …</b></div><div class="ds" style="margin-top:6px">${p.done.toLocaleString("de-DE")} Dateien geprüft${p.file?" · "+esc(p.file.slice(-60)):""}</div><div class="btns" style="margin-top:10px"><button class="sm ghost" onclick="act('mirror_stop')">Anhalten</button></div>`}
 else{const l=m.last;h+=l?`<div class="note ${l.ok?"ok":"bad"}" style="margin-top:0">${l.ok?"✅":"⚠️"} <b>${when(l.ts)}</b> · ${l.ok?`${l.copied.toLocaleString("de-DE")} neue oder geänderte Dateien (${esc(fmtB(l.copied_bytes))}), ${l.files.toLocaleString("de-DE")} insgesamt`:esc(l.msg)}${l.ok&&l.trashed?` · ${l.trashed} in den Papierkorb`:""}${l.ok&&l.msg?` · ${esc(l.msg)}`:""}</div>`:`<div class="note" style="margin-top:0">🕒 Die erste Sicherung läuft heute um ${esc(m.time)} Uhr – oder jetzt gleich.</div>`;
  h+=`<div class="btns" style="margin-top:10px">${on?`<button class="pri sm" onclick="act('mirror_now')">Jetzt sichern</button>`:""}${on&&l&&!l.ok&&/fehlen auf einmal/.test(l.msg||"")?`<button class="sm dang" onclick="act('mirror_now',{force:true})">Trotzdem sichern</button>`:""}</div>`}
 if(m.need_pct!=null)h+=`<div class="part" style="margin-top:12px"><div class="l"><span>Gesichert werden ${m.need_unknown||m.estimating?"ca. ":""}<b>${esc(m.need_text)}</b></span><span>${m.need_pct}% der Sicherungsplatte</span></div><div class="bar ${m.need_pct>=85?"hi":""}"><i style="width:${Math.min(100,m.need_pct)}%"></i></div></div>${m.fits===false?`<div class="note bad">Passt nicht mehr auf die Sicherungsplatte! Bereiche abwählen oder eine größere Platte nehmen.</div>`:m.need_pct>=85?`<div class="note warn">Die Sicherungsplatte wird langsam voll – Zeit für eine größere.</div>`:""}`;
 h+=`<div class="opts"><div class="opt"><div class="t">Jede Nacht automatisch<small>Um <select style="width:auto;padding:4px 8px;display:inline-block" ${on?"":"disabled"} onchange="act('mirror_cfg',{values:{time:this.value}})">${times(m.time)}</select> Uhr – wenn niemand die Platten braucht</small></div><button class="sw ${m.enabled?"on":""}" ${on?"":"disabled"} onclick="act('mirror_cfg',{values:{enabled:${!m.enabled}}})"></button></div>
 <div class="opt" style="display:block"><div class="t">Was wird gesichert?</div><div class="seg" style="margin-top:8px"><button class="${m.mode=="wichtig"?"on":""}" ${on?"":"disabled"} onclick="act('mirror_cfg',{values:{mode:'wichtig'}})">Nur Wichtiges</button><button class="${m.mode=="alles"?"on":""}" ${on?"":"disabled"} onclick="act('mirror_cfg',{values:{mode:'alles'}})">Alles</button></div><small style="color:var(--mut);display:block;margin-top:6px">${m.mode=="alles"?"Die komplette Datenplatte inkl. bestehender Daten – braucht eine mindestens gleich große Sicherungsplatte.":"Alle Bereiche mit „Nachts sichern“ – ideal, wenn die Sicherungsplatte kleiner ist."}</small>${m.mode!="alles"?(m.all_pct!=null?`<div class="note ${m.all_fits?"ok":"bad"}">${m.all_fits?"✅":"⚠️"} Mit „Alles“ wären es ca. <b>${esc(m.all_text)}</b> (${m.all_pct}% der Sicherungsplatte) – ${m.all_fits?"das passt.":"das passt <b>nicht</b>."}</div>`:m.estimating?`<div class="note"><span class="spin"></span> Rechne aus, wie viel „Alles“ wäre …</div>`:""):""}</div>
 <div class="opt"><div class="t">Papierkorb<small>Gelöschtes bleibt ${m.trash_days} Tage auf der Sicherungsplatte – ein Versehen ist so nicht sofort für immer weg.</small></div></div></div></div>`;
 return h}
function times(cur){let o="",seen=false;for(let i=0;i<48;i++){const t=String(Math.floor(i/2)).padStart(2,"0")+":"+(i%2?"30":"00");seen=seen||t==cur;o+=`<option ${t==cur?"selected":""}>${t}</option>`}return seen?o:`<option selected>${esc(cur)}</option>`+o}
function netSec(){const s=S,h0=esc(s.host||"heimserver");if(!s.roles.daten)return"";const sh=s.folders.filter(f=>f.share&&f.id!="bestand");
 return `<h2>Im Heimnetz öffnen</h2><div class="card">${!s.share_pw_set?`<div class="note warn" style="margin-top:0">🔑 Noch kein Passwort gesetzt – ohne Passwort ist nichts freigegeben.</div>`:""}
 <div class="os"><span style="font-size:22px">🪟</span><div><b>Windows</b>Explorer öffnen, oben in die Adresszeile: <code>\\\\${h0}</code><br><small style="color:var(--mut)">Tipp: Rechtsklick auf „${esc(sh[0]?sh[0].name:"Familie")}“ → „Netzlaufwerk verbinden“, dann ist es immer da.</small></div></div>
 <div class="os"><span style="font-size:22px">🍎</span><div><b>Mac</b>Finder → Gehe zu → Mit Server verbinden: <code>smb://${h0}.local</code></div></div>
 <div class="os"><span style="font-size:22px">📱</span><div><b>iPhone / iPad</b>App „Dateien“ → ⋯ → „Mit Server verbinden“: <code>smb://${h0}.local</code></div></div>
 <div class="os"><span style="font-size:22px">👤</span><div><b>Anmelden mit</b>Benutzer <code>${esc(s.share_user)}</code> und eurem NAS-Passwort${edit()?` · <a href="#" onclick="pwM();return false">${s.share_pw_set?"ändern":"jetzt festlegen"}</a>`:""}</div></div></div>`}
function pwM(){openM(`<h3>🔑 NAS-Passwort</h3><p>Damit meldet ihr euch am PC, Mac oder iPhone an. Hauskern speichert es verschlüsselt.</p><label class="f">Benutzername</label><input id="pu" value="${esc(S.share_user)}"><label class="f">Neues Passwort (mind. 8 Zeichen)</label><input id="pp" type="password" autocomplete="new-password"><div class="btns" style="margin-top:14px"><button class="ghost" onclick="closeM()">Abbrechen</button><button class="pri" onclick="const u=$('#pu').value,p=$('#pp').value;closeM();act('login',{user:u,pw:p})">Speichern</button></div>`)}
function settingsSec(){const s=S,on=edit();if(!s.roles.daten&&!s.roles.sicherung)return"";
 return `<h2>Einstellungen</h2><div class="card"><div class="opt" style="border:0;padding-top:0"><div class="t">Platten schlafen lassen<small>Spart Strom und ist leiser. Beim ersten Zugriff wachen sie in ein paar Sekunden auf.</small></div>
 <select style="width:auto" ${on?"":"disabled"} onchange="act('sleep',{minutes:this.value})">${[[0,"nie"],[10,"nach 10 Min."],[20,"nach 20 Min."],[30,"nach 30 Min."],[60,"nach 1 Std."]].map(o=>`<option value="${o[0]}" ${o[0]==s.sleep_min?"selected":""}>${o[1]}</option>`).join("")}</select></div></div>`}
function previewSec(){return `<h2>Kommt mit dem Heimserver</h2><div class="grid three">
 <div class="card"><div class="fold"><div class="fi">📂</div><div class="fb"><div class="fn">Bereiche</div><div class="fs">Fotos, Familie, Sicherungen – im Heimnetz freigegeben, eure alten Daten bleiben unangetastet.</div></div></div></div>
 <div class="card"><div class="fold"><div class="fi">🛟</div><div class="fb"><div class="fn">Nächtliche Sicherung</div><div class="fs">Jede Nacht auf die zweite Platte, mit 30-Tage-Papierkorb.</div></div></div></div>
 <div class="card"><div class="fold"><div class="fi">📱</div><div class="fb"><div class="fn">Überall im Haus</div><div class="fs">Am PC, Mac und iPhone („Dateien“-App) – später auch Immich für die Fotos.</div></div></div></div></div>`}
async function smartNow(){if(S.platform=="windows")toast("Gleich fragt Windows nach Admin-Rechten – bitte am PC bestätigen 🙂");else toast("Lese die Gesundheit aller Platten …");await act("smart")}
function openM(h){$("#mdc").innerHTML=h;$("#md").classList.add("on")}function closeM(){$("#md").classList.remove("on")}
function confirmM(t,txt,btn,fn){window._cf=fn;openM(`<h3>${esc(t)}</h3><p>${esc(txt)}</p><div class="btns" style="margin-top:14px"><button class="ghost" onclick="closeM()">Abbrechen</button><button class="pri" onclick="closeM();window._cf()">${esc(btn)}</button></div>`)}
load();
</script></body></html>"""
import looks as _looks  # noqa: E402 – vier Looks (A–D), siehe looks.py
PAGE = PAGE.replace("{{LOOKJS}}", _looks.HEAD_JS).replace("{{LOOKCSS}}", _looks.NAS_CSS)


def handle_get(h, srv, path):
    """GET /nas und /api/nas/state – liefert True, wenn bearbeitet."""
    from urllib.parse import parse_qs, urlparse
    import users as U
    u = urlparse(h.path)
    if path in ("/nas", "/nas/"):
        extra = None
        k = parse_qs(u.query).get("k", [""])[0]
        if k and hasattr(srv.api, "nas_pc_login"):  # Einmal-Link vom PC-Fenster („⋯ Mehr → Speicher & NAS“)
            tok = srv.api.nas_pc_login(k, h.client_address[0])
            if tok:
                import webui
                look = parse_qs(u.query).get("look", [""])[0]
                extra = {"Set-Cookie": f"{webui.COOKIE}={tok}; Max-Age={webui.SESSION_DAYS * 86400}; Path=/; HttpOnly; "
                                       "SameSite=Strict", "Location": "/nas" + (f"?look={look}" if look.isalpha() else "")}
                h._send(302, b"", "text/plain", extra=extra)
                return True
        import looks
        h._send(200, looks.render(PAGE.replace("{{APP}}", srv.api.app_name), h._user()), "text/html; charset=utf-8")
        return True
    if path == "/api/nas/state":
        usr = h._need("nas", 1)
        if usr:
            h._send(200, srv.api.web_nas_state(usr, U.can(usr, "nas", 2)))
        return True
    return False


def handle_post(h, srv, path):
    import users as U
    if path != "/api/nas/action":
        return False
    usr = h._need("nas", 1)
    if not usr:
        return True
    b = h._body()
    op = str(b.get("op", ""))
    if op not in ("rescan",) and not U.can(usr, "nas", 2):
        if not (op == "smart" and U.can(usr, "nas", 1)):
            h._send(403, {"ok": False, "msg": "Dafür hast du keine Berechtigung 🔒"})
            return True
    h._send(200, srv.api.web_nas_action(usr, op, b))
    return True
