# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Die Hauskern-Autoren
"""Abgleich der Einstellungen zwischen PC, Heimserver und Handy (ab 8.24.0).

Die Listen haben einen eigenen, feineren Abgleich (lists.py). Alles andere, was man am Handy oder am PC ändert
(Kalender, Personen, Filament-Lager, Räume, Kachel-Namen, Urlaubsmodus …), wird hier pro Bereich abgeglichen:
Jeder Bereich trägt einen Zeitstempel („_mod“) der letzten Änderung, die jüngere Fassung gewinnt.
Bereiche, die es nur auf einer Seite gibt (z. B. Plattenpfade), gehören nicht dazu.
"""
import copy
import json
import time

# Nur Daten, die allen Geräten gleich gehören. Zugangsdaten, Pfade, Drucker/Kameras und Handy-Nutzer
# bleiben bewusst draußen („Einstellungen senden“ ist dafür der ausdrückliche Weg).
KEYS = ("calendars", "persons", "spools", "filaments", "filament_low", "ams_low_pct", "print_cost",
        "rooms", "tile_room", "tile_names", "hidden_tiles", "devices", "wol", "vacation", "weather")


def _clean(v):
    """Laufzeitwerte (Schlüssel mit „_“ vorn) zählen nicht als Änderung."""
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items() if not str(k).startswith("_")}
    if isinstance(v, list):
        return [_clean(x) for x in v]
    return v


def fingerprint(v):
    try:
        return json.dumps(_clean(v), sort_keys=True, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return repr(v)


class Cache:
    """Merkt sich, wie jeder Bereich beim letzten Speichern aussah – so erkennt save(), was sich geändert hat."""

    def __init__(self, cfg):
        self.fp = {k: fingerprint(cfg.get(k)) for k in KEYS}

    def stamp(self, cfg, now=None):
        """Vor dem Speichern aufrufen: geänderte Bereiche bekommen die aktuelle Zeit. → Liste geänderter Bereiche"""
        now = now or time.time()
        mod = cfg.setdefault("_mod", {})
        changed = []
        for k in KEYS:
            f = fingerprint(cfg.get(k))
            if f != self.fp.get(k):
                self.fp[k] = f
                mod[k] = now
                changed.append(k)
        return changed

    def accept(self, cfg, key):
        """Nach dem Übernehmen von der Gegenseite: nicht als eigene Änderung werten."""
        self.fp[key] = fingerprint(cfg.get(key))


def snapshot(cfg):
    mod = cfg.get("_mod") or {}
    return {k: {"v": copy.deepcopy(cfg.get(k)), "mod": float(mod.get(k) or 0)} for k in KEYS if k in cfg or mod.get(k)}


def merge_into(cfg, incoming, cache=None):
    """Fremden Stand einmischen. Jüngerer Bereich gewinnt, Gleichstand ändert nichts (und nie ohne Zeitstempel).
    → (Liste übernommener Bereiche, Stand, den die Gegenseite braucht)"""
    taken, reply = [], {}
    if not isinstance(incoming, dict):
        return taken, snapshot(cfg)
    mod = cfg.setdefault("_mod", {})
    for k in KEYS:
        inc = incoming.get(k)
        if not isinstance(inc, dict) or "v" not in inc:
            continue
        try:
            their = float(inc.get("mod") or 0)
        except (TypeError, ValueError):
            continue
        mine = float(mod.get(k) or 0)
        if their > mine + 1e-6:
            cfg[k] = copy.deepcopy(inc["v"])
            mod[k] = their
            if cache is not None:
                cache.accept(cfg, k)
            taken.append(k)
    reply = snapshot(cfg)
    return taken, reply


def newer_than(mine_cfg, theirs):
    """Bereiche, bei denen die Gegenseite schon einen jüngeren Stand hat (für den Rückweg)."""
    mod = mine_cfg.get("_mod") or {}
    out = {}
    for k, inc in (theirs or {}).items():
        if k in KEYS and isinstance(inc, dict) and float(inc.get("mod") or 0) > float(mod.get(k) or 0) + 1e-6:
            out[k] = inc
    return out
