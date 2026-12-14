# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
pill.py – runde Knöpfe, Eingabefelder und dünne runde Scrollbalken für die Windows-Oberfläche.

Die Bilder werden beim Start selbst gezeichnet (PNG mit weichen Rändern, nur Python-Bordmittel – kein Pillow nötig)
und als ttk-Elemente eingebaut. Klappt etwas nicht (z. B. altes Tk), bleibt einfach der flache Standard-Look.
"""
import base64
import struct
import zlib


def _hex(c):
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def png(w, h, r, color, edge=None, edge_w=0):
    """Rundes Rechteck als PNG (RGBA, weiche Kanten). Gibt bytes zurück."""
    fr, fg, fb = _hex(color)
    er, eg, eb = _hex(edge) if edge else (fr, fg, fb)
    r = min(r, w / 2, h / 2)
    SS = 4  # 4x4 Teilpunkte je Pixel für die Kantenglättung

    def cover(px, py, inset):
        # Anteil des Pixels, der innerhalb eines runden Rechtecks (um `inset` verkleinert) liegt
        n = 0
        rr = max(0.0, r - inset)
        for sy in range(SS):
            for sx in range(SS):
                x = px + (sx + .5) / SS
                y = py + (sy + .5) / SS
                if x < inset or x > w - inset or y < inset or y > h - inset:
                    continue
                dx = max(inset + rr - x, 0, x - (w - inset - rr))
                dy = max(inset + rr - y, 0, y - (h - inset - rr))
                if dx * dx + dy * dy <= rr * rr:
                    n += 1
        return n / (SS * SS)

    rows = []
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            a_out = cover(x, y, 0)
            if edge_w and a_out > 0:
                a_in = cover(x, y, edge_w)
                a = a_out
                t = a_in / a_out if a_out else 0  # Anteil Füllung gegenüber Rand
                row += bytes((round(fr * t + er * (1 - t)), round(fg * t + eg * (1 - t)),
                              round(fb * t + eb * (1 - t)), round(255 * a)))
            else:
                row += bytes((fr, fg, fb, round(255 * a_out)))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def install(style, tk, T):
    """Baut die runden Elemente in ttk ein. `style` = ttk.Style, `tk` = tkinter, `T` = theme-Modul.
    Gibt die Liste der Bilder zurück (muss am Leben bleiben!) oder [] wenn es nicht ging."""
    keep = []

    def img(w, h, r, color, **kw):
        im = tk.PhotoImage(data=base64.b64encode(png(w, h, r, color, **kw)).decode())
        keep.append(im)
        return im

    rad = 6 if getattr(T, "MONO", False) else 15
    # Ist die Knopffarbe vom Hintergrund kaum zu unterscheiden (Salbei), nimm die Kartenfarbe (weiß), damit man sie sieht
    def _lum(c):
        r_, g_, b_ = _hex(c)
        return 0.3 * r_ + 0.59 * g_ + 0.11 * b_
    face = T.CARD2 if abs(_lum(T.CARD2) - _lum(T.BG)) >= 8 else T.CARD
    try:
        # --- Knöpfe ---
        n, a, d = img(32, 32, rad, face), img(32, 32, rad, T.BTN_ACTIVE), img(32, 32, rad, T.CARD2)
        style.element_create("Pill.btn", "image", n, ("disabled", d), ("pressed", a), ("active", a),
                             border=rad, sticky="nswe", width=1, height=1, padding=0)
        an, aa = img(32, 32, rad, T.ACCENT), img(32, 32, rad, T.ACCENT_ACTIVE)
        style.element_create("Pill.accent", "image", an, ("disabled", d), ("pressed", aa), ("active", aa),
                             border=rad, sticky="nswe", width=1, height=1, padding=0)
        for sty, el in (("TButton", "Pill.btn"), ("Accent.TButton", "Pill.accent")):
            style.layout(sty, [(el, {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})]})])
            # Die Ecken sind durchsichtig – darunter soll die Fensterfarbe stehen, nicht die Knopffarbe
            style.configure(sty, background=T.BG, padding=(16, 9))
            style.map(sty, background=[("active", T.BG), ("pressed", T.BG), ("disabled", T.BG)])
        # --- Eingabefelder ---
        fn, ff = img(32, 32, rad - 4, face), img(32, 32, rad - 4, face, edge=T.ACCENT, edge_w=2)
        style.element_create("Pill.field", "image", fn, ("focus", ff), border=rad - 4, sticky="nswe", width=1, height=1, padding=0)
        style.layout("TEntry", [("Pill.field", {"sticky": "nswe", "children": [
            ("Entry.padding", {"sticky": "nswe", "children": [("Entry.textarea", {"sticky": "nswe"})]})]})])
        style.configure("TEntry", padding=(9, 6))
        # --- dünne runde Scrollbalken ---
        for orient, (w, h) in (("Vertical", (10, 24)), ("Horizontal", (24, 10))):
            tn, ta = img(w, h, 5, T.DIM), img(w, h, 5, T.MUTED)
            el = f"Pill.{orient}.thumb"
            style.element_create(el, "image", tn, ("pressed", ta), ("active", ta), border=5, sticky="nswe")
            sticky = "ns" if orient == "Vertical" else "we"
            style.layout(f"{orient}.TScrollbar", [(f"{orient}.Scrollbar.trough", {"sticky": sticky, "children": [
                (el, {"expand": "1", "sticky": "nswe"})]})])
            style.configure(f"{orient}.TScrollbar", troughcolor=T.BG, borderwidth=0, relief="flat")
    except Exception:  # noqa: BLE001  – dann bleibt der flache Look
        return []
    return keep
