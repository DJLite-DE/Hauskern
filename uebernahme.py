# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
uebernahme.py – „Einstellungen an den Heimserver senden“: PC-Stand übernehmen, ohne Server-Eigenes zu verlieren (8.26.2).

Der PC kennt nicht alles, was am Heimserver oder am Handy eingerichtet wurde. Darum gilt:
  * Was der PC gar nicht kennt, bleibt, wie es am Server ist.
  * Server-Dienste (Kopie außer Haus, Paperless, Alltag, Dienste-Wächter …) gehören immer dem Server.
  * Steht ein Bereich am PC noch auf Standard, am Server aber nicht, gewinnt der Server.
  * Listen (Automationen, Kameras …) werden zusammengeführt: Nur am Server Angelegtes bleibt. Gelöscht wird ein
    Eintrag nur, wenn der PC ihn früher selbst geschickt hat und er dort inzwischen entfernt wurde („_gesendet“).
  * Fehlt dem PC ein Passwort, bleibt das vom Server.
"""
import copy

import abgleich as AB

SERVER_EIGEN = ("aussenkopie", "paperless", "alltag", "waechter")
LISTEN = {"automations": "id", "cameras": "id", "printers": "serial", "integrations": "id", "boxes": "id",
          "appliances": "id", "ping_targets": "host", "calendars": "id"}
GEHEIM = {"cameras": ("pw", "pw_plain"), "printers": ("code", "code_plain"), "integrations": ("pw", "key"),
          "boxes": ("pw", "pw_plain"), "calendars": ("pw", "pw_plain")}
NUR_PC = ("satellite", "pi_host", "pi_port", "tray", "tray_hint_shown", "seen_version", "_gesendet")
ZUGANG = ("web_pin", "web_sessions", "web_port")


def _key(x, feld):
    return str((x or {}).get(feld) or "").strip()


def ids(cfg):
    """Welche Einträge kennt der PC? Wird mitgeschickt und nach dem Senden gemerkt."""
    out = {k: [_key(x, f) for x in cfg.get(k) or []] for k, f in LISTEN.items()}
    out["web_users"] = [_key(u, "id") for u in cfg.get("web_users") or []]
    return out


def _mod(x):
    try:
        return float(x.get("geaendert") or 0)
    except (TypeError, ValueError):
        return 0.0


def _liste(k, neu, hier, gesendet):
    feld = LISTEN[k]
    alt = {_key(x, feld): x for x in hier or []}
    da, out = set(), []
    for x in neu or []:
        x = copy.deepcopy(x)
        i = _key(x, feld)
        da.add(i)
        o = alt.get(i)
        if o:
            if k == "automations" and _mod(o) > _mod(x):
                x = copy.deepcopy(o)  # am Handy später geändert als am PC
            elif not any(x.get(g) for g in GEHEIM.get(k, ())):
                x.update({g: o[g] for g in GEHEIM.get(k, ()) if o.get(g)})
        out.append(x)
    behalten = [copy.deepcopy(x) for x in hier or [] if _key(x, feld) not in da and _key(x, feld) not in gesendet]
    return out + behalten, len(behalten)


def zusammenfuehren(hier, incoming, default):
    """→ (neue Einstellungen für den Server, Zahl der behaltenen Server-Einträge)"""
    new = copy.deepcopy(default)
    new.update(copy.deepcopy(incoming))
    hier = hier or {}
    gesendet = incoming.get("_gesendet") if isinstance(incoming.get("_gesendet"), dict) else {}
    for k, v in hier.items():
        if k in NUR_PC or k in LISTEN or k == "web_users":
            continue
        std = default.get(k)
        if k not in incoming or k in SERVER_EIGEN or (
                isinstance(v, (dict, list)) and incoming.get(k) == std and v != std):
            new[k] = copy.deepcopy(v)
    for k in NUR_PC:
        new.pop(k, None)
    for k in ("nas", "backup"):  # gehören zu den Platten DIESES Rechners – nie vom PC überschreiben
        if hier.get(k) is not None:
            new[k] = copy.deepcopy(hier[k])
        else:
            new.pop(k, None)
    for k in ZUGANG:  # Zugang des Heimservers bleibt, wie er ist
        if k in hier:
            new[k] = copy.deepcopy(hier[k])

    # Sprachassistenten und Hauszähler: einzelne Werte
    vh, vn = hier.get("voice") or {}, new.get("voice") or {}
    if vh.get("enabled") and not vn.get("enabled"):
        new["voice"] = copy.deepcopy(vh)
    elif vh.get("token") and vn:
        vn["token"] = vh["token"]  # sonst kommt die Matter-Bridge nicht mehr rein
    if isinstance(hier.get("zaehler"), dict):
        import zaehler as Z
        z = copy.deepcopy(hier["zaehler"])
        for k in ("abschlag_eur", "grundpreis_eur", "start", "start_kwh", "offline_push"):
            v = (incoming.get("zaehler") or {}).get(k, Z.DEFAULT.get(k))
            if v != Z.DEFAULT.get(k):
                z[k] = v
        new["zaehler"] = z

    # Zeitstempel des Abgleichs: je Bereich der jüngere – samt seinem Inhalt
    m, mi = dict(hier.get("_mod") or {}), incoming.get("_mod") or {}
    for k, v in mi.items():
        try:
            if float(v) >= float(m.get(k) or 0):
                m[k] = float(v)
        except (TypeError, ValueError):
            pass
    neuer_hier = {k for k in AB.KEYS if k in hier and m.get(k) and float(m[k]) > float(mi.get(k) or 0)}
    for k in neuer_hier:
        new[k] = copy.deepcopy(hier[k])
    new["_mod"] = m

    n = 0
    for k in LISTEN:
        if k in neuer_hier or (k not in new and k not in hier):
            continue
        new[k], b = _liste(k, incoming.get(k), hier.get(k), set(map(str, gesendet.get(k) or [])))
        n += b
    return new, n
