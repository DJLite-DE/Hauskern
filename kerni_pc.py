# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Die Hauskern-Autoren
"""Kerni am PC: eine frei schwebende 3D-Figur in der Bildschirmecke (ab 8.24.0, seit 8.25.0 echtes 3D-Modell ohne Rahmen).

- Bei Meldungen taucht er kurz mit einer Sprechblase auf.
- Seit 8.25.0 spinnt er zwischendurch auch ein bisschen herum, solange Hauskern offen ist: er hüpft von rechts herein,
  winkt oder erschreckt dich und verschwindet wieder (cfg["kerni_pc_freq"]: 0 nur Meldungen, 1 selten, 2 normal, 3 oft).

Steht in der Konfiguration unter cfg["kerni_pc"] (Standard: aus). Jeder Fehler hier wird verschluckt –
Kerni darf nie etwas anderes stören. Klick auf Kerni schließt ihn sofort.
"""
import logging
import math
import random
import tkinter as tk

import kerni
from kerni_png import FH, FW, PNG

log = logging.getLogger("hauskern.kerni")
STAY_MS = 9000
MOOD_FOR = {"printer": "freut", "muell": "ruhig", "hausgeist": "freut", "briefing": "freut"}
RANGE = {1: (300, 600), 2: (120, 240), 3: (60, 120)}  # Sekunden zwischen zwei Auftritten
FREQ_NAMEN = {0: "nur bei Meldungen", 1: "selten (alle 5–10 Min.)", 2: "normal (alle 2–4 Min.)", 3: "oft (jede Minute)"}
KEY = "#fe00fe"  # Farbe, die Windows durchsichtig macht (kommt in den Bildern nicht vor)
BLASE, RAND, TEXT = "#fffdff", "#7F77DD", "#26215C"


class KerniPC:
    def __init__(self, app):
        self.app = app
        self.win = None
        self._img = {}
        self._after = None
        self._timer = None
        self._anim = None

    def enabled(self):
        return bool(self.app.cfg.get("kerni_pc"))

    def freq(self):
        try:
            return max(0, min(3, int(self.app.cfg.get("kerni_pc_freq", 1))))
        except (TypeError, ValueError):
            return 1

    def _photo(self, mood):
        """Bild zu einer Stimmung (oder "spinN"); im Dezember mit Mütze."""
        key = mood + "_x" if kerni.weihnachtszeit() and mood + "_x" in PNG else mood
        if key not in PNG:
            key = "ruhig"
        if key not in self._img:
            self._img[key] = tk.PhotoImage(data=PNG[key])
        return self._img[key]

    def hide(self, *_):
        try:
            for a in (self._after, self._anim):
                if a:
                    self.app.after_cancel(a)
            self._after = self._anim = None
            if self.win is not None:
                self.win.destroy()
        except Exception:
            pass
        self.win = None

    def stop(self):
        """Ausschalten: nichts mehr planen, Fenster schließen."""
        try:
            if self._timer:
                self.app.after_cancel(self._timer)
        except Exception:
            pass
        self._timer = None
        self.hide()

    def _bau(self, text, mood="ruhig"):
        """Rahmenloses, durchsichtiges Fenster: rechts die 3D-Figur, links (unsichtbar, bis gebraucht) die Sprechblase.
        Gibt (Fenster, Zeichenfläche, Bild-Element, Breite, Höhe) zurück."""
        w = tk.Toplevel(self.app)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        hintergrund = KEY
        try:
            w.attributes("-transparentcolor", KEY)
        except tk.TclError:  # sehr altes Tk: dann eben mit hellem Hintergrund statt durchsichtig
            hintergrund = "#f4f1ff"
        w.configure(bg=hintergrund)
        c = tk.Canvas(w, bg=hintergrund, highlightthickness=0, bd=0)
        bw = bh = 0
        t = None
        if text:
            t = c.create_text(0, 0, text=text, width=230, font=("Segoe UI", 10), fill=TEXT, anchor="nw")
            x0, y0, x1, y1 = c.bbox(t)
            c.itemconfigure(t, state="hidden")
            bw, bh = (x1 - x0) + 26, (y1 - y0) + 20
        tail = 12 if text else 0
        W = bw + tail + FW + 4
        H = max(FH + 4, bh + 6)
        c.configure(width=W, height=H)
        c.pack()
        if text:
            r, x0, y0, x1, y1 = 12, 2, 2, bw, 2 + bh
            pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1, x0, y1,
                   x0, y1 - r, x0, y0 + r, x0, y0]
            ty = min(y1 - 18, y0 + 30)
            c.create_polygon(pts, smooth=True, fill=BLASE, outline=RAND, width=2, tags="blase", state="hidden")
            c.create_polygon(x1 - 1, ty - 7, x1 + tail, ty + 2, x1 - 1, ty + 9, fill=BLASE, outline=RAND, width=2,
                             tags="blase", state="hidden")
            c.create_line(x1 - 1, ty - 5, x1 - 1, ty + 7, fill=BLASE, width=3, tags="blase", state="hidden")
            c.tag_raise(t)
            c.coords(t, 13, 2 + 10)
        fig = c.create_image(W - FW - 2, H - FH - 2, image=self._photo(mood), anchor="nw")
        c.bind("<Button-1>", self.hide)
        w.bind("<Button-1>", self.hide)
        c._text = t
        return w, c, fig, W, H

    @staticmethod
    def _blase_zeigen(c):
        c.itemconfigure("blase", state="normal")
        if getattr(c, "_text", None):
            c.itemconfigure(c._text, state="normal")
            c.tag_raise(c._text)

    def _ecke(self, w, W, H):
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        return sw - W - 24, sh - H - 64

    def show(self, text, mood="ruhig", ms=STAY_MS):
        """Kerni mit Sprechblase zeigen (ersetzt eine noch sichtbare): kurze Drehung, dann Blase."""
        if not self.enabled() or not text:
            return
        try:
            self.hide()
            w, c, fig, W, H = self._bau(text, mood)
            x, y = self._ecke(w, W, H)
            w.geometry(f"{W}x{H}+{x}+{y}")
            self.win = w
            self._blase_zeigen(c)
            self._after = self.app.after(ms, self.hide)
        except Exception:
            log.debug("Kerni konnte nicht angezeigt werden", exc_info=True)
            self.hide()

    def on_notify(self, kind, title, text):
        """Von App.notify aufgerufen."""
        if not self.enabled() or kind in ("presence", "ping"):
            return
        s = kerni.satz(kind, title, text)
        if s:
            self.show(s, MOOD_FOR.get(kind, "ruhig"))

    # ------------------------------------------------------------------ Zufalls-Auftritte (ab 8.25.0)
    def start(self):
        """Auftritte planen (beim Programmstart und nach dem Einschalten)."""
        self._plan(first=True)

    def _plan(self, first=False):
        try:
            if self._timer:
                self.app.after_cancel(self._timer)
        except Exception:
            pass
        self._timer = None
        f = self.freq()
        if not self.enabled() or f not in RANGE:
            return
        lo, hi = RANGE[f]
        sek = random.uniform(40, 90) if first else random.uniform(lo, hi)
        self._timer = self.app.after(int(sek * 1000), self._versuch)

    def _hauskern_offen(self):
        try:
            return self.app.state() == "normal" and bool(self.app.winfo_viewable())
        except Exception:
            return False

    def _versuch(self):
        self._timer = None
        try:
            if not self.enabled():
                return
            if self.win is not None or not self._hauskern_offen():  # Meldung läuft oder Hauskern minimiert → später
                self._timer = self.app.after(20000, self._versuch)
                return
            self.auftritt()
        except Exception:
            log.debug("Kerni-Auftritt fehlgeschlagen", exc_info=True)
        self._plan()

    def auftritt(self, mood=None, text=None):
        """Kerni gleitet von rechts herein, hüpft, dreht sich einmal als 3D-Figur um sich selbst, sagt etwas und
        verschwindet wieder (alles frei schwebend in der Bildschirmecke)."""
        if not self.enabled():
            return
        if mood is None or text is None:
            mood, text = kerni.zufall_satz()
        self.hide()
        w, c, fig, W, H = self._bau(text, "ruhig")
        sw = w.winfo_screenwidth()
        ziel_x, y0 = self._ecke(w, W, H)
        w.geometry(f"{W}x{H}+{sw}+{y0}")
        self.win = w
        schritte = []  # (x, y, Bildname)
        n_ein = 22
        for i in range(n_ein + 1):  # hereingleiten
            t = i / n_ein
            schritte.append((int(sw + (ziel_x - sw) * (1 - (1 - t) ** 3)), y0, "ruhig"))
        for i in range(14):  # ein Hüpfer
            schritte.append((ziel_x, y0 - int(40 * math.sin(math.pi * i / 13)), "ruhig"))
        for i in range(30):  # Sprung mit einer vollen 3D-Drehung
            schritte.append((ziel_x, y0 - int(60 * math.sin(math.pi * i / 29)), f"spin{(i * 12) // 30}"))
        schritte += [(ziel_x, y0, mood)] * 2
        ende = len(schritte)

        def tick(i=0):
            if self.win is not w:
                return
            try:
                if i == ende:
                    self._blase_zeigen(c)
                    self._anim = None
                    self._after = self.app.after(5500, self.hide)
                    return
                x, y, bild = schritte[i]
                w.geometry(f"+{x}+{y}")
                if bild != getattr(w, "_m", None):
                    w._m = bild
                    c.itemconfigure(fig, image=self._photo(bild))
                self._anim = self.app.after(24, lambda: tick(i + 1))
            except Exception:
                log.debug("Kerni-Animation abgebrochen", exc_info=True)
                self.hide()

        tick()
