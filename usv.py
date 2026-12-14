# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
usv.py – Notstrom (USV) am Heimserver beobachten.

Die eigentliche Arbeit macht NUT („Network UPS Tools“, eingerichtet mit usv-einrichten.sh): es redet per USB
mit der USV und fährt den Server bei fast leerem Akku sauber herunter. Hauskern liest nur mit
(`upsc`, ohne Admin-Rechte) und meldet sich: Stromausfall, Strom wieder da, Akku schwach.
"""
import shutil
import subprocess

STATUS_TEXT = {"OL": "Netzstrom", "OB": "läuft auf Akku", "LB": "Akku fast leer", "CHRG": "lädt",
               "RB": "Akku tauschen", "DISCHRG": "entlädt", "BYPASS": "Bypass", "OFF": "aus", "OVER": "überlastet"}


def available():
    return bool(shutil.which("upsc"))


def parse(text):
    vals = {}
    for ln in (text or "").splitlines():
        k, sep, v = ln.partition(":")
        if sep:
            vals[k.strip()] = v.strip()
    st = vals.get("ups.status", "").split()

    def num(k):
        try:
            return float(vals[k])
        except (KeyError, ValueError):
            return None
    return {"status": st, "on_battery": "OB" in st, "low": "LB" in st, "replace": "RB" in st,
            "charge": num("battery.charge"), "runtime_s": num("battery.runtime"), "load": num("ups.load"),
            "model": vals.get("device.model") or vals.get("ups.model") or "",
            "text": " · ".join(STATUS_TEXT.get(s, s) for s in st) or "unbekannt"}


def read(name="ups@localhost", timeout=6):
    """→ dict oder None (keine USV eingerichtet / nicht erreichbar)."""
    if not available():
        return None
    try:
        r = subprocess.run(["upsc", name], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0 or "ups.status" not in r.stdout:
        return None
    return parse(r.stdout)


def fmt_runtime(s):
    if not s:
        return ""
    m = int(s // 60)
    return f"ca. {m} Min." if m else f"{int(s)} Sek."
