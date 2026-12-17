# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Die Hauskern-Autoren
"""Kerni am PC: ein kleines Fenster in der Bildschirmecke, das nur bei Meldungen kurz auftaucht (ab 8.24.0).

Steht in der Konfiguration unter cfg["kerni_pc"] (Standard: aus). Jeder Fehler hier wird verschluckt –
Kerni darf nie etwas anderes stören. Klick auf Kerni schließt ihn sofort.
"""
import logging
import tkinter as tk

import kerni
from kerni_png import PNG

log = logging.getLogger("hauskern.kerni")
STAY_MS = 9000
MOOD_FOR = {"printer": "freut", "muell": "ruhig", "hausgeist": "freut", "briefing": "freut"}


class KerniPC:
    def __init__(self, app):
        self.app = app
        self.win = None
        self._img = {}
        self._after = None

    def enabled(self):
        return bool(self.app.cfg.get("kerni_pc"))

    def _photo(self, mood):
        if mood not in self._img:
            self._img[mood] = tk.PhotoImage(data=PNG[mood])
        return self._img[mood]

    def hide(self, *_):
        try:
            if self._after:
                self.app.after_cancel(self._after)
            self._after = None
            if self.win is not None:
                self.win.destroy()
        except Exception:
            pass
        self.win = None

    def show(self, text, mood="ruhig", ms=STAY_MS):
        """Kerni mit Sprechblase zeigen (ersetzt eine noch sichtbare)."""
        if not self.enabled() or not text:
            return
        try:
            self.hide()
            w = tk.Toplevel(self.app)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            try:
                w.attributes("-alpha", 0.98)
            except tk.TclError:
                pass
            bg = "#f4f1ff"
            w.configure(bg=bg, highlightthickness=2, highlightbackground="#7F77DD")
            tk.Label(w, text=text, bg=bg, fg="#26215C", font=("Segoe UI", 10), wraplength=230, justify="left",
                     padx=10, pady=8).pack(side="left")
            lab = tk.Label(w, image=self._photo(mood), bg=bg)
            lab.pack(side="left", padx=(0, 6))
            for x in (w, lab):
                x.bind("<Button-1>", self.hide)
            w.update_idletasks()
            sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
            w.geometry(f"+{sw - w.winfo_reqwidth() - 24}+{sh - w.winfo_reqheight() - 70}")
            self.win = w
            self._after = self.app.after(ms, self.hide)
        except Exception:
            log.debug("Kerni konnte nicht angezeigt werden", exc_info=True)
            self.win = None

    def on_notify(self, kind, title, text):
        """Von App.notify aufgerufen."""
        if not self.enabled() or kind in ("presence", "ping"):
            return
        s = kerni.satz(kind, title, text)
        if s:
            self.show(s, MOOD_FOR.get(kind, "ruhig"))
