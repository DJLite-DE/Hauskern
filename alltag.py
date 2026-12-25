# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
alltag.py – kleine Helfer für jeden Tag:

  ☀️ Morgen-Briefing   zur eingestellten Uhrzeit eine Nachricht mit Wetter, Terminen, Müll, Druck und Warnungen
  🗑️ Müll-Erinnerung   am Vorabend „Morgen: Gelbe Tonne“ – aus jedem Kalender, der Abfuhrtermine enthält
                       (z. B. der Abfuhrkalender der Stadt als iCal-Link unter Kalender)
  👻 Hausgeist         abends eine kurze Tagesgeschichte aus dem Logbuch – sachlich, oder locker erzählt vom
                       lokalen KI-Assistenten (Ollama), wenn der eingeschaltet ist

Die Texte entstehen nur aus Daten, die Hauskern ohnehin hat. Ohne KI geht nichts aus dem Haus.
"""
import datetime as dt
import json
import re
import time
import urllib.error
import urllib.request

DEFAULT = {
    "briefing": {"enabled": False, "time": "06:45", "days": [0, 1, 2, 3, 4, 5, 6], "last": ""},
    "muell": {"enabled": True, "time": "18:00", "words": "", "last": ""},
    "hausgeist": {"enabled": False, "time": "21:30", "last": ""},
    "ki": {"enabled": False, "url": "", "model": "qwen2.5:7b"},
}
# Eindeutige Wörter dürfen überall im Titel stehen, kurze wie „Bio“ oder „Papier“ nur, wenn sonst nichts dabei ist
MUELL_RE = re.compile(r"müll(?!er)|muell(?!er)|abfall|abfuhr|tonnen?\b|altpapier|altglas|glascontainer|gelbe[rn]?\s+s[aä]ck|"
                      r"wertstoff|sperrgut|leichtverpack|\blvp\b|grünschnitt|gruenschnitt|schadstoff(?!arm|frei)", re.I)
MUELL_KURZ = {"bio", "papier", "pappe", "rest", "glas", "gelb", "blau", "grau", "braun", "schwarz"}
MUELL_FUELL = {"und", "u", "leerung", "abholung", "wird", "abgeholt", "heute", "morgen", "sack"}
WOCHENTAG = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]


def cfg_of(app_cfg):
    c = app_cfg.setdefault("alltag", {})
    for k, v in DEFAULT.items():
        sub = c.setdefault(k, {})
        for kk, vv in v.items():
            sub.setdefault(kk, list(vv) if isinstance(vv, list) else vv)
    return c


def due(sub, now=None, key=None):
    """Zur eingestellten Uhrzeit (und bis 3 Std. danach) einmal pro Tag fällig?"""
    now = now or dt.datetime.now()
    if not sub.get("enabled"):
        return False
    try:
        hh, mm = (int(x) for x in str(sub.get("time", "07:00")).split(":"))
    except ValueError:
        return False
    if "days" in sub and now.weekday() not in (sub.get("days") or []):
        return False
    t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    key = key or now.strftime("%Y-%m-%d")
    return t <= now < t + dt.timedelta(hours=3) and sub.get("last") != key


# --------------------------------------------------------------------------- #
# Müll
# --------------------------------------------------------------------------- #
def ist_muell(title, extra_words=""):
    if MUELL_RE.search(title or ""):
        return True
    w = set(re.findall(r"[a-zäöüß]+", (title or "").lower()))
    if w & MUELL_KURZ and w <= MUELL_KURZ | MUELL_FUELL:
        return True
    for w in [x.strip() for x in str(extra_words or "").split(",") if x.strip()]:
        if w.lower() in (title or "").lower():
            return True
    return False


def muell_am(events, tag, extra_words=""):
    """Titel der Abfuhrtermine an einem Tag (dt.date)."""
    out = []
    for e in events or []:
        s = e.get("start")
        if s is None:
            continue
        d = s.date() if hasattr(s, "date") else s
        if d == tag and ist_muell(e.get("title", ""), extra_words):
            t = re.sub(r"\s+", " ", e["title"]).strip()
            if t not in out:
                out.append(t)
    return out


def naechste_abfuhr(events, ab, extra_words="", tage=21):
    for i in range(tage):
        d = ab + dt.timedelta(days=i)
        m = muell_am(events, d, extra_words)
        if m:
            return d, m
    return None, []


# --------------------------------------------------------------------------- #
# Morgen-Briefing
# --------------------------------------------------------------------------- #
def termine_heute(events, heute, extra_words=""):
    out = []
    for e in events or []:
        s, en = e.get("start"), e.get("end")
        if s is None:
            continue
        d0 = s.date() if hasattr(s, "date") else s
        d1 = (en.date() if hasattr(en, "date") else en) if en else d0
        if e.get("allday"):
            hit = d0 <= heute < max(d1, d0 + dt.timedelta(days=1))
        else:
            hit = d0 == heute
        if hit and not ist_muell(e.get("title", ""), extra_words):
            out.append(("ganztägig" if e.get("allday") else s.strftime("%H:%M")) + " " + e.get("title", ""))
    return out


def briefing(info, now=None):
    """info: {"name", "wetter": weather_view(), "events", "drucker": [..], "warnungen": [..], "strom_gestern"}
    → (Titel, Text)"""
    now = now or dt.datetime.now()
    heute = now.date()
    zeilen = []
    w = info.get("wetter")
    if w and w.get("days"):
        d = w["days"][0]
        z = f"{d.get('emoji', '')} {d.get('text', '')}, {round(d['min'])}–{round(d['max'])} °C"
        if d.get("prob"):
            z += f", Regen {d['prob']} %"
        zeilen.append(z)
        if w.get("warn"):
            zeilen.append(f"⚠️ {w['warn']}")
    t = termine_heute(info.get("events"), heute, info.get("muell_words", ""))
    if t:
        zeilen.append("📅 " + (" · ".join(t[:5]) + (f" (+{len(t) - 5})" if len(t) > 5 else "")))
    else:
        zeilen.append("📅 Heute keine Termine")
    m = muell_am(info.get("events"), heute, info.get("muell_words", ""))
    if m:
        zeilen.append("🗑️ Heute: " + ", ".join(m))
    else:
        d, mm = naechste_abfuhr(info.get("events"), heute + dt.timedelta(days=1), info.get("muell_words", ""), 7)
        if d:
            zeilen.append(f"🗑️ {'Morgen' if d == heute + dt.timedelta(days=1) else WOCHENTAG[d.weekday()]}: "
                          + ", ".join(mm))
    for p in info.get("drucker") or []:
        zeilen.append(f"🖨 {p}")
    if info.get("strom_gestern") is not None:
        zeilen.append(f"⚡ Gestern {info['strom_gestern']:.1f} kWh".replace(".", ","))
    for x in (info.get("warnungen") or [])[:4]:
        zeilen.append(f"⚠️ {x}")
    name = (info.get("name") or "").strip()
    titel = f"☀️ Guten Morgen{', ' + name if name else ''}! {WOCHENTAG[now.weekday()]}, {now.strftime('%d.%m.')}"
    return titel, "\n".join(zeilen)


# --------------------------------------------------------------------------- #
# Hausgeist
# --------------------------------------------------------------------------- #
KATEGORIE = {"Anwesenheit": "👣", "Drucker": "🖨", "Gerät": "🔌", "Netzwerk": "🌐", "Kamera": "📷", "Automation": "⚙️",
             "NAS": "💽", "App": "🏠"}


def tagesdaten(events, t0, t1):
    """Logbuch-Zeilen [(ts, kind, name, text)] eines Tages → kompakte Fakten."""
    ev = [e for e in events if t0 <= e[0] < t1]
    ev.sort()
    fakten = []
    kommen = [e for e in ev if e[1] == "Anwesenheit"]
    drucke = [e for e in ev if e[1] == "Drucker" and re.search(r"fertig|abgebrochen|Fehler", e[3] or "", re.I)]
    probleme = [e for e in ev if re.search(r"⚠|Problem|fehlgeschlagen|offline|\bweg\b|Fehler", e[3] or "")
                and e[1] not in ("Anwesenheit",) and e[2] not in ("Diagnose", "Hausgeist", "Morgen-Briefing")]
    for e in kommen[:12]:
        fakten.append(f"{time.strftime('%H:%M', time.localtime(e[0]))} {e[2]} {e[3]}".strip())
    for e in drucke[:6]:
        fakten.append(f"{time.strftime('%H:%M', time.localtime(e[0]))} Druck: {e[3]}")
    for e in probleme[:6]:
        fakten.append(f"{time.strftime('%H:%M', time.localtime(e[0]))} {e[2]}: {e[3]}".strip())
    return {"anzahl": len(ev), "anwesenheit": len(kommen), "drucke": len(drucke), "probleme": len(probleme),
            "fakten": fakten}


def sachlich(td, extra=None):
    teile = []
    if td["anwesenheit"]:
        teile.append(f"{td['anwesenheit']} × kommen/gehen")
    if td["drucke"]:
        teile.append(f"{td['drucke']} Druck{'e' if td['drucke'] != 1 else ''} beendet")
    if td["probleme"]:
        teile.append(f"{td['probleme']} Auffälligkeit{'en' if td['probleme'] != 1 else ''}")
    kopf = ("Heute: " + ", ".join(teile) + ".") if teile else "Ein ruhiger Tag – nichts Besonderes passiert."
    zeilen = [kopf] + [f"• {f}" for f in td["fakten"][:10]]
    for x in extra or []:
        zeilen.append(f"• {x}")
    return "\n".join(zeilen)


def ki_erzaehlen(kcfg, td, extra=None, timeout=60):
    """Lokale KI (Ollama) erzählt den Tag locker nach. None, wenn nicht erreichbar/ausgeschaltet."""
    if not kcfg.get("enabled") or not kcfg.get("url"):
        return None
    fakten = "\n".join(td["fakten"] + list(extra or [])) or "Nichts Besonderes."
    prompt = ("Du bist der freundliche Hausgeist einer Familie. Erzähle in höchstens 5 kurzen, lockeren Sätzen auf "
              "Deutsch, was heute im Haus los war. Erfinde nichts, nutze nur diese Fakten:\n" + fakten)
    body = json.dumps({"model": kcfg.get("model") or "qwen2.5:7b", "prompt": prompt, "stream": False,
                       "options": {"temperature": 0.6, "num_predict": 220}}).encode("utf-8")
    url = str(kcfg["url"]).rstrip("/") + "/api/generate"
    try:
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}),
                     timeout=timeout) as r:
            txt = (json.loads(r.read() or b"{}").get("response") or "").strip()
            return txt or None
    except (urllib.error.URLError, OSError, ValueError):
        return None


def ki_fragen(kcfg, frage, kontext, verlauf=None, timeout=90):
    """Frage an die lokale KI über das Haus. Sie bekommt NUR den mitgegebenen Kontext (keine Schalt-Rechte).
    → (antwort, None) oder (None, fehlertext)."""
    if not kcfg.get("enabled") or not kcfg.get("url"):
        return None, "Die lokale KI ist aus (⚙ → Alltag & Hausgeist)."
    sys_txt = ("Du bist der Hausgeist, ein freundlicher Assistent für ein Zuhause. Antworte kurz (höchstens 4 Sätze), "
               "locker, auf Deutsch, per Du. Nutze NUR die folgenden Fakten über das Haus. Wenn die Antwort dort nicht "
               "steht, sag ehrlich, dass du es nicht weißt. Du kannst nichts schalten oder ändern.\n\nFAKTEN:\n"
               + kontext)
    msgs = [{"role": "system", "content": sys_txt}]
    for m in (verlauf or [])[-6:]:
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            msgs.append({"role": m["role"], "content": m["content"][:1000]})
    msgs.append({"role": "user", "content": str(frage)[:500]})
    body = json.dumps({"model": kcfg.get("model") or "qwen2.5:7b", "messages": msgs, "stream": False,
                       "options": {"temperature": 0.4, "num_predict": 260}}).encode("utf-8")
    url = str(kcfg["url"]).rstrip("/") + "/api/chat"
    try:
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}),
                     timeout=timeout) as r:
            txt = ((json.loads(r.read() or b"{}").get("message") or {}).get("content") or "").strip()
            return (txt, None) if txt else (None, "Die KI hat nichts geantwortet.")
    except (urllib.error.URLError, OSError, ValueError) as e:
        return None, f"Lokale KI nicht erreichbar ({str(e)[:80]})"
