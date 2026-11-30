# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
theme.py – die vier Looks der Windows-Oberfläche (dieselben wie am Handy):

    salbei   Salbei & Pfirsich  (Standard ab 8.16) – hell, schwebende dunkelgrüne Leiste, Banner oben
    glas     A · Glas & Licht   – Nachtblau mit leuchtendem Blau und Bernstein
    klar     B · Klar & ruhig   – hell und aufgeräumt
    bento    C · Bento bunt     – Anthrazit mit kräftigen Farben
    cockpit  D · Cockpit        – Schwarz mit Cyan, Technik-Look

Gewählt wird unter ⋯ Mehr → 🎨 Aussehen. Die Farben werden beim Start gelesen (alle Module holen sich ihre
Konstanten hier), darum startet Hauskern nach dem Wechsel kurz neu.
"""
import json
import os

LOOKS = [("salbei", "Salbei & Pfirsich", "Hell mit Mint und Pfirsich – der neue Standard"),
         ("glas", "A · Glas & Licht", "Nachtblau, leuchtendes Blau und Bernstein"),
         ("klar", "B · Klar & ruhig", "Hell und aufgeräumt, angelehnt an Apple Home"),
         ("bento", "C · Bento bunt", "Anthrazit mit kräftigen Farben und großen Zahlen"),
         ("cockpit", "D · Cockpit", "Schwarz mit Cyan – Technik-Look mit Messwerten")]
DEFAULT = "salbei"

_BASE = {  # gemeinsame Signalfarben
    "OK": "#3ecf8e", "BAD": "#f2626b", "WARN": "#e0a33a", "AMBER": "#f6c15a", "HEAT": "#ff7849", "COOL": "#5ab0ff",
    "DOWN_C": "#4f8ff7", "UP_C": "#f0883e", "KNOB": "#ffffff", "STOP_BG": "#5a2629", "STOP_FG": "#ffd9dc", "ON_FG": "#ffffff", "DEEP": "#0d0e11", "RADIUS": 18,
    "MONO": False,
}

PALETTES = {
    "salbei": dict(_BASE,
                   BG="#e9f1ed", SIDE="#e9f1ed", SIDE_HOVER="#173a32", SIDE_SEL="#9be6c9", SIDE_SEL_FG="#0f2a24", SIDE_HEAD="#5f7d73",
                   CARD="#ffffff", CARD2="#e6eeea", CARD_ON="#e2f5ed", CARD_HOVER="#fbfdfc", CARD_ON_HOVER="#d6f0e5",
                   FG="#10201c", MUTED="#6b7d77", ACCENT="#0f2a24", ACCENT_ACTIVE="#1d4a3f", SEL="#d6f0e5", ON_FG="#f3faf6",
                   EDGE="#ffffff", EDGE_HOVER="#d5e3dd", EDGE_ON="#9be6c9", EDGE_ON_HOVER="#6fd3ad",
                   LIGHT="#ffffff", LIGHT_ON="#ffffff", TINT_ON="#9be6c9", TINT_AMBER="#fde3d2", SHADOW="#d5e2dc",
                   TRACK_OFF="#d5e0dc", TRACK_DIS="#e6eeea", BTN_ACTIVE="#dfe9e4", DIM="#a9b7b2", KNOB="#ffffff",
                   TIP_BG="#ffffff", TIP_EDGE="#d5e0dc", GRID="#e3ece8", CROSS="#a9b7b2", DEEP="#0f2a24",
                   OK="#2f9e74", BAD="#dd5b45", WARN="#d07f22", AMBER="#e08a3c", HEAT="#e8774f", COOL="#3a8fd6",
                   DOWN_C="#2f9e7a", UP_C="#f0a273", STOP_BG="#fde3da", STOP_FG="#b6402b", RADIUS=24,
                   NAV_BG="#0f2a24", NAV_FG="#9fb8af", NAV_HEAD="#5f7d73", NAV_ACT="#9be6c9", NAV_ACT_FG="#0f2a24",
                   NAV_HOVER="#173a32", NAV_LOGO="#f3faf6",
                   BANNER_BG="#0f2a24", BANNER_FG="#f3faf6", BANNER_MUT="#9fb8af", BANNER_CHIP="#1d3d35",
                   BANNER_ACC="#f6b48a", BANNER_ACC_FG="#2a1407", BANNER_GLOW="#24493f", PILL="#f8d4bd", PILL_ON="#3f9d7f"),
    "glas": dict(_BASE,
                 NAV_BG="#111938", NAV_FG="#8d99bf", NAV_HEAD="#56628a", NAV_ACT="#4f9bff", NAV_ACT_FG="#ffffff", NAV_HOVER="#1a2448", NAV_LOGO="#eef2ff", BANNER_BG="#1d3a74", BANNER_FG="#ffffff", BANNER_MUT="#b9c7ee", BANNER_CHIP="#2a4a8a", BANNER_ACC="#ffc861", BANNER_ACC_FG="#2a1c00", BANNER_GLOW="#2b56a8", PILL="#2a3563", PILL_ON="#4f9bff",
                 SIDE_SEL_FG="#ffffff",
                 STOP_BG="#4a1d33", STOP_FG="#ffc2cf",
                 BG="#0a0f24", SIDE="#070b1a", SIDE_HOVER="#141b38", SIDE_SEL="#1f3a73", SIDE_HEAD="#56628a",
                 CARD="#141b36", CARD2="#202a52", CARD_ON="#1d3a74", CARD_HOVER="#19224a", CARD_ON_HOVER="#24458a",
                 FG="#eef2ff", MUTED="#8d99bf", ACCENT="#4f9bff", ACCENT_ACTIVE="#78b4ff", SEL="#2b5bb8",
                 EDGE="#232d58", EDGE_HOVER="#33407a", EDGE_ON="#4a7bd6", EDGE_ON_HOVER="#6a97ea",
                 LIGHT="#2c3868", LIGHT_ON="#7aa8ff", TINT_ON="#2a4f98", TINT_AMBER="#4a3a16", SHADOW="#050816",
                 TRACK_OFF="#2f3966", TRACK_DIS="#1e2546", BTN_ACTIVE="#2a3563", DIM="#4b5578",
                 TIP_BG="#0c1230", TIP_EDGE="#33407a", GRID="#222b52", CROSS="#56628a", DEEP="#070b1a",
                 OK="#4ade80", BAD="#ff6b7a", WARN="#f5a524", AMBER="#ffc861", COOL="#6cb8ff", DOWN_C="#4f9bff",
                 UP_C="#f5a524", RADIUS=22),
    "klar": dict(_BASE,
                 NAV_BG="#ffffff", NAV_FG="#6e6e73", NAV_HEAD="#aeaeb2", NAV_ACT="#0a6cff", NAV_ACT_FG="#ffffff", NAV_HOVER="#f2f2f7", NAV_LOGO="#1c1c1e", BANNER_BG="#0a6cff", BANNER_FG="#ffffff", BANNER_MUT="#d6e6ff", BANNER_CHIP="#2f83ff", BANNER_ACC="#ffffff", BANNER_ACC_FG="#0a5ad6", BANNER_GLOW="#3d8bff", PILL="#e5e5ea", PILL_ON="#34c759",
                 SIDE_SEL_FG="#0a5ad6",
                 STOP_BG="#ffe1e3", STOP_FG="#c4161f",
                 BG="#f2f2f7", SIDE="#e8e8ee", SIDE_HOVER="#dcdce4", SIDE_SEL="#d3e3ff", SIDE_HEAD="#8e8e93",
                 CARD="#ffffff", CARD2="#ececf1", CARD_ON="#e4eeff", CARD_HOVER="#fafafc", CARD_ON_HOVER="#d9e7ff",
                 FG="#1c1c1e", MUTED="#6e6e73", ACCENT="#0a6cff", ACCENT_ACTIVE="#3d8bff", SEL="#cfe0ff",
                 EDGE="#e3e3e8", EDGE_HOVER="#cfcfd6", EDGE_ON="#9cc0ff", EDGE_ON_HOVER="#7aaaff",
                 LIGHT="#ffffff", LIGHT_ON="#ffffff", TINT_ON="#d3e3ff", TINT_AMBER="#ffefcf", SHADOW="#e0e0e6",
                 TRACK_OFF="#d1d1d6", TRACK_DIS="#e5e5ea", BTN_ACTIVE="#dcdce4", DIM="#aeaeb2",
                 TIP_BG="#ffffff", TIP_EDGE="#d1d1d6", GRID="#e5e5ea", CROSS="#aeaeb2", DEEP="#1c1c1e",
                 OK="#1fa45a", BAD="#e5353f", WARN="#c77c00", AMBER="#d08a00", HEAT="#f0602a", COOL="#1a8cff",
                 DOWN_C="#0a6cff", UP_C="#f0602a", RADIUS=16),
    "bento": dict(_BASE,
                 NAV_BG="#1e1e1e", NAV_FG="#9a9a95", NAV_HEAD="#6b6b66", NAV_ACT="#ffd37a", NAV_ACT_FG="#141414", NAV_HOVER="#2b2b2b", NAV_LOGO="#f5f5f0", BANNER_BG="#ffd37a", BANNER_FG="#141414", BANNER_MUT="#5c4c1e", BANNER_CHIP="#f0c160", BANNER_ACC="#141414", BANNER_ACC_FG="#ffd37a", BANNER_GLOW="#ffe09e", PILL="#2b2b2b", PILL_ON="#c6f36b",
                 SIDE_SEL_FG="#141414",
                 STOP_BG="#ff6b5b", STOP_FG="#141414",
                  BG="#121212", SIDE="#0c0c0c", SIDE_HOVER="#1d1d1d", SIDE_SEL="#ffd37a", SIDE_HEAD="#6b6b66",
                  CARD="#1e1e1e", CARD2="#2b2b2b", CARD_ON="#3b3216", CARD_HOVER="#252525", CARD_ON_HOVER="#4a3f1b",
                  FG="#f5f5f0", MUTED="#9a9a95", ACCENT="#ffd37a", ACCENT_ACTIVE="#ffe09e", SEL="#5a4a1e",
                  EDGE="#1e1e1e", EDGE_HOVER="#333333", EDGE_ON="#a8893c", EDGE_ON_HOVER="#d1ab4e",
                  LIGHT="#2a2a2a", LIGHT_ON="#ffd37a", TINT_ON="#5c4c1e", TINT_AMBER="#5c4c1e", SHADOW="#0a0a0a",
                  TRACK_OFF="#3a3a3a", TRACK_DIS="#262626", BTN_ACTIVE="#333333", DIM="#5a5a55", KNOB="#141414",
                  ON_FG="#141414", TIP_BG="#1e1e1e", TIP_EDGE="#3a3a3a", GRID="#2a2a2a", CROSS="#6b6b66",
                  OK="#c6f36b", BAD="#ff6b5b", WARN="#ffb547", AMBER="#ffd37a", HEAT="#ff9b71", COOL="#a8c7ff",
                  DOWN_C="#a8c7ff", UP_C="#ff9b71", RADIUS=26),
    "cockpit": dict(_BASE,
                 NAV_BG="#0b1218", NAV_FG="#5d7180", NAV_HEAD="#3f5260", NAV_ACT="#0f3a46", NAV_ACT_FG="#5ee7ff", NAV_HOVER="#111c25", NAV_LOGO="#5ee7ff", BANNER_BG="#0d2129", BANNER_FG="#d7e3ea", BANNER_MUT="#5d7180", BANNER_CHIP="#14303a", BANNER_ACC="#5ee7ff", BANNER_ACC_FG="#03141a", BANNER_GLOW="#123a46", PILL="#14202a", PILL_ON="#3dff9a",
                 SIDE_SEL_FG="#5ee7ff",
                 STOP_BG="#2a0d13", STOP_FG="#ff5d6c",
                    BG="#06090d", SIDE="#04060a", SIDE_HOVER="#0c141b", SIDE_SEL="#0d2a33", SIDE_HEAD="#3f5260",
                    CARD="#0b1218", CARD2="#14202a", CARD_ON="#0c2a33", CARD_HOVER="#0f1820", CARD_ON_HOVER="#10343f",
                    FG="#d7e3ea", MUTED="#5d7180", ACCENT="#5ee7ff", ACCENT_ACTIVE="#9af0ff", SEL="#0f3a46",
                    EDGE="#16232d", EDGE_HOVER="#22394a", EDGE_ON="#1f7f92", EDGE_ON_HOVER="#2fb0c8",
                    LIGHT="#111c25", LIGHT_ON="#3dd6f0", TINT_ON="#0f3a46", TINT_AMBER="#3a2a10", SHADOW="#020305",
                    TRACK_OFF="#1c2a35", TRACK_DIS="#121b22", BTN_ACTIVE="#1c2a35", DIM="#3f5260", KNOB="#e6fbff",
                    ON_FG="#03141a", TIP_BG="#070b10", TIP_EDGE="#22394a", GRID="#14202a", CROSS="#3f5260",
                    OK="#3dff9a", BAD="#ff5d6c", WARN="#ffb547", AMBER="#ffb547", HEAT="#ff8a5c", COOL="#5ee7ff",
                    DOWN_C="#5ee7ff", UP_C="#ffb547", RADIUS=12, MONO=True),
}


def _cfg_look():
    """Gewählten Look direkt aus der config.json lesen (läuft beim Import, vor dem Hauptfenster)."""
    try:
        d = os.environ.get("HAUSKERN_DATA")
        if not d:
            base = (os.environ.get("APPDATA") or os.path.expanduser("~")) if os.name == "nt" else \
                (os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config"))
            d = os.path.join(base, "Hauskern")
        with open(os.path.join(d, "config.json"), encoding="utf-8") as f:
            look = (json.load(f).get("look_pc") or "").strip()
        return look if look in PALETTES else DEFAULT
    except (OSError, ValueError, AttributeError):
        return DEFAULT


NAME = os.environ.get("HAUSKERN_LOOK") if os.environ.get("HAUSKERN_LOOK") in PALETTES else _cfg_look()
P = PALETTES[NAME]
globals().update({k: v for k, v in P.items()})


def label(name):
    return next((t for k, t, _ in LOOKS if k == name), name)
