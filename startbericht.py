# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
startbericht.py – Start-Bericht: prüft nach dem Hochfahren des Heimservers, ob alles wieder läuft.

  • Gab es einen Stromausfall? Hauskern notiert jede Minute „ich lebe“. Beim ordentlichen Herunterfahren schreibt ein
    kleiner Beobachter zusätzlich einen Abschiedsgruß. Fehlt er, war der Strom weg (oder der Rechner ist abgestürzt).
  • Ein eigener Prozess ist dafür nötig, weil beim Herunterfahren Hauskern und sein unsichtbarer Bildschirm (Xvfb)
    gleichzeitig beendet werden – Hauskern selbst kommt oft nicht mehr zum Schreiben.
  • Der Bericht kommt nur nach echtem Hochfahren (neue Boot-Kennung), nicht nach Updates oder Neustarts von Hauskern.
Nur Standardbibliothek; braucht KEINE Admin-Rechte. Nur Linux (Heimserver).
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time

DATEI, GRUSS = "startbericht.json", "startbericht.aus"
ERSTE_S, WIEDER_S, SPAETESTENS_S = 180, 60, 600   # erste Prüfung, Wiederholung bei Problemen, spätestens melden
FRIST_S = 40                                      # so lange darf eine Prüfgruppe dauern (hängende Platte!)
MODI = [("immer", "nach jedem Hochfahren"), ("probleme", "nur wenn etwas nicht stimmt"), ("aus", "nie")]

_WAECHTER = """
import os, signal, sys, time
def gruss(*_):
    p = sys.argv[1]
    try:
        with open(p + ".tmp", "w") as f:
            f.write(str(int(time.time()))); f.flush(); os.fsync(f.fileno())
        os.replace(p + ".tmp", p)
    finally:
        os._exit(0)
signal.signal(signal.SIGTERM, gruss)
signal.signal(signal.SIGINT, signal.SIG_IGN)
print("bereit", flush=True)
sys.stdin.read()   # endet, wenn Hauskern endet
time.sleep(3)      # beim Herunterfahren kommt das Signal evtl. erst einen Moment spaeter
"""


# --------------------------------------------------------------------------- #
# Merken: läuft Hauskern noch, wurde ordentlich heruntergefahren?
# --------------------------------------------------------------------------- #
def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id") as f:
            return f.read().strip()
    except OSError:
        return ""


def uptime():
    try:
        with open("/proc/uptime") as f:
            return float(f.read().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def lesen(ordner):
    try:
        with open(os.path.join(ordner, DATEI), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def schreiben(ordner, d):
    p = os.path.join(ordner, DATEI)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(p + ".tmp", p)


def _gruss_holen(ordner):
    p = os.path.join(ordner, GRUSS)
    try:
        with open(p) as f:
            ts = int(f.read().strip())
    except (OSError, ValueError):
        ts = None
    try:
        os.remove(p)
    except OSError:
        pass
    return ts


def beginnen(ordner, boot=None, now=None):
    """Beim Start von Hauskern. Gibt den Merkzettel zurück; steht darin „offen“, ist ein Bericht fällig."""
    boot, now = boot or boot_id(), now or time.time()
    d, gruss = lesen(ordner), _gruss_holen(ordner)
    if d.get("boot") and boot and d["boot"] != boot:
        d["offen"] = {"sauber": bool(gruss), "zuletzt": gruss or d.get("lebt")}
    d.update(boot=boot, lebt=int(now))
    schreiben(ordner, d)
    return d


def beobachter(ordner):
    """Startet den kleinen Prozess, der beim Herunterfahren den Abschiedsgruß schreibt."""
    p = subprocess.Popen([sys.executable, "-I", "-S", "-c", _WAECHTER, os.path.join(ordner, GRUSS)],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p


# --------------------------------------------------------------------------- #
# Prüfungen – jede liefert (stufe, name, text), stufe = "ok" | "problem" | "info"
# --------------------------------------------------------------------------- #
def fstab(text=None):
    """[(Pfad, Dateisystem)] aller Laufwerke, die beim Hochfahren eingebunden sein sollten."""
    if text is None:
        try:
            with open("/etc/fstab", encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            return []
    out = []
    for ln in text.splitlines():
        t = ln.split()
        if len(t) < 4 or t[0].startswith("#") or not t[1].startswith("/") or t[2] == "swap":
            continue
        if "noauto" in t[3].split(","):
            continue
        out.append((t[1].replace("\\040", " ").rstrip("/") or "/", t[2]))
    return out


def schreibtest(ordner):
    """'' = beschreibbar, sonst der Grund."""
    try:
        if os.statvfs(ordner).f_flag & getattr(os, "ST_RDONLY", 1):
            return "nur lesbar"
        p = os.path.join(ordner, ".hauskern-starttest")
        with open(p, "w") as f:
            f.write("ok")
            f.flush()
            os.fsync(f.fileno())
        os.remove(p)
        return ""
    except OSError as e:
        return "nur lesbar" if e.errno == 30 else f"nicht beschreibbar ({e.strerror or e})"


def _ntfs_tipp(fs):
    return " Tipp: Server herunterfahren, Platte an einen Windows-PC hängen und dort prüfen lassen." \
        if str(fs).startswith("ntfs") else ""


def platten(app, tab=None):
    import nas as N
    tab = dict(fstab() if tab is None else tab)
    ziele = {}                         # Pfad → (Name, Ordner für den Schreibtest)
    c = app.nas.cfg
    for rolle, feld, name, unter in (("daten", "data", "Datenplatte", N.NAS_DIR),
                                     ("sicherung", "backup", "Sicherungsplatte", N.BACKUP_DIR)):
        m = app.nas.mount_of(rolle) if c.get(feld) else ""
        if m:
            ziele[m.rstrip("/")] = (name, os.path.join(m, unter), (c.get(feld) or {}).get("fs", ""))
    b = app.backup_cfg()
    for k in ("dir", "extra_dir", "path"):
        z = str(b.get(k) or "")
        if os.path.isabs(z):
            heim = max((m for m in tab if m != "/" and (z + "/").startswith(m + "/")), key=len, default="")
            if heim and heim not in ziele:
                ziele[heim] = (f"Sicherungsziel {os.path.basename(heim)}", z, tab[heim])
    for m, fs in tab.items():
        if m not in ziele and m.split("/")[1] in ("mnt", "media", "srv"):
            ziele[m] = (f"Laufwerk {os.path.basename(m)}", "", fs)
    out = []
    for m, (name, ordner, fs) in ziele.items():
        fs = tab.get(m) or fs
        if not (os.path.ismount(m) or (m not in tab and os.path.isdir(m))):
            out.append(("problem", name, "nicht eingebunden – angeschlossen und eingeschaltet?" + _ntfs_tipp(fs)))
            continue
        grund = ""
        if ordner:
            grund = schreibtest(ordner if os.path.isdir(ordner) else m)
        elif os.statvfs(m).f_flag & getattr(os, "ST_RDONLY", 1) and fs not in ("iso9660", "udf", "squashfs"):
            grund = "nur lesbar"
        out.append(("problem", name, grund + "." + _ntfs_tipp(fs)) if grund else ("ok", name, ""))
    return out


def dienste(app):
    import waechter as W
    out, platz_ok = [], True
    roh = app._start_dienste = W.pruefen(app, app.cfg.setdefault("waechter", {}))
    for r in roh:
        name = r["name"].split(" (")[0]
        if r["ok"]:
            if r["id"].startswith("platz:"):
                continue
            out.append(("ok", name, ""))
        elif r["id"].endswith("-sicherung") and r["info"].startswith("ok"):
            out.append(("info", name, f"zuletzt {r['info'][4:]} – wird in der nächsten Nacht nachgeholt"))
        elif r["id"].startswith("platz:"):
            platz_ok = False
            out.append(("problem", name, "nur noch " + r["info"]))
        else:
            out.append(("problem", name, r["info"]))
    if platz_ok:
        out.append(("ok", "Speicherplatz", ""))
    return out


def tailscale():
    """Zugang von unterwegs – nur, wenn Tailscale installiert ist."""
    if not shutil.which("tailscale"):
        return []
    try:
        r = subprocess.run(["tailscale", "status", "--json"], capture_output=True, text=True, timeout=10)
        st = json.loads(r.stdout or "{}").get("BackendState", "")
    except (OSError, ValueError, subprocess.SubprocessError):
        st = ""
    if st == "Running" or (not st and os.path.isdir("/sys/class/net/tailscale0")):
        return [("ok", "Tailscale", "")]
    return [("problem", "Tailscale", "nicht verbunden – Zugang von unterwegs geht gerade nicht")]


def datenbank(pfad):
    import sqlite3
    if not pfad or not os.path.exists(pfad):
        return []
    try:
        con = sqlite3.connect(pfad, timeout=10)
        try:
            ok = con.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok"
        finally:
            con.close()
    except sqlite3.Error as e:
        if "locked" in str(e) or "busy" in str(e):
            return []   # gerade beschäftigt ist kein Schaden
        ok = False
    return [("ok", "Verlauf", "")] if ok else [("problem", "Verlauf", "Datenbank beschädigt – bitte ⚙ → Diagnose ansehen")]


def netz(s):
    """s = Momentaufnahme aus dem Haupt-Thread (siehe App._start_lage)."""
    from diagnose import port_open
    out = []
    if s.get("router"):
        if not s.get("router_da"):
            out.append(("problem", s["router"], "nicht erreichbar"))
        else:
            out.append(("ok", s["router"], ""))
            if s.get("internet") is not None:
                out.append(("ok", "Internet", "") if s["internet"] else ("problem", "Internet", "keine Verbindung"))
    cams = [c for c in s.get("kameras", []) if c.get("host")]
    weg = [c["name"] for c in cams if not port_open(c["host"], c["port"])[0]]
    if weg:
        out.append(("problem", "Kamera" if len(weg) == 1 else "Kameras", ", ".join(weg) + " nicht erreichbar"))
    if len(cams) > len(weg):
        n = len(cams) - len(weg)
        out.append(("ok", f"{n} Kamera{'s' if n > 1 else ''}", ""))
    for d in s.get("drucker", []):
        out.append(("ok", d["name"], "") if d["da"] else ("info", d["name"], "nicht verbunden (ausgeschaltet?)"))
    return out


def pruefen(app, lage, frist=FRIST_S):
    """Alle Gruppen gleichzeitig; eine hängende Platte darf den Bericht nicht verhindern."""
    gruppen = [("Festplatten", lambda: platten(app)), ("Dienste", lambda: dienste(app)), ("Tailscale", tailscale),
               ("Verlauf", lambda: datenbank(lage.get("db"))), ("Netzwerk", lambda: netz(lage))]
    erg, threads = {}, []

    def lauf(name, fn):
        try:
            erg[name] = fn()
        except Exception as e:  # noqa: BLE001
            import logging
            logging.getLogger("fm").exception("Start-Bericht: %s", name)
            erg[name] = [("problem", name, f"Prüfung fehlgeschlagen ({type(e).__name__})")]
    for name, fn in gruppen:
        t = threading.Thread(target=lauf, args=(name, fn), daemon=True, name="Start-Bericht " + name)
        t.start()
        threads.append(t)
    ende = time.time() + frist
    for t in threads:
        t.join(max(0, ende - time.time()))
    out = []
    for name, _fn in gruppen:
        out += erg.get(name, [("problem", name, "antwortet nicht")])
    if not lage.get("web"):
        out.append(("problem", "Handy-Oberfläche", "läuft nicht"))
    return out


# --------------------------------------------------------------------------- #
# Text
# --------------------------------------------------------------------------- #
def dauer(s):
    m = int(s // 60)
    if m < 1:
        return "unter 1 Min."
    if m < 120:
        return f"{m} Min."
    if m < 48 * 60:
        return f"{m // 60} Std." + (f" {m % 60} Min." if m % 60 else "")
    return f"{m // 1440} Tage"


def grund(offen, now=None, up=None):
    """Zeile 1: Was ist passiert und wie lange war der Server weg?"""
    now = now or time.time()
    up = uptime() if up is None else up
    hoch = now - (up or 0)
    weg = offen.get("zuletzt")
    was = "Ordentlich heruntergefahren" if offen.get("sauber") else "Stromausfall oder Absturz (nicht heruntergefahren)"
    t = lambda x: time.strftime("%H:%M" if time.localtime(x)[:3] == time.localtime(now)[:3] else "%d.%m. %H:%M",  # noqa: E731
                                time.localtime(x))
    if weg and weg <= hoch + 90:
        return f"{was}. Aus ab {t(weg)} Uhr ({dauer(max(0, hoch - weg))}), wieder da um {t(hoch)} Uhr."
    return f"{was}. Hochgefahren um {t(hoch)} Uhr."


def bericht(offen, res, now=None, up=None):
    """→ (Titel, Text, Problem?)"""
    prob = [r for r in res if r[0] == "problem"]
    zeilen = [grund(offen, now, up)] if offen else []
    zeilen += [f"⚠️ {n}: {t}" for _, n, t in prob]
    gut = list(dict.fromkeys(n for a, n, _ in res if a == "ok"))
    if gut:
        zeilen.append("✅ " + " · ".join(gut))
    zeilen += [f"ℹ️ {n}: {t}" for a, n, t in res if a == "info"]
    if prob:
        titel = f"🟡 Heimserver ist wieder da – {len(prob)} Punkt{'e' if len(prob) > 1 else ''} ansehen"
    else:
        titel = "🟢 Heimserver ist wieder da – alles läuft"
    return titel, "\n".join(zeilen), bool(prob)
