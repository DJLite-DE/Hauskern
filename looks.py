# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
looks.py – die vier Looks der Handy- und NAS-Oberfläche (gleiche Namen wie theme.py am PC).

    salbei   Salbei & Pfirsich  (Standard ab 8.16) – hell, Mint/Pfirsich, dunkelgrüne Banner und Leiste
    glas     A · Glas & Licht
    klar     B · Klar & ruhig   (hell, mit Dunkelmodus, wenn das Handy dunkel eingestellt ist)
    bento    C · Bento bunt
    cockpit  D · Cockpit

Jeder Nutzer wählt seinen Look am Handy unter ⚙ → 🎨 Aussehen; gespeichert wird er am Nutzer (gilt auf allen
seinen Geräten) und zusätzlich im Browser, damit schon die Anmeldeseite passt. Umgesetzt nur mit CSS über
<html data-look="…">. Der Aufbau (Banner, Kennzahlen, Leiste unten, Icon-Kacheln) ist für alle Looks gleich;
jeder Look setzt dafür nur Variablen (--hero, --nav, --ib…, --pill…).
"""
NAMES = ("salbei", "glas", "klar", "bento", "cockpit", "apfel")
DEFAULT = "salbei"
LIST = [{"id": "salbei", "title": "Salbei & Pfirsich", "sub": "Mint und Pfirsich – nachts automatisch dunkel"},
        {"id": "glas", "title": "A · Glas & Licht", "sub": "Milchglas auf Nachtblau"},
        {"id": "klar", "title": "B · Klar & ruhig", "sub": "Hell und aufgeräumt, nachts automatisch dunkel"},
        {"id": "bento", "title": "C · Bento bunt", "sub": "Kräftige Farben und große Zahlen"},
        {"id": "cockpit", "title": "D · Cockpit", "sub": "Schwarz mit Cyan – Technik-Look"},
        {"id": "apfel", "title": "E · Apfel", "sub": "Große Überschrift, Listen und Milchglas"}]
THEME_COLOR = {"salbei": "#e9f1ed", "glas": "#070b1f", "klar": "#f2f2f7", "bento": "#121212", "cockpit": "#06090d", "apfel": "#f2f2f7"}


def valid(name):
    return name if name in NAMES else DEFAULT


# Setzt den Look, bevor die Seite gemalt wird: ?look= (vom PC) > Browser-Speicher > Vorgabe vom Server
HEAD_JS = """<script>(function(){var d=document.documentElement,L=["salbei","glas","klar","bento","cockpit","apfel"],v=null;
try{var q=new URLSearchParams(location.search).get("look");if(L.indexOf(q)>=0){v=q;localStorage.setItem("hk_look",q)}}catch(e){}
if(!v){try{v=localStorage.getItem("hk_look")}catch(e){}}
if(L.indexOf(v)<0)v=d.getAttribute("data-look")||"salbei";d.setAttribute("data-look",v)})();
function hkLook(v){document.documentElement.setAttribute("data-look",v);try{localStorage.setItem("hk_look",v)}catch(e){}
 var m=document.querySelector('meta[name=theme-color]');if(m)m.content={salbei:"#e9f1ed",glas:"#070b1f",klar:"#f2f2f7",bento:"#121212",cockpit:"#06090d",apfel:"#f2f2f7"}[v]||"#e9f1ed"}
</script>"""

MONO = 'ui-monospace,"SF Mono",Menlo,Consolas,"DejaVu Sans Mono",monospace'

# „E · Apfel“ übernimmt alle Farben von „Klar“ (hell/dunkel) und legt eigenes Layout darüber
def _wie_klar(css):
    return css.replace("[data-look=klar]", ":is([data-look=klar],[data-look=apfel])")


_A = "[data-look=apfel] "
APFEL_CSS = "".join(f"{','.join(_A + s.strip() for s in sel.split('|'))}{{{body}}}\n" for sel, body in (
    ("header", "background:color-mix(in srgb,var(--bg) 75%,transparent);backdrop-filter:blur(30px) saturate(1.8);-webkit-backdrop-filter:blur(30px) saturate(1.8);border:0"),
    ("header img|header h1", "display:none"),
    ("#st", "margin-left:4px;margin-right:auto"),
    ("main", "padding-left:16px;padding-right:16px"),
    (".hero", "background:none;box-shadow:none;border:0;color:var(--fg);padding:0 6px;margin:6px 0 14px;min-height:0;border-radius:0;overflow:visible"),
    (".hero:before|.hero:after|.hero .av|.hero .hsub|.hero .hbtn", "display:none"),
    (".hero .hds", "color:var(--mut);opacity:1;font-size:13px;font-weight:600;text-transform:uppercase"),
    (".hero .hl|.hero .hl em", "color:var(--fg);font:700 34px/1.1 -apple-system,BlinkMacSystemFont,\"Segoe UI\",Roboto,sans-serif;letter-spacing:-.03em"),
    (".hero .hrow", "margin-top:10px"),
    (".hch span", "background:var(--card2);color:var(--fg)"),
    (".t|.sc", "border-radius:22px;background:var(--card);border:0;box-shadow:none"),
    (".t.on", "box-shadow:none"),
    (".t.alarm", "box-shadow:0 0 0 2px var(--bad)"),
    (".t.wx", "background:linear-gradient(160deg,#2f7ee8,#5aa6f5);color:#fff"),
    (".t.wx .s|.t.wx .n|.t.wx .big|.t.wx b", "color:#fff!important"),
    ("h2", "font-size:22px;font-weight:700;margin:26px 4px 10px"),
    ("#sec_Personen+.grid", "display:block;background:var(--card);border-radius:22px;padding:0 16px"),
    ("#sec_Personen+.grid .t", "box-shadow:none;border:0;display:grid;grid-template-columns:44px 1fr auto;column-gap:12px;align-items:center;min-height:0;padding:12px 0;border-radius:0;background:none;transform:none"),
    ("#sec_Personen+.grid .t+.t", "border-top:1px solid var(--line)"),
    ("#sec_Personen+.grid .ib", "grid-column:1;grid-row:1/span 2;width:44px;height:44px;border-radius:50%;margin:0"),
    ("#sec_Personen+.grid .t.on .ib", "background:#34c759"),
    ("#sec_Personen+.grid .n|#sec_Personen+.grid .s", "grid-column:2;margin:0;padding:0"),
    ("#sec_Personen+.grid .big", "grid-column:3;grid-row:1/span 2;margin:0;font-size:15px;font-weight:400;color:var(--mut)!important"),
    ("#sec_Szenen+.grid .t", "display:flex;flex-direction:column;justify-content:flex-end;min-height:92px;background:linear-gradient(150deg,#5d5be0,#8657dc)"),
    ("#sec_Szenen+.grid .t:nth-child(4n+2)", "background:linear-gradient(150deg,#1c2a5e,#3a4a8c)"),
    ("#sec_Szenen+.grid .t:nth-child(4n+3)", "background:linear-gradient(150deg,#c2410c,#d9650d)"),
    ("#sec_Szenen+.grid .t:nth-child(4n)", "background:linear-gradient(150deg,#0f766e,#0d9488)"),
    ("#sec_Szenen+.grid .n", "color:#fff;font-size:17px;padding:0"),
    ("#sec_Szenen+.grid .s|#sec_Szenen+.grid .big", "display:none"),
    ("button.b|a.b|label.b", "border-radius:99px"),
    ("#bn", "left:16px;right:16px;transform:none;max-width:440px;margin:0 auto;justify-content:space-between;padding:5px;background:color-mix(in srgb,var(--card) 66%,transparent);backdrop-filter:blur(24px) saturate(1.8);-webkit-backdrop-filter:blur(24px) saturate(1.8);border:1px solid var(--line)"),
    ("#bn button", "flex:1;color:var(--fg)"),
    ("#bn button.a", "background:var(--card2);color:var(--acc);box-shadow:none"),
))

# --------------------------------------------------------------------------- #
# Handy-Oberfläche (webui.py)
# --------------------------------------------------------------------------- #
PHONE_CSS = """
/* ===== Looks (looks.py) ===== */
:root{--topbg:rgba(17,19,24,.92);--solid:#1b1e25;--r:20px}
#sv .top,#vh .top,#hv .top,#lsv .top,#clv .top,#hcv .top,#bv .top,#rcv .top,#tv .top,#lv .top,#wv .top,#gv .top,#pv .top,#wxv .top,#rmv .top{background:var(--topbg)!important}
select option{background:var(--solid);color:var(--fg)}
.t,.li,.dv,.bat,.call,.vid,.res,.wns,.cam{border-radius:var(--r)}

/* ---------- A · Glas & Licht ---------- */
[data-look=glas]{--bg:#070b1f;--card:rgba(255,255,255,.075);--card2:rgba(255,255,255,.13);--on:rgba(79,155,255,.2);--fg:#f2f5ff;
 --mut:#9ba7ca;--acc:#4f9bff;--ok:#4ade80;--bad:#ff6b7a;--warn:#f5a524;--amb:#ffc861;--heat:#ff8a5c;--line:rgba(255,255,255,.13);
 --topbg:rgba(9,13,34,.62);--solid:#121937;--r:24px;
 --bgimg:radial-gradient(520px 460px at 12% -4%,rgba(79,155,255,.5),transparent 70%),radial-gradient(460px 420px at 108% 38%,rgba(140,90,255,.34),transparent 70%),radial-gradient(520px 420px at 15% 104%,rgba(245,165,36,.24),transparent 70%),#070b1f}
[data-look=glas] body,[data-look=glas] #sv,[data-look=glas] #vh,[data-look=glas] #hv,[data-look=glas] #lsv,[data-look=glas] #clv,
[data-look=glas] #hcv,[data-look=glas] #bv,[data-look=glas] #rcv,[data-look=glas] #tv,[data-look=glas] #lv,[data-look=glas] #wv,
[data-look=glas] #cv,[data-look=glas] #gv,[data-look=glas] #pv,[data-look=glas] #wxv,[data-look=glas] #rmv{background:var(--bgimg)}
[data-look=glas] body{min-height:100vh}
[data-look=glas] body:before{display:none}
[data-look=glas] header{background:rgba(9,13,34,.45);border-bottom-color:rgba(255,255,255,.08)}
[data-look=glas] .t,[data-look=glas] .li,[data-look=glas] .dv,[data-look=glas] .bat,[data-look=glas] .call,[data-look=glas] .vid,
[data-look=glas] .res,[data-look=glas] .wns,[data-look=glas] .ch,[data-look=glas] .st div,[data-look=glas] .li2,[data-look=glas] #news{
 background:rgba(255,255,255,.075);border:1px solid rgba(255,255,255,.13);backdrop-filter:blur(22px) saturate(160%);
 -webkit-backdrop-filter:blur(22px) saturate(160%);box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 10px 30px rgba(0,0,0,.22)}
[data-look=glas] .t.on{background:linear-gradient(155deg,rgba(79,155,255,.42),rgba(79,155,255,.12) 70%);border-color:rgba(130,180,255,.45);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.18),0 12px 32px rgba(40,110,255,.28)}
[data-look=glas] .sw{background:rgba(255,255,255,.18)}
[data-look=glas] .sw.on{background:linear-gradient(135deg,#7fb8ff,#3d84f5);box-shadow:0 0 14px rgba(79,155,255,.55)}
[data-look=glas] button.b,[data-look=glas] a.b,[data-look=glas] label.b{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.12)}
[data-look=glas] button.b.acc{background:linear-gradient(135deg,#7fb8ff,#3d84f5);border-color:transparent;box-shadow:0 8px 22px rgba(61,132,245,.4)}
[data-look=glas] button.b.red{background:rgba(255,90,110,.18);border-color:rgba(255,120,140,.3);color:#ffc2cc}
[data-look=glas] .bar{background:rgba(255,255,255,.12)}
[data-look=glas] .bar i{box-shadow:0 0 10px currentColor}
[data-look=glas] h2{color:rgba(230,236,255,.62)}
[data-look=glas] .big{font-weight:700;letter-spacing:-.02em}
[data-look=glas] .fm input,[data-look=glas] .fm select,[data-look=glas] .fm textarea,[data-look=glas] #login input{background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.14)}
[data-look=glas] #toast{background:rgba(20,28,64,.78);border-color:rgba(255,255,255,.14)}
[data-look=glas] .chips span,[data-look=glas] .dy span,[data-look=glas] .seg{background:rgba(255,255,255,.09)}
[data-look=glas] .seg button.on{background:rgba(255,255,255,.16)}
[data-look=glas] header img,[data-look=glas] #login img{box-shadow:0 8px 26px rgba(79,155,255,.45)}

/* ---------- B · Klar & ruhig (hell; Dunkelmodus folgt dem Handy) ---------- */
[data-look=klar]{--bg:#f2f2f7;--card:#ffffff;--card2:#e9e9ef;--on:#ffffff;--fg:#1c1c1e;--mut:#6e6e73;--acc:#0a6cff;--ok:#1fa45a;
 --bad:#e5353f;--warn:#c77c00;--amb:#c98400;--heat:#f0602a;--line:rgba(0,0,0,.07);--topbg:rgba(242,242,247,.86);--solid:#ffffff;--r:18px;
 --tile:rgba(255,255,255,.62);--shadow:0 4px 16px rgba(0,0,0,.07);--btn:rgba(10,108,255,.1);--btnfg:#0a6cff}
@media (prefers-color-scheme:dark){[data-look=klar]{--bg:#000;--card:#1c1c1e;--card2:#2c2c2e;--on:#2c2c2e;--fg:#f2f2f7;--mut:#98989f;
 --acc:#0a84ff;--ok:#30d158;--bad:#ff453a;--warn:#ffd60a;--amb:#ffd60a;--line:rgba(255,255,255,.08);--topbg:rgba(0,0,0,.8);--solid:#1c1c1e;
 --tile:#1c1c1e;--shadow:none;--btn:rgba(10,132,255,.18);--btnfg:#4aa3ff}}
[data-look=klar] body:before{display:none}
[data-look=klar] header{background:var(--topbg);border-bottom:1px solid var(--line)}
[data-look=klar] header img,[data-look=klar] #login img{box-shadow:0 6px 18px rgba(0,0,0,.12)}
[data-look=klar] h2{color:var(--fg);text-transform:none;letter-spacing:-.01em;font-size:20px;font-weight:700;margin:26px 4px 10px}
[data-look=klar] .t{background:var(--tile);border:0;box-shadow:none}
[data-look=klar] .t.on{background:var(--card);border:0;box-shadow:var(--shadow)}
[data-look=klar] .li,[data-look=klar] .dv,[data-look=klar] .bat,[data-look=klar] .call,[data-look=klar] .vid,[data-look=klar] .res,
[data-look=klar] .wns,[data-look=klar] .ch,[data-look=klar] .st div,[data-look=klar] .li2,[data-look=klar] #news{background:var(--card);border:0;box-shadow:var(--shadow)}
[data-look=klar] .sw{background:#d1d1d6;box-shadow:none}
[data-look=klar] .sw.on{background:#34c759}
[data-look=klar] button.b,[data-look=klar] a.b,[data-look=klar] label.b{background:var(--btn);color:var(--btnfg);box-shadow:none}
[data-look=klar] button.b.acc{background:var(--acc);color:#fff;box-shadow:0 4px 12px rgba(10,108,255,.25)}
[data-look=klar] button.b.red{background:rgba(229,53,63,.12);color:var(--bad)}
[data-look=klar] .bar{background:var(--card2)}
[data-look=klar] .big{font-weight:700;letter-spacing:-.02em}
[data-look=klar] #toast{background:var(--card);color:var(--fg);box-shadow:0 10px 30px rgba(0,0,0,.15)}
[data-look=klar] .tip{background:var(--card);border-color:var(--line);color:var(--fg)}
[data-look=klar] .vacb{background:rgba(255,159,10,.14);border-color:rgba(255,159,10,.3);color:#a35f00}
[data-look=klar] #off{background:rgba(255,159,10,.14);color:#a35f00}
[data-look=klar] .wxab{background:linear-gradient(135deg,color-mix(in srgb,var(--wc) 16%,var(--card)),var(--card))}
[data-look=klar] .sp .tube{border-color:var(--line)}
[data-look=klar] .ams i{border-color:rgba(0,0,0,.2)}
[data-look=klar] .chips span,[data-look=klar] .dy span{background:var(--card)}
[data-look=klar] #wn{background:linear-gradient(135deg,#0a6cff,#5e5ce6)}

/* ---------- C · Bento bunt ---------- */
[data-look=bento]{--bg:#121212;--card:#1e1e1e;--card2:#2b2b2b;--on:#ffd37a;--fg:#f5f5f0;--mut:#9a9a95;--acc:#ffd37a;--ok:#c6f36b;
 --bad:#ff6b5b;--warn:#ffb547;--amb:#ffd37a;--heat:#ff9b71;--line:rgba(255,255,255,.05);--topbg:rgba(18,18,18,.88);--solid:#1e1e1e;--r:26px}
[data-look=bento] body:before{display:none}
[data-look=bento] header{background:rgba(18,18,18,.85)}
[data-look=bento] h2{color:var(--fg);text-transform:none;letter-spacing:-.02em;font-size:21px;font-weight:800;margin:26px 6px 10px}
[data-look=bento] .grid{gap:10px}
[data-look=bento] .t{border:0;box-shadow:none;background:#1e1e1e}
[data-look=bento] .t.on{--p:#ffd37a;background:var(--p);border:0;box-shadow:none;color:#141414}
[data-look=bento] .grid .t.on:nth-child(5n+2){--p:#c6f36b}[data-look=bento] .grid .t.on:nth-child(5n+3){--p:#ff9b71}
[data-look=bento] .grid .t.on:nth-child(5n+4){--p:#a8c7ff}[data-look=bento] .grid .t.on:nth-child(5n){--p:#d9b8ff}
[data-look=bento] .t.on .s,[data-look=bento] .t.on .temps div{color:rgba(20,20,20,.68)}
[data-look=bento] .t.on .temps b,[data-look=bento] .t.on .n,[data-look=bento] .t.on .big,[data-look=bento] .t.on .big *{color:#141414!important}
[data-look=bento] .t.on .bar{background:rgba(0,0,0,.16)}[data-look=bento] .t.on .bar i{background:#141414!important}
[data-look=bento] .t.on button.b{background:#141414;color:#f5f5f0}
[data-look=bento] .big{font-weight:800;font-size:28px;letter-spacing:-.04em}
[data-look=bento] .n{font-weight:700}
[data-look=bento] .sw{background:rgba(255,255,255,.14);box-shadow:none}
[data-look=bento] .sw.on{background:#141414}[data-look=bento] .sw.on:after{background:#c6f36b}
[data-look=bento] .t:not(.on) .sw.on{background:#c6f36b}[data-look=bento] .t:not(.on) .sw.on:after{background:#141414}
[data-look=bento] button.b,[data-look=bento] a.b,[data-look=bento] label.b{background:#2b2b2b;border-radius:16px;box-shadow:none}
[data-look=bento] button.b.acc{background:#ffd37a;color:#141414;box-shadow:none}
[data-look=bento] button.b.red{background:#ff6b5b;color:#141414}
[data-look=bento] .li,[data-look=bento] .dv,[data-look=bento] .bat,[data-look=bento] .call,[data-look=bento] .vid,[data-look=bento] .res,
[data-look=bento] .wns,[data-look=bento] .ch,[data-look=bento] .st div,[data-look=bento] .li2{background:#1e1e1e;border:0}
[data-look=bento] .chips span.on,[data-look=bento] .dy span.on{background:#ffd37a;color:#141414}
[data-look=bento] #toast{background:#ffd37a;color:#141414;border:0}
[data-look=bento] #wn{background:#d9b8ff;color:#141414}
[data-look=bento] header img{border-radius:12px;box-shadow:none}

/* ---------- D · Cockpit ---------- */
[data-look=cockpit]{--bg:#06090d;--card:#0b1218;--card2:#14202a;--on:#0c2a33;--fg:#d7e3ea;--mut:#5d7180;--acc:#5ee7ff;--ok:#3dff9a;
 --bad:#ff5d6c;--warn:#ffb547;--amb:#ffb547;--heat:#ff8a5c;--line:#16232d;--topbg:rgba(6,9,13,.92);--solid:#0b1218;--r:12px;--mono:MONO}
[data-look=cockpit] body:before{background:linear-gradient(rgba(94,231,255,.035) 1px,transparent 1px) 0 0/100% 26px,
 linear-gradient(90deg,rgba(94,231,255,.035) 1px,transparent 1px) 0 0/26px 100%}
[data-look=cockpit] header{background:rgba(6,9,13,.85);border-bottom:1px solid #16232d}
[data-look=cockpit] header h1{font-family:var(--mono);letter-spacing:.14em;text-transform:uppercase;font-size:15px;color:#5ee7ff}
[data-look=cockpit] h2{font-family:var(--mono);color:#5ee7ff;letter-spacing:.2em;font-size:11px;font-weight:700;opacity:.9}
[data-look=cockpit] .t,[data-look=cockpit] .li,[data-look=cockpit] .dv,[data-look=cockpit] .bat,[data-look=cockpit] .call,
[data-look=cockpit] .vid,[data-look=cockpit] .res,[data-look=cockpit] .wns,[data-look=cockpit] .ch,[data-look=cockpit] .st div,[data-look=cockpit] .li2{
 background:linear-gradient(180deg,#0b1218,#080d12);border:1px solid #16232d;box-shadow:none}
[data-look=cockpit] .t.on{background:linear-gradient(180deg,#0d2129,#08131a);border-color:rgba(94,231,255,.42);
 box-shadow:0 0 0 1px rgba(94,231,255,.1),0 0 22px rgba(94,231,255,.1)}
[data-look=cockpit] .big,[data-look=cockpit] .temps b,[data-look=cockpit] .st b,[data-look=cockpit] .res .pr,[data-look=cockpit] .rmn,
[data-look=cockpit] #st,[data-look=cockpit] .le .tm,[data-look=cockpit] .sp .pc{font-family:var(--mono);letter-spacing:-.02em}
[data-look=cockpit] .s{letter-spacing:.01em}
[data-look=cockpit] .sw{border-radius:6px;background:#1c2a35;box-shadow:inset 0 0 0 1px #22394a}
[data-look=cockpit] .sw:after{border-radius:4px;background:#2f4250;box-shadow:none}
[data-look=cockpit] .sw.on{background:rgba(61,255,154,.12);box-shadow:inset 0 0 0 1px #3dff9a}
[data-look=cockpit] .sw.on:after{background:#3dff9a;box-shadow:0 0 10px #3dff9a}
[data-look=cockpit] button.b,[data-look=cockpit] a.b,[data-look=cockpit] label.b{background:transparent;border:1px solid #22394a;border-radius:9px;
 text-transform:uppercase;letter-spacing:.06em;font-size:12.5px;box-shadow:none}
[data-look=cockpit] button.b.acc{background:rgba(94,231,255,.08);border-color:#5ee7ff;color:#5ee7ff;box-shadow:0 0 14px rgba(94,231,255,.18)}
[data-look=cockpit] button.b.red{background:rgba(255,93,108,.06);border-color:#5a1f27;color:#ff5d6c}
[data-look=cockpit] .bar{background:#14202a;height:6px}[data-look=cockpit] .bar i{box-shadow:0 0 8px currentColor}
[data-look=cockpit] .dot{box-shadow:0 0 8px currentColor}
[data-look=cockpit] #toast{background:#0b1218;border:1px solid #22394a;font-family:var(--mono)}
[data-look=cockpit] .chips span.on,[data-look=cockpit] .dy span.on{background:transparent;color:#5ee7ff;box-shadow:inset 0 0 0 1px #5ee7ff}
[data-look=cockpit] #wn{background:#0c2a33;border:1px solid #5ee7ff;color:#5ee7ff}


/* ===== Neuer Aufbau (8.16) – für alle Looks ===== */
:root{--hero:linear-gradient(135deg,#1d3a74,#141b36);--herofg:#fff;--heromut:rgba(255,255,255,.66);--heroacc:#ffc861;--heroaccfg:#1a1400;
 --herochip:rgba(255,255,255,.1);--nav:rgba(20,24,34,.92);--navfg:rgba(255,255,255,.55);--navact:#4f8ff7;--navactfg:#fff;
 --ibbg:rgba(255,255,255,.08);--ibfg:var(--mut);--ibon:var(--acc);--ibonfg:#fff;--pill:rgba(255,255,255,.12);--pillon:var(--acc);--seg:var(--ok)}
main{padding-bottom:0}#app{padding-bottom:calc(env(safe-area-inset-bottom) + 104px)}
#toast{bottom:calc(env(safe-area-inset-bottom) + 96px)}
.hero{background:var(--hero);color:var(--herofg);border-radius:28px;padding:18px 18px 16px;margin:10px 0 12px;position:relative;overflow:hidden;
 box-shadow:0 14px 34px rgba(0,0,0,.16)}
.hero:after{content:"";position:absolute;right:-60px;top:-70px;width:220px;height:220px;border-radius:50%;background:radial-gradient(circle,rgba(255,255,255,.14),transparent 70%);pointer-events:none}
.hero .hd2{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.hero .hds{font-size:12.5px;color:var(--heromut);margin-bottom:4px}
.hero .hl{font-size:27px;font-weight:650;letter-spacing:-.025em;line-height:1.12}
.hero .hl em{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,"Times New Roman",serif;font-style:italic;font-weight:500;letter-spacing:-.01em}
.hero .hsub{font-size:13.5px;color:var(--heromut);margin:6px 0 14px}
.hero .av{display:flex;flex-shrink:0}.hero .av b{width:34px;height:34px;border-radius:50%;margin-left:-9px;display:grid;place-items:center;font-size:13px;
 background:var(--herochip);color:var(--herofg);border:2px solid rgba(255,255,255,.22);position:relative;backdrop-filter:blur(6px)}
.hero .av b.h:after{content:"";position:absolute;right:-1px;bottom:-1px;width:9px;height:9px;border-radius:50%;background:#4ade80;border:2px solid rgba(0,0,0,.25)}
.hero .hrow{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.hbtn{display:inline-flex;align-items:center;gap:7px;border:0;border-radius:999px;padding:10px 16px;font:650 14px inherit;font-family:inherit;
 background:var(--heroacc);color:var(--heroaccfg);box-shadow:0 6px 16px rgba(0,0,0,.18)}
.hch{display:flex;gap:6px;flex-wrap:wrap}.hch span{display:inline-flex;align-items:center;gap:6px;background:var(--herochip);border-radius:999px;padding:7px 11px;font-size:12.5px;white-space:nowrap}
.hch i{width:7px;height:7px;border-radius:50%;background:rgba(255,255,255,.45)}.hch i.g{background:#4ade80;box-shadow:0 0 8px #4ade80}
.scs{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:6px}
.sc{background:var(--card);border-radius:var(--r,20px);padding:14px;border:1px solid var(--line);cursor:pointer;min-width:0}
.sc .sh{display:flex;justify-content:space-between;align-items:center;font-size:13px;color:var(--mut)}
.sc .sv{font-size:34px;font-weight:600;letter-spacing:-.04em;margin:6px 0 4px;line-height:1}.sc .sv small{font-size:15px;color:var(--mut);letter-spacing:0;font-weight:500}
.sc .sf{font-size:12px;color:var(--mut);margin-top:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pills{display:flex;align-items:flex-end;gap:5px;height:70px;margin-top:8px}
.pills i{flex:1;border-radius:999px;background:var(--pill);position:relative;min-height:10px}
.pills i.now{background:var(--pillon)}.pills i em{position:absolute;top:-22px;left:50%;transform:translateX(-50%);font:600 10px inherit;font-family:inherit;font-style:normal;
 background:var(--fg);color:var(--bg);padding:2px 6px;border-radius:999px;white-space:nowrap}
.bar.seg{height:12px;border-radius:4px;background:repeating-linear-gradient(90deg,var(--card2) 0 6px,transparent 6px 9px)}
.bar.seg i{border-radius:3px;background:repeating-linear-gradient(90deg,var(--seg) 0 6px,transparent 6px 9px)!important;box-shadow:none}
.ib{width:38px;height:38px;border-radius:13px;display:grid;place-items:center;background:var(--ibbg);color:var(--ibfg);margin:0 0 9px}
.t.on .ib{background:var(--ibon);color:var(--ibonfg)}
#bn{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(env(safe-area-inset-bottom) + 12px);z-index:8;display:flex;gap:2px;padding:7px;
 background:var(--nav);border-radius:999px;box-shadow:0 14px 34px rgba(0,0,0,.28);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
#bn button{border:0;background:transparent;color:var(--navfg);width:58px;height:50px;border-radius:999px;display:flex;flex-direction:column;align-items:center;
 justify-content:center;gap:2px;font:600 9.5px inherit;font-family:inherit;cursor:pointer;transition:background .2s,color .2s}
#bn button.a{background:var(--navact);color:var(--navactfg);box-shadow:0 0 18px var(--navact)}
#bn{transition:translate .25s,opacity .25s}#bn.weg{translate:0 140%;opacity:0;pointer-events:none}
@media (hover:hover){.t,.sc{transition:transform .22s,box-shadow .22s}.t:hover,.sc:hover{transform:translateY(-3px)}}

/* ---------- ★ Salbei & Pfirsich (Standard) ---------- */
[data-look=salbei]{--bg:#edf3f0;--card:rgba(255,255,255,.88);--card2:#e6eeea;--on:#ffffff;--fg:#10201c;--mut:#6b7d77;--acc:#2f9e7a;--ok:#2f9e74;
 --bad:#dd5b45;--warn:#d98a2b;--amb:#d07f22;--heat:#e8774f;--line:rgba(255,255,255,.9);--topbg:rgba(237,243,240,.84);--solid:#ffffff;--r:26px;
 --hero:radial-gradient(260px 180px at 92% 0%,rgba(155,230,201,.28),transparent 70%),#0f2a24;--herofg:#f3faf6;--heromut:rgba(243,250,246,.62);
 --heroacc:#f6b48a;--heroaccfg:#2a1407;--herochip:rgba(255,255,255,.09);--nav:#0f2a24;--navfg:rgba(232,245,239,.55);--navact:#9be6c9;--navactfg:#0f2a24;
 --ibbg:#edf3f0;--ibfg:#2f6f5c;--ibon:#9be6c9;--ibonfg:#0f2a24;--pill:#f8d4bd;--pillon:#3f9d7f;--seg:#3f9d7f;
 --bgimg:radial-gradient(520px 420px at -5% -5%,#cfeadf,transparent 70%),radial-gradient(560px 520px at 105% 105%,#fbdcc8,transparent 70%),#edf3f0}
[data-look=salbei] body,[data-look=salbei] #sv,[data-look=salbei] #vh,[data-look=salbei] #hv,[data-look=salbei] #lsv,[data-look=salbei] #clv,
[data-look=salbei] #hcv,[data-look=salbei] #bv,[data-look=salbei] #rcv,[data-look=salbei] #tv,[data-look=salbei] #lv,[data-look=salbei] #wv,
[data-look=salbei] #cv,[data-look=salbei] #gv,[data-look=salbei] #pv,[data-look=salbei] #wxv,[data-look=salbei] #rmv{background:var(--bgimg)}
[data-look=salbei] body{min-height:100vh}
[data-look=salbei] body:before{display:none}
[data-look=salbei] header{background:var(--topbg);border-bottom:0}
[data-look=salbei] header h1,[data-look=salbei] header h1 span{color:#0f2a24}
[data-look=salbei] header img{border-radius:12px;box-shadow:0 6px 16px rgba(15,42,36,.18)}
[data-look=salbei] h2{color:#0f2a24;text-transform:none;letter-spacing:-.015em;font-size:19px;font-weight:650;margin:26px 4px 11px}
[data-look=salbei] .t,[data-look=salbei] .sc,[data-look=salbei] .li,[data-look=salbei] .dv,[data-look=salbei] .bat,[data-look=salbei] .call,[data-look=salbei] .vid,
[data-look=salbei] .res,[data-look=salbei] .wns,[data-look=salbei] .ch,[data-look=salbei] .st div,[data-look=salbei] .li2,[data-look=salbei] #news{
 background:rgba(255,255,255,.88);border:1px solid rgba(255,255,255,.95);box-shadow:0 10px 30px rgba(15,42,36,.07);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
[data-look=salbei] .t.on{background:linear-gradient(180deg,#dff4ec 0,#ffffff 58%);border-color:rgba(155,230,201,.9);box-shadow:0 14px 34px rgba(47,158,122,.14)}
[data-look=salbei] .t.alarm{background:linear-gradient(180deg,#fde4d8 0,#fff 58%)}
[data-look=salbei] .n{color:#0f2a24}
[data-look=salbei] .big{color:#0f2a24;font-weight:600;letter-spacing:-.035em;font-size:26px}
[data-look=salbei] .sc .sv{color:#0f2a24}
[data-look=salbei] .sw{background:#d5e0dc;box-shadow:none}
[data-look=salbei] .sw.on{background:#0f2a24}[data-look=salbei] .sw.on:after{background:#9be6c9}
[data-look=salbei] button.b,[data-look=salbei] a.b,[data-look=salbei] label.b{background:#e8f0ec;color:#0f2a24;border:0;border-radius:999px;box-shadow:none}
[data-look=salbei] button.b.acc{background:#0f2a24;color:#f3faf6}
[data-look=salbei] button.b.red{background:#fde3da;color:#b6402b}
[data-look=salbei] .bar{background:#e3ece8}
[data-look=salbei] .fm input,[data-look=salbei] .fm select,[data-look=salbei] .fm textarea,[data-look=salbei] #login input{background:#fff;border-color:#dfe8e4;color:#10201c}
[data-look=salbei] #toast{background:#0f2a24;color:#f3faf6;border:0}
[data-look=salbei] .tip{background:#fff;color:#10201c;border-color:#dfe8e4}
[data-look=salbei] .chips span,[data-look=salbei] .dy span,[data-look=salbei] .seg{background:#fff}
[data-look=salbei] .chips span.on,[data-look=salbei] .dy span.on,[data-look=salbei] .seg button.on{background:#0f2a24;color:#f3faf6}
[data-look=salbei] .vacb{background:#fde9dc;border-color:#f6b48a;color:#7a3a14}
[data-look=salbei] #off{background:#fde9dc;color:#7a3a14}
[data-look=salbei] .wxab{background:linear-gradient(135deg,color-mix(in srgb,var(--wc) 16%,#fff),#fff)}
[data-look=salbei] .ams i{border-color:rgba(15,42,36,.2)}
[data-look=salbei] #wn{background:#0f2a24;color:#f3faf6}
[data-look=salbei] .temps b{color:#0f2a24}
[data-look=salbei] #login{color:#10201c}
/* Salbei nachts: folgt dem Dunkelmodus des Handys (ab 8.21) */
@media (prefers-color-scheme:dark){
[data-look=salbei]{--bg:#0c1916;--card:rgba(22,42,36,.9);--card2:#1a302a;--on:#1f3a32;--fg:#e4f1eb;--mut:#8ea79e;--acc:#6fd3ad;--ok:#5fcf9e;
 --line:rgba(255,255,255,.06);--topbg:rgba(12,25,22,.86);--solid:#14271f;--hero:radial-gradient(260px 180px at 92% 0%,rgba(155,230,201,.16),transparent 70%),#123129;
 --nav:#081612;--navfg:rgba(228,241,235,.5);--ibbg:#1a302a;--ibfg:#9be6c9;--ibon:#9be6c9;--ibonfg:#0f2a24;--pill:#3a2c24;--pillon:#6fd3ad;--seg:#6fd3ad;
 --bgimg:radial-gradient(520px 420px at -5% -5%,rgba(47,158,122,.18),transparent 70%),radial-gradient(560px 520px at 105% 105%,rgba(240,162,115,.1),transparent 70%),#0c1916}
[data-look=salbei] header h1,[data-look=salbei] header h1 span,[data-look=salbei] h2,[data-look=salbei] .n,[data-look=salbei] .big,
[data-look=salbei] .sc .sv,[data-look=salbei] .temps b{color:#e4f1eb}
[data-look=salbei] .t,[data-look=salbei] .sc,[data-look=salbei] .li,[data-look=salbei] .dv,[data-look=salbei] .bat,[data-look=salbei] .call,[data-look=salbei] .vid,
[data-look=salbei] .res,[data-look=salbei] .wns,[data-look=salbei] .ch,[data-look=salbei] .st div,[data-look=salbei] .li2,[data-look=salbei] #news{
 background:rgba(22,42,36,.88);border-color:rgba(255,255,255,.05);box-shadow:0 10px 30px rgba(0,0,0,.35)}
[data-look=salbei] .t.on{background:linear-gradient(180deg,#1f4a3d 0,#16302a 58%);border-color:rgba(155,230,201,.35);box-shadow:0 14px 34px rgba(0,0,0,.35)}
[data-look=salbei] .t.alarm{background:linear-gradient(180deg,#4a2a1f 0,#16302a 58%)}
[data-look=salbei] .sw{background:#2a423b}[data-look=salbei] .sw.on{background:#9be6c9}[data-look=salbei] .sw.on:after{background:#0f2a24}
[data-look=salbei] button.b,[data-look=salbei] a.b,[data-look=salbei] label.b{background:#1f3a32;color:#e4f1eb}
[data-look=salbei] button.b.acc{background:#9be6c9;color:#0f2a24}
[data-look=salbei] button.b.red{background:#4a2a22;color:#ffb4a3}
[data-look=salbei] .bar{background:#22392f}
[data-look=salbei] .fm input,[data-look=salbei] .fm select,[data-look=salbei] .fm textarea,[data-look=salbei] #login input{background:#14271f;border-color:#24403a;color:#e4f1eb}
[data-look=salbei] #toast,[data-look=salbei] #wn{background:#9be6c9;color:#0f2a24}
[data-look=salbei] .tip{background:#14271f;color:#e4f1eb;border-color:#24403a}
[data-look=salbei] .chips span,[data-look=salbei] .dy span,[data-look=salbei] .seg{background:#1a302a}
[data-look=salbei] .chips span.on,[data-look=salbei] .dy span.on,[data-look=salbei] .seg button.on{background:#9be6c9;color:#0f2a24}
[data-look=salbei] .vacb,[data-look=salbei] #off{background:#3a2a20;border-color:#7a4a2a;color:#f6c9a8}
[data-look=salbei] .wxab{background:linear-gradient(135deg,color-mix(in srgb,var(--wc) 22%,#16302a),#16302a)}
[data-look=salbei] .ams i{border-color:rgba(255,255,255,.2)}
[data-look=salbei] #login{color:#e4f1eb}
[data-look=salbei] header img{box-shadow:0 6px 16px rgba(0,0,0,.4)}
}

/* Looks A–D: Farben für Banner, Leiste und Icons */
[data-look=glas]{--hero:linear-gradient(140deg,rgba(79,155,255,.42),rgba(140,90,255,.22));--herochip:rgba(255,255,255,.12);--heroacc:#ffc861;--heroaccfg:#2a1c00;
 --nav:rgba(12,18,46,.72);--navact:#4f9bff;--ibbg:rgba(255,255,255,.1);--ibfg:#c7d3f5;--ibon:linear-gradient(135deg,#ffd37a,#f5a524);--ibonfg:#3a2300;
 --pill:rgba(255,255,255,.14);--pillon:#4f9bff;--seg:#7fb8ff}
[data-look=glas] .hero{border:1px solid rgba(255,255,255,.16);backdrop-filter:blur(22px);-webkit-backdrop-filter:blur(22px)}
[data-look=glas] .sc{background:rgba(255,255,255,.075);border:1px solid rgba(255,255,255,.13);backdrop-filter:blur(22px);-webkit-backdrop-filter:blur(22px)}
[data-look=klar]{--hero:linear-gradient(135deg,#0a6cff,#5e5ce6);--heroacc:#fff;--heroaccfg:#0a5ad6;--herochip:rgba(255,255,255,.18);
 --nav:rgba(249,249,251,.92);--navfg:#8e8e93;--navact:#0a6cff;--navactfg:#fff;--ibbg:#f2f2f7;--ibfg:#8e8e93;--ibon:#ff9f0a;--ibonfg:#fff;
 --pill:#e5e5ea;--pillon:#34c759;--seg:#34c759}
[data-look=klar] #bn{border:1px solid rgba(0,0,0,.06);box-shadow:0 10px 30px rgba(0,0,0,.12)}
[data-look=klar] .sc{background:var(--card);border:0;box-shadow:var(--shadow)}
[data-look=bento]{--hero:#ffd37a;--herofg:#141414;--heromut:rgba(20,20,20,.62);--heroacc:#141414;--heroaccfg:#ffd37a;--herochip:rgba(0,0,0,.1);
 --nav:#232323;--navfg:#8a8a85;--navact:#ffd37a;--navactfg:#141414;--ibbg:#2b2b2b;--ibfg:#f5f5f0;--ibon:rgba(0,0,0,.12);--ibonfg:#141414;
 --pill:#2b2b2b;--pillon:#c6f36b;--seg:#141414}
[data-look=bento] .hero .av b{border-color:rgba(0,0,0,.15)}[data-look=bento] .sc{border:0;background:#1e1e1e}
[data-look=bento] .sc:nth-child(2){background:#a8c7ff;color:#141414}[data-look=bento] .sc:nth-child(2) .sh,[data-look=bento] .sc:nth-child(2) .sf,[data-look=bento] .sc:nth-child(2) small{color:rgba(20,20,20,.65)}
[data-look=bento] .sc:nth-child(2) .bar.seg{background:repeating-linear-gradient(90deg,rgba(0,0,0,.12) 0 6px,transparent 6px 9px)}
[data-look=cockpit]{--hero:linear-gradient(180deg,#0d2129,#08131a);--herofg:#d7e3ea;--heromut:#5d7180;--heroacc:rgba(94,231,255,.1);--heroaccfg:#5ee7ff;
 --herochip:rgba(94,231,255,.06);--nav:#070b10;--navfg:#4a5c69;--navact:rgba(94,231,255,.16);--navactfg:#5ee7ff;--ibbg:#14202a;--ibfg:#5d7180;
 --ibon:rgba(94,231,255,.14);--ibonfg:#5ee7ff;--pill:#14202a;--pillon:#3dff9a;--seg:#5ee7ff}
[data-look=cockpit] .hero{border:1px solid rgba(94,231,255,.35);box-shadow:0 0 24px rgba(94,231,255,.1)}
[data-look=cockpit] .hero .hl{font-family:var(--mono);font-size:22px;letter-spacing:-.02em}
[data-look=cockpit] .hbtn{border:1px solid #5ee7ff;box-shadow:none}
[data-look=cockpit] #bn{border:1px solid #16232d}[data-look=cockpit] .sc{background:linear-gradient(180deg,#0b1218,#080d12);border:1px solid #16232d}
[data-look=cockpit] .sc .sv{font-family:var(--mono)}

/* ---------- Auswahl unter ⚙ → Aussehen ---------- */
.lk{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
.lk .o{border-radius:20px;padding:8px;background:var(--card);border:2px solid transparent;cursor:pointer;transition:transform .15s}
.lk .o:active{transform:scale(.97)}.lk .o.on{border-color:var(--acc)}
.lk .pv2{height:150px;border-radius:14px;overflow:hidden;position:relative;padding:10px;display:flex;flex-direction:column;gap:7px}
.lk .pv2 i{display:block;border-radius:9px}.lk .pv2 .r{display:flex;gap:7px}.lk .pv2 .r i{flex:1;height:44px}
.lk b{display:block;font-size:14px;margin:9px 4px 1px}.lk small{display:block;font-size:12px;color:var(--mut);margin:0 4px 4px;line-height:1.3}
.lk .g{background:radial-gradient(90px 80px at 10% 0%,rgba(79,155,255,.7),transparent 70%),radial-gradient(90px 80px at 100% 100%,rgba(245,165,36,.4),transparent 70%),#070b1f}
.lk .g i{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2)}.lk .g .h{background:linear-gradient(135deg,rgba(79,155,255,.6),rgba(79,155,255,.2))}
.lk .k{background:#f2f2f7}.lk .k i{background:#fff;box-shadow:0 2px 6px rgba(0,0,0,.08)}.lk .k .h{background:#fff;border-left:16px solid #0a6cff}
.lk .b2{background:#121212}.lk .b2 i{background:#2b2b2b}.lk .b2 .h{background:#ffd37a}.lk .b2 .x{background:#c6f36b}.lk .b2 .y{background:#ff9b71}
.lk .sb{background:radial-gradient(90px 80px at 0% 0%,#cfeadf,transparent 70%),radial-gradient(90px 80px at 100% 100%,#fbdcc8,transparent 70%),#edf3f0}.lk .sb i{background:#fff;box-shadow:0 2px 6px rgba(15,42,36,.08)}.lk .sb .h{background:#0f2a24}.lk .sb .m{background:#dff4ec}
.lk .a{background:#f2f2f7}.lk .a i{background:#fff}.lk .a .h{background:linear-gradient(160deg,#3f8ef7,#7cc0fb)}.lk .a .t1{background:#1c1c1e;width:70%}.lk .a .x{background:#7d6df0}.lk .a .y{background:#25346b}
.lk .c{background:#06090d}.lk .c i{background:#0b1218;border:1px solid #16232d}.lk .c .h{border-color:#5ee7ff;box-shadow:0 0 10px rgba(94,231,255,.35)}
""".replace("MONO", MONO)
PHONE_CSS = _wie_klar(PHONE_CSS) + APFEL_CSS

# --------------------------------------------------------------------------- #
# NAS-Oberfläche (nasweb.py)
# --------------------------------------------------------------------------- #
NAS_CSS = """
/* ===== Looks (looks.py) ===== */

[data-look=salbei]{--bg:#edf3f0;--bg2:#f4f8f6;--card:rgba(255,255,255,.9);--card2:#e6eeea;--line:rgba(15,42,36,.07);--fg:#10201c;--mut:#6b7d77;
 --acc:#2f9e7a;--acc2:#f0a273;--ok:#2f9e74;--warn:#d07f22;--bad:#dd5b45;--unk:#a9b7b2;--r:26px}
[data-look=salbei] body{background:#edf3f0}
[data-look=salbei] body:before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;
 background:radial-gradient(640px 520px at -4% -6%,#cfeadf,transparent 70%),radial-gradient(700px 600px at 106% 106%,#fbdcc8,transparent 70%)}
[data-look=salbei] header{background:rgba(237,243,240,.82)}
[data-look=salbei] .card{background:rgba(255,255,255,.9);border:1px solid rgba(255,255,255,.95);box-shadow:0 12px 34px rgba(15,42,36,.08);
 backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
[data-look=salbei] .hero{background:radial-gradient(360px 220px at 95% 0%,rgba(155,230,201,.28),transparent 70%),#0f2a24;color:#f3faf6;border:0;
 box-shadow:0 18px 40px rgba(15,42,36,.22)}
[data-look=salbei] .hero p,[data-look=salbei] .hero .fact{color:rgba(243,250,246,.66)}
[data-look=salbei] .hero .fact{background:rgba(255,255,255,.09);border-radius:999px}[data-look=salbei] .hero .fact b{color:#f3faf6}
[data-look=salbei] .hero .ring{--col:#9be6c9!important;background:conic-gradient(#9be6c9 calc(var(--p)*1%),rgba(255,255,255,.12) 0)}
[data-look=salbei] .hero .ring>div{background:#0f2a24;color:rgba(243,250,246,.66)}[data-look=salbei] .hero .ring b{color:#f3faf6}
[data-look=salbei] .hero h2,[data-look=salbei] .hero h3{color:#f3faf6}
[data-look=salbei] h2{color:#0f2a24;text-transform:none;letter-spacing:-.015em;font-size:20px}
[data-look=salbei] .bar{background:repeating-linear-gradient(90deg,#e3ece8 0 6px,transparent 6px 9px);height:10px;border-radius:3px}
[data-look=salbei] .bar i{background:repeating-linear-gradient(90deg,#3f9d7f 0 6px,transparent 6px 9px)!important;border-radius:3px}
@media (prefers-color-scheme:dark){
[data-look=salbei]{--bg:#0c1916;--bg2:#12231e;--card:rgba(22,42,36,.92);--card2:#1a302a;--line:rgba(255,255,255,.06);--fg:#e4f1eb;--mut:#8ea79e;--acc:#6fd3ad}
[data-look=salbei] body{background:#0c1916}
[data-look=salbei] body:before{background:radial-gradient(640px 520px at -4% -6%,rgba(47,158,122,.18),transparent 70%),radial-gradient(700px 600px at 106% 106%,rgba(240,162,115,.1),transparent 70%)}
[data-look=salbei] header{background:rgba(12,25,22,.86)}
[data-look=salbei] .card{background:rgba(22,42,36,.92);border-color:rgba(255,255,255,.05);box-shadow:0 12px 34px rgba(0,0,0,.35)}
[data-look=salbei] h2{color:#e4f1eb}
[data-look=salbei] .bar{background:repeating-linear-gradient(90deg,#22392f 0 6px,transparent 6px 9px)}
}
[data-look=salbei] .bar.hi i{background:repeating-linear-gradient(90deg,#e0644f 0 6px,transparent 6px 9px)!important}
[data-look=salbei] .sw{background:#d5e0dc}[data-look=salbei] .sw.on{background:#0f2a24}[data-look=salbei] .sw.on:after{background:#9be6c9}
[data-look=salbei] button,[data-look=salbei] .btn{border-radius:999px}
[data-look=salbei] button.pri{background:#0f2a24;color:#f3faf6;box-shadow:0 8px 20px rgba(15,42,36,.25)}
[data-look=salbei] .tag{border-radius:999px}
[data-look=salbei] .tag.role-daten{background:#dff4ec;color:#1f6f55}[data-look=salbei] .tag.role-sicherung{background:#fde6d8;color:#9a4a1c}
[data-look=salbei] .tag.sys{background:#eef3f1}
[data-look=salbei] .note.ok{color:#1d7655}[data-look=salbei] .note.warn{color:#8a5600}[data-look=salbei] .note.bad{color:#b3121b}
[data-look=salbei] .m{background:#f4f8f6}
[data-look=salbei] .fold .fi{background:#dff4ec;color:#0f2a24}
[data-look=salbei] #toast{background:#0f2a24;color:#f3faf6}
[data-look=salbei] .ring{background:conic-gradient(var(--col) calc(var(--p)*1%),#e6eeea 0)}
[data-look=salbei] .ring>div{background:#fff}
[data-look=salbei] .spin{border-color:rgba(15,42,36,.15);border-top-color:#2f9e7a}
[data-look=salbei] .sheet{background:#fff}
@media (hover:hover){[data-look=salbei] .card{transition:transform .22s,box-shadow .22s}[data-look=salbei] .card:hover{transform:translateY(-3px)}}
[data-look=glas]{--bg:#070b1f;--bg2:rgba(255,255,255,.06);--card:rgba(255,255,255,.075);--card2:rgba(255,255,255,.12);--line:rgba(255,255,255,.13);
 --fg:#f2f5ff;--mut:#9ba7ca;--acc:#4f9bff;--acc2:#8a6bff;--ok:#4ade80;--warn:#f5a524;--bad:#ff6b7a;--r:24px}
[data-look=glas] body{background:#070b1f}
[data-look=glas] body:before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;
 background:radial-gradient(620px 520px at 8% -6%,rgba(79,155,255,.45),transparent 70%),
 radial-gradient(560px 480px at 104% 30%,rgba(140,90,255,.3),transparent 70%),radial-gradient(620px 460px at 20% 108%,rgba(245,165,36,.2),transparent 70%)}
[data-look=glas] header{background:rgba(9,13,34,.5)}
[data-look=glas] .card{background:rgba(255,255,255,.075);backdrop-filter:blur(22px) saturate(160%);-webkit-backdrop-filter:blur(22px) saturate(160%);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 12px 34px rgba(0,0,0,.25)}
[data-look=glas] .ring>div{background:#11183a}
[data-look=glas] .sheet{background:#121937}
[data-look=glas] button.pri{background:linear-gradient(135deg,#7fb8ff,#3d84f5);box-shadow:0 8px 22px rgba(61,132,245,.4)}
[data-look=glas] .sw.on{background:linear-gradient(135deg,#6ef0a6,#22c472);box-shadow:0 0 12px rgba(74,222,128,.45)}
[data-look=glas] .bar i{box-shadow:0 0 10px rgba(79,155,255,.6)}

[data-look=klar]{--bg:#f2f2f7;--bg2:#f2f2f7;--card:#ffffff;--card2:#e9e9ef;--line:rgba(0,0,0,.08);--fg:#1c1c1e;--mut:#6e6e73;
 --acc:#0a6cff;--acc2:#5e5ce6;--ok:#1fa45a;--warn:#c77c00;--bad:#e5353f;--unk:#aeaeb2;--r:18px}
@media (prefers-color-scheme:dark){[data-look=klar]{--bg:#000;--bg2:#1c1c1e;--card:#1c1c1e;--card2:#2c2c2e;--line:rgba(255,255,255,.08);
 --fg:#f2f2f7;--mut:#98989f;--acc:#0a84ff;--ok:#30d158;--warn:#ffd60a;--bad:#ff453a}}
[data-look=klar] body{background:var(--bg)}
[data-look=klar] header{background:color-mix(in srgb,var(--bg) 86%,transparent)}
[data-look=klar] .card{background:var(--card);border:0;box-shadow:0 4px 16px rgba(0,0,0,.06)}
[data-look=klar] h2{color:var(--fg);text-transform:none;letter-spacing:-.01em;font-size:20px}
[data-look=klar] .bar,[data-look=klar] .steps i{background:var(--card2)}
[data-look=klar] .sw{background:#d1d1d6}[data-look=klar] .sw.on{background:#34c759}
[data-look=klar] button.pri{background:var(--acc);box-shadow:0 4px 12px rgba(10,108,255,.25)}
[data-look=klar] .lamp{box-shadow:none!important}
[data-look=klar] .tag.role-daten{background:rgba(10,108,255,.12);color:#0a5ad6}[data-look=klar] .tag.role-sicherung{background:rgba(94,92,230,.12);color:#4b49c8}
[data-look=klar] .tag.sys{background:rgba(0,0,0,.06)}
[data-look=klar] .note.ok{color:#14733f}[data-look=klar] .note.warn{color:#8a5600}[data-look=klar] .note.bad{color:#b3121b}
[data-look=klar] .os code{color:#0a5ad6}
[data-look=klar] button.dang{color:var(--bad)}
[data-look=klar] #toast{background:var(--card);color:var(--fg)}
[data-look=klar] .ring{background:conic-gradient(var(--col) calc(var(--p)*1%),var(--card2) 0)}
[data-look=klar] .spin{border-color:rgba(0,0,0,.15);border-top-color:var(--acc)}

[data-look=bento]{--bg:#121212;--bg2:#1a1a1a;--card:#1e1e1e;--card2:#2b2b2b;--line:rgba(255,255,255,.05);--fg:#f5f5f0;--mut:#9a9a95;
 --acc:#ffd37a;--acc2:#ff9b71;--ok:#c6f36b;--warn:#ffb547;--bad:#ff6b5b;--r:26px}
[data-look=bento] body{background:#121212}
[data-look=bento] header{background:rgba(18,18,18,.88)}
[data-look=bento] .card{border:0;background:#1e1e1e}
[data-look=bento] .grid>.card:first-child.hero{background:#ffd37a;color:#141414}
[data-look=bento] .hero{background:#ffd37a;color:#141414}[data-look=bento] .hero p,[data-look=bento] .hero .fact{color:rgba(20,20,20,.7)}
[data-look=bento] .hero .fact{background:rgba(0,0,0,.1)}[data-look=bento] .hero .fact b{color:#141414}
[data-look=bento] .hero .ring>div{background:#ffd37a;color:rgba(20,20,20,.6)}[data-look=bento] .hero .ring b{color:#141414}
[data-look=bento] .hero .ring{--col:#141414!important;background:conic-gradient(#141414 calc(var(--p)*1%),rgba(0,0,0,.14) 0)}
[data-look=bento] h2{color:var(--fg);text-transform:none;letter-spacing:-.02em;font-size:21px;font-weight:800}
[data-look=bento] button.pri{background:#ffd37a;color:#141414;box-shadow:none}
[data-look=bento] .sw.on{background:#c6f36b}[data-look=bento] .sw.on:after{background:#141414}
[data-look=bento] .bar i{background:#ffd37a}[data-look=bento] .tag.role-daten{background:#a8c7ff;color:#141414}
[data-look=bento] .tag.role-sicherung{background:#d9b8ff;color:#141414}
[data-look=bento] .fold .fi{background:#2b2b2b}

[data-look=cockpit]{--bg:#06090d;--bg2:#0a1016;--card:#0b1218;--card2:#14202a;--line:#16232d;--fg:#d7e3ea;--mut:#5d7180;--acc:#5ee7ff;
 --acc2:#3dff9a;--ok:#3dff9a;--warn:#ffb547;--bad:#ff5d6c;--r:12px;--mono:MONO}
[data-look=cockpit] body{background:linear-gradient(rgba(94,231,255,.035) 1px,transparent 1px) 0 0/100% 26px,
 linear-gradient(90deg,rgba(94,231,255,.035) 1px,transparent 1px) 0 0/26px 100%,#06090d}
[data-look=cockpit] header{background:rgba(6,9,13,.88)}
[data-look=cockpit] header h1{font-family:var(--mono);letter-spacing:.12em;text-transform:uppercase;font-size:15px;color:#5ee7ff}
[data-look=cockpit] .card{background:linear-gradient(180deg,#0b1218,#080d12)}
[data-look=cockpit] h2{font-family:var(--mono);color:#5ee7ff;letter-spacing:.2em;font-size:11px}
[data-look=cockpit] .ring b,[data-look=cockpit] .m b,[data-look=cockpit] .fact b,[data-look=cockpit] .kv,[data-look=cockpit] .part .l b{font-family:var(--mono)}
[data-look=cockpit] .ring{filter:drop-shadow(0 0 8px rgba(61,255,154,.35))}
[data-look=cockpit] button,[data-look=cockpit] .btn{background:transparent;border:1px solid #22394a;border-radius:9px;text-transform:uppercase;letter-spacing:.05em;font-size:12.5px}
[data-look=cockpit] button.pri{background:rgba(94,231,255,.08);border-color:#5ee7ff;color:#5ee7ff;box-shadow:0 0 14px rgba(94,231,255,.2)}
[data-look=cockpit] .seg button{border:0}
[data-look=cockpit] .sw{border-radius:6px;background:#1c2a35;border:0}[data-look=cockpit] .sw:after{border-radius:4px}
[data-look=cockpit] .sw.on{background:rgba(61,255,154,.14);box-shadow:inset 0 0 0 1px #3dff9a}[data-look=cockpit] .sw.on:after{background:#3dff9a}
[data-look=cockpit] .bar{height:6px}[data-look=cockpit] .bar i{background:#5ee7ff;box-shadow:0 0 8px #5ee7ff}
[data-look=cockpit] .bar.hi i{background:#ff5d6c;box-shadow:0 0 8px #ff5d6c}
""".replace("MONO", MONO)
NAS_CSS = _wie_klar(NAS_CSS)


def page_attrs(look):
    """→ (Attribut für <html>, Farbe der Statusleiste)."""
    look = valid(look)
    return f' data-look="{look}"', THEME_COLOR[look]


def render(html, user=None):
    """Seite mit dem Look des angemeldeten Nutzers ausliefern (Platzhalter {{LOOK}}, {{THEMECOLOR}})."""
    attr, col = page_attrs((user or {}).get("look"))
    return html.replace("{{LOOK}}", attr).replace("{{THEMECOLOR}}", col)
