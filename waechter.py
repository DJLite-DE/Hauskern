# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
waechter.py – Dienste-Wächter für den Heimserver.

Prüft alle paar Minuten, ob die Dienste rund um Hauskern laufen:
  • Webdienste (Immich, Paperless, …) über ihre Adresse im Heimnetz
  • Systemdienste (z. B. Samba für die Freigaben) über systemd
  • freien Platz auf allen wichtigen Laufwerken
  • ob die letzte NAS-Sicherung und die Hauskern-Sicherung geklappt haben und nicht zu alt sind
Meldet sich nur, wenn sich etwas ändert (ausgefallen / wieder da) – nicht dauernd.
Nur Standardbibliothek; braucht KEINE Admin-Rechte.
"""
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request

# Bekannte Dienste – werden automatisch geprüft, sobald sie einmal geantwortet haben
BEKANNT = [
    {"id": "immich", "name": "Immich (Fotos)", "url": "http://127.0.0.1:2283/api/server/ping", "icon": "📷"},
    {"id": "paperless", "name": "Paperless (Dokumente)", "url": "http://127.0.0.1:8000/accounts/login/", "icon": "🧾"},
]
SYSTEMD = [{"id": "smbd", "name": "Freigaben im Heimnetz (Samba)", "unit": "smbd", "icon": "🗂"}]
FEHLER_BIS_MELDUNG = 2          # erst nach zwei Fehlschlägen hintereinander melden (Neustarts überbrücken)
SICHERUNG_MAX_ALTER = 36 * 3600


def http_ok(url, timeout=4):
    """Antwortet der Dienst überhaupt? (Jede HTTP-Antwort < 500 zählt – auch eine Anmeldeseite.)"""
    try:
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(urllib.request.Request(url, headers={"User-Agent": "Hauskern-Waechter"}), timeout=timeout) as r:
            return r.status < 500, f"HTTP {r.status}"
    except urllib.error.HTTPError as e:
        return e.code < 500, f"HTTP {e.code}"
    except (urllib.error.URLError, OSError) as e:
        return False, str(getattr(e, "reason", e))[:80]


def systemd_active(unit):
    if not shutil.which("systemctl"):
        return None, "kein systemd"
    try:
        r = subprocess.run(["systemctl", "is-active", unit], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)
    st = r.stdout.strip()
    if st not in ("active", "inactive", "failed", "activating", "deactivating", "reloading"):
        return None, st or "unbekannt"   # kein laufendes systemd (z. B. Container) → nicht prüfen
    return st == "active", {"active": "läuft", "inactive": "gestoppt", "failed": "abgestürzt"}.get(st, st)


def helfer_veraltet(hier=os.path.dirname(os.path.abspath(__file__)), dort="/usr/local/lib/hauskern"):
    """Updates ersetzen die Skripte mit Admin-Rechten absichtlich nicht – aber Hauskern merkt, wenn sie alt sind."""
    for n in ("nas_helfer.py", "ssd-check.sh"):
        try:
            with open(os.path.join(hier, n), "rb") as a, open(os.path.join(dort, n), "rb") as b:
                if a.read() != b.read():
                    return True
        except OSError:
            continue  # gar nicht installiert (z. B. am PC)
    return False


def platz(path):
    try:
        u = shutil.disk_usage(path)
    except OSError:
        return None
    return {"free": u.free, "total": u.total, "pct": round((u.total - u.free) / u.total * 100) if u.total else 0}


def laufwerke(app):
    """Welche Laufwerke sind wichtig? System, Hauskern-Daten, Sicherungsziel, NAS-Platten."""
    out = [("System", "/")]
    try:
        out.append(("Hauskern-Daten", app.data_dir))
    except AttributeError:
        pass
    try:
        b = app.backup_cfg()
        for k in ("dir", "extra_dir", "path"):
            if b.get(k) and os.path.isabs(str(b[k])):
                out.append(("Sicherungsziel", b[k]))
    except Exception:  # noqa: BLE001
        pass
    if os.path.ismount("/mnt/intenso"):
        out.append(("Intenso-SSD", "/mnt/intenso"))
    try:
        nas = app.nas
        for role, label in (("daten", "Datenplatte"), ("sicherung", "Sicherungsplatte")):
            if nas.mounted(role):
                out.append((label, nas.mount_of(role)))
    except Exception:  # noqa: BLE001
        pass
    seen, res = set(), []
    for name, p in out:
        try:
            dev = os.stat(p).st_dev
        except OSError:
            continue
        if dev in seen:
            continue
        seen.add(dev)
        res.append((name, p))
    return res


def pruefen(app, cfg):
    """Ein Durchlauf. cfg = app.cfg["waechter"] (wird ergänzt). Gibt Liste von Ergebnissen zurück."""
    res = []
    bekannt = cfg.setdefault("bekannt", [])     # Dienste, die schon einmal geantwortet haben
    eigene = cfg.get("eigene") or []           # selbst eingetragene: [{"name","url"}]
    for d in BEKANNT + [dict(x, id="eigen:" + x.get("name", "")) for x in eigene]:
        ok, info = http_ok(d["url"])
        if ok and d["id"] not in bekannt:
            bekannt.append(d["id"])
        if d["id"] in bekannt or d["id"].startswith("eigen:"):
            res.append({"id": d["id"], "name": d["name"], "icon": d.get("icon", "🔌"), "ok": ok, "info": info})
    try:
        nas_aktiv = bool(app.nas.cfg.get("data"))
    except Exception:  # noqa: BLE001
        nas_aktiv = False
    for d in SYSTEMD:
        if d["id"] == "smbd" and not nas_aktiv:
            continue  # ohne eingerichtetes NAS gibt es keine Freigaben
        ok, info = systemd_active(d["unit"])
        if ok is None:
            continue
        res.append({"id": d["id"], "name": d["name"], "icon": d["icon"], "ok": ok, "info": info})
    if helfer_veraltet():
        res.append({"id": "helfer", "name": "Server-Helfer", "icon": "🧰", "ok": False,
                    "info": "veraltet – einmal am Heimserver ausführen: bash /opt/hauskern/helfer-aktualisieren.sh"})
    for name, p in laufwerke(app):
        u = platz(p)
        if not u:
            continue
        gb = u["free"] / 1e9
        ok = not (u["pct"] >= 95 or gb < 2)
        res.append({"id": "platz:" + p, "name": f"Platz: {name}", "icon": "💾", "ok": ok,
                    "info": f"{gb:.0f} GB frei ({100 - u['pct']} %)".replace(".", ","), "warn": u["pct"] >= 90})
    now = time.time()
    try:
        last = (app.nas.cfg.get("mirror") or {}).get("last") or {}
        if app.nas.cfg.get("backup") and app.nas.cfg.get("mirror", {}).get("enabled"):
            alt = now - (last.get("ts") or 0)
            ok = not last.get("ts") or (bool(last.get("ok")) and alt < SICHERUNG_MAX_ALTER)
            res.append({"id": "nas-sicherung", "name": "NAS-Sicherung", "icon": "🛟", "ok": ok,
                        "info": ("noch nie gelaufen" if not last.get("ts") else
                                 ("ok" if last.get("ok") else "fehlgeschlagen") + f", vor {int(alt / 3600)} Std.")})
    except Exception:  # noqa: BLE001
        pass
    try:
        b = app.backup_cfg()
        if b.get("enabled", True) and b.get("last"):
            alt = now - b["last"]
            ok = b.get("last_ok", True) and alt < SICHERUNG_MAX_ALTER
            res.append({"id": "hk-sicherung", "name": "Hauskern-Sicherung", "icon": "💾", "ok": ok,
                        "info": ("ok" if b.get("last_ok", True) else "fehlgeschlagen") + f", vor {int(alt / 3600)} Std."})
    except Exception:  # noqa: BLE001
        pass
    return res


def auswerten(res, zustand, now=None):
    """Welche Meldungen sind fällig? zustand = {id: {"fails": n, "down": bool, "since": ts}} (wird aktualisiert).
    Gibt [(art, eintrag, dauer_s)] zurück, art = "aus" | "wieder"."""
    now = now or time.time()
    out = []
    for r in res:
        z = zustand.setdefault(r["id"], {"fails": 0, "down": False, "since": None})
        if r["ok"]:
            if z["down"]:
                out.append(("wieder", r, now - (z["since"] or now)))
            z.update(fails=0, down=False, since=None)
        else:
            z["fails"] += 1
            if z["since"] is None:
                z["since"] = now
            if not z["down"] and z["fails"] >= FEHLER_BIS_MELDUNG:
                z["down"] = True
                out.append(("aus", r, now - z["since"]))
    return out
