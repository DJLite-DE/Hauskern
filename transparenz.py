# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
transparenz.py – „Was schickt Hauskern ins Internet?“

Hauskern arbeitet lokal. Ein paar Funktionen brauchen aber das Internet. Diese Liste zeigt ehrlich,
welche das sind, wohin die Anfrage geht, was dabei übertragen wird – und ob die Funktion bei dir gerade an ist.
Wird aus den Einstellungen berechnet (nichts wird dafür ins Internet geschickt).
"""
from urllib.parse import urlparse


def _host(url):
    try:
        return urlparse(url).hostname or url
    except Exception:  # noqa: BLE001
        return str(url)


def liste(cfg, edition_family=False, weather_cfg=None):
    w = weather_cfg or cfg.get("weather") or {}
    push = cfg.get("push") or {}
    svc = push.get("service", "ntfy")
    out = []

    def add(icon, name, wohin, was, an, hinweis=""):
        out.append({"icon": icon, "name": name, "wohin": wohin, "was": was, "an": bool(an), "hinweis": hinweis})

    wx_on = w.get("enabled", True)
    add("🌦", "Wetter", "api.open-meteo.com (Open-Meteo)", "Koordinaten deines Orts (auf ca. 100 m gerundet) – keine Daten über dich",
        wx_on)
    add("🌼", "Luftqualität und Pollen", "air-quality-api.open-meteo.com (Open-Meteo)",
        "Koordinaten deines Orts (auf ca. 100 m gerundet) – keine Daten über dich", wx_on)
    if wx_on and w.get("mode", "auto") == "auto":
        add("📍", "Ort fürs Wetter (einmalig)", "free.freeipapi.com, ipwho.is, get.geojs.io oder ipapi.co",
            "Deine öffentliche IP-Adresse – nur im Modus „Ort automatisch“", True,
            "Tipp: Ort unter Wetter fest eintragen, dann entfällt diese Anfrage.")
    add("⚠️", "Unwetterwarnungen", "maps.dwd.de (Deutscher Wetterdienst)", "Ungefährer Ort", wx_on and w.get("alerts", True))
    cals = cfg.get("calendars") or []
    if cals:
        hosts = sorted({_host(c.get("url") or "") or "caldav.icloud.com" for c in cals if c.get("url") or c.get("kind")})
        add("📅", "Kalender", ", ".join(h for h in hosts if h) or "deine Kalender-Adressen", "Abruf deiner Termine (nur lesen)",
            True)
    host = {"ntfy": (push.get("ntfy") or {}).get("server") or "https://ntfy.sh", "telegram": "https://api.telegram.org",
            "pushover": "https://api.pushover.net"}.get(svc, "")
    add("🔔", "Push-Nachrichten", _host(host) if host else "–", "Text der Benachrichtigungen (und ggf. ein Kamerabild)",
        push.get("enabled"), "Was gesendet wird, legst du unter Push-Nachrichten fest.")
    if not edition_family:
        add("⬆", "Update-Prüfung", "api.github.com (Projektseite)", "Eine Anfrage am Tag, ohne Daten über dich",
            cfg.get("update_github", True))
    else:
        add("🐞", "Problem melden", "api.telegram.org", "Nur wenn du selbst etwas meldest – Text, auf Wunsch Protokoll ohne Passwörter",
            True)
    add("🎥", "ffmpeg einrichten (einmalig)", "www.gyan.dev", "Download des Video-Werkzeugs (nur unter Windows, nur bei Bedarf)",
        bool(cfg.get("cameras") or (cfg.get("timelapse") or {}).get("modes")))
    v = cfg.get("vision") or {}
    add("🧠", "Kamera-Erkennung (einmalig)", "huggingface.co", "Download des Erkennungsmodells – die Erkennung selbst läuft lokal",
        v.get("enabled"))
    if (cfg.get("paperless") or {}).get("enabled"):
        add("🧾", "Paperless", _host((cfg.get("paperless") or {}).get("url") or ""), "Bleibt im Heimnetz", False,
            "Läuft lokal auf deinem Server – nicht im Internet.")
    k = ((cfg.get("alltag") or {}).get("ki") or {})
    if k.get("enabled"):
        add("🤖", "Lokale KI (Ollama)", _host(k.get("url") or ""), "Bleibt im Heimnetz", False, "Läuft auf deinem eigenen PC.")
    ak = cfg.get("aussenkopie") or {}
    if ak.get("enabled") and ak.get("ziel"):
        add("🛟", "Kopie außer Haus", _host("x://" + str(ak.get("ziel"))), "Verschlüsselte Sicherung – Inhalt und Dateinamen "
            "sind ohne dein Kopie-Passwort nicht lesbar", True, "Geht durch deinen eigenen WireGuard-Tunnel zu deinem eigenen Gerät.")
    lokal = ["FRITZ!Box", "Steckdosen & Heizung (FRITZ!DECT)", "3D-Drucker (Bambu Lab im LAN-Modus)", "Kameras",
             "Shelly/Hue/Tasmota/Zigbee", "NAS, Regal, Immich, Paperless", "Handy-Oberfläche (über WireGuard auch unterwegs)"]
    return {"dienste": out, "lokal": lokal}
