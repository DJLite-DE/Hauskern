# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
startschutz.py – zurück auf die vorige Version, wenn ein Update nicht startet (ab 8.26.0).

Der Updater merkt sich vor dem Einspielen in <Datenordner>/updates/probe.json, was vorher lief. Hauskern zählt danach
jeden Start; läuft es eine Minute lang, ist das Update bestanden. Scheitern MAX_STARTS Starts hintereinander, spielt
der nächste Start die Sicherung ein und sperrt die kaputte Version (sonst schickt der PC sie dem Heimserver gleich
wieder). Benutzt absichtlich nur Python-Bordmittel und keine anderen Hauskern-Module – die könnten ja kaputt sein.
"""
import json
import os
import shutil
import sys
import time
import zipfile

MAX_STARTS = 3
OK_NACH_S = 60
PROBE, ZURUECK, GESPERRT = "probe.json", "zurueck.json", "gesperrt.json"


def ordner():
    """<Datenordner>/updates – gleiche Regeln wie _data_dir() in Hauskern.pyw, legt aber nichts an."""
    base = os.environ.get("HAUSKERN_DATA")
    if not base:
        if os.name == "nt":
            base = os.environ.get("APPDATA") or os.path.expanduser("~")
        else:
            base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
        base = os.path.join(base, "Hauskern")
    return os.path.join(base, "updates")


def _lesen(p, sonst=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return sonst


def _schreiben(p, daten):
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def _weg(p):
    try:
        os.remove(p)
    except OSError:
        pass


def vormerken(d, version, vorher, sicherung):
    """Vom Updater, kurz bevor die Dateien ersetzt werden."""
    _schreiben(os.path.join(d, PROBE), {"version": version, "vorher": vorher, "sicherung": sicherung, "starts": 0,
                                        "ts": int(time.time())})


def bestanden(d=None):
    """Hauskern läuft (oder wurde ordentlich beendet) → Update ist in Ordnung."""
    _weg(os.path.join(d or ordner(), PROBE))


def zaehlt_nicht(d=None):
    """Zweiter Start, während Hauskern schon läuft – das ist kein Fehlstart."""
    p = os.path.join(d or ordner(), PROBE)
    m = _lesen(p)
    if isinstance(m, dict) and m.get("starts"):
        m["starts"] -= 1
        _schreiben(p, m)


def gesperrt(d, version):
    return version in (_lesen(os.path.join(d, GESPERRT), []) or [])


def meldung(d=None):
    """Einmalig nach dem Zurückgehen: {"kaputt", "jetzt"} oder None."""
    p = os.path.join(d or ordner(), ZURUECK)
    m = _lesen(p)
    _weg(p)
    return m if isinstance(m, dict) else None


def einspielen(sicherung, app_dir):
    """Eigene Sicherung zurückspielen. Erst alles lesen, dann ersetzen."""
    with zipfile.ZipFile(sicherung) as z:
        neu = {}
        for n in z.namelist():
            rel = n[len("Hauskern/"):] if n.startswith("Hauskern/") else ""
            teile = rel.split("/")
            if not rel or rel.endswith("/") or ".." in teile or "\\" in rel or ":" in rel or rel.startswith("/"):
                continue
            neu[rel] = z.read(n)
    if "Hauskern.pyw" not in neu:
        raise ValueError("keine Hauskern-Sicherung")
    for rel, daten in neu.items():
        ziel = os.path.join(app_dir, *rel.split("/"))
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        with open(ziel + ".neu", "wb") as f:
            f.write(daten)
        if os.path.exists(ziel):
            shutil.copymode(ziel, ziel + ".neu")
        os.replace(ziel + ".neu", ziel)
    shutil.rmtree(os.path.join(app_dir, "__pycache__"), ignore_errors=True)


def start(app_dir, d=None):
    """Ganz am Anfang von Hauskern.pyw. True = vorige Version ist zurück, bitte neu starten."""
    d = d or ordner()
    p = os.path.join(d, PROBE)
    m = _lesen(p)
    if not isinstance(m, dict):
        return False
    if int(m.get("starts") or 0) < MAX_STARTS:
        m["starts"] = int(m.get("starts") or 0) + 1
        _schreiben(p, m)
        return False
    _weg(p)  # egal wie es ausgeht: nur ein Versuch
    try:
        einspielen(m["sicherung"], app_dir)
    except Exception as e:  # noqa: BLE001 – dann eben mit der neuen Version weiterversuchen
        print(f"Hauskern: Zurück zur vorigen Version ging nicht: {e}", file=sys.stderr)
        return False
    lst = _lesen(os.path.join(d, GESPERRT), []) or []
    if m.get("version") not in lst:
        _schreiben(os.path.join(d, GESPERRT), (lst + [m.get("version")])[-10:])
    _schreiben(os.path.join(d, ZURUECK), {"kaputt": m.get("version"), "jetzt": m.get("vorher")})
    print(f"Hauskern: Version {m.get('version')} startet nicht – zurück auf {m.get('vorher')}", file=sys.stderr)
    return True
