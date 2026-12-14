# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
mehrmenue.py – das „⋯ Mehr“-Menü am PC im Hauskern-Look (Entwurf C · Zwei Ebenen, Dezember 2026).

Statt des eckigen Windows-Menüs: ein rundes, dunkelgrünes Panel. Links die Gruppen als Pillen,
rechts eine weiße Karte mit den Einträgen der gewählten Gruppe. Komplett auf einem Canvas gezeichnet,
damit die Ecken wirklich rund sind (unter Windows mit transparenter Schlüsselfarbe).
Schließt per ✕, bei Klick daneben, Esc oder wenn Hauskern den Fokus verliert. Die zuletzt gewählte Gruppe
merkt sich Hauskern.
"""
import sys
import tkinter as tk

import theme

KEY = "#010203"            # Schlüsselfarbe für transparente Ecken (Windows)
W, H = 660, 500
LEFT_W = 210
R_PANEL, R_CARD = 30, 22
ROW_H = 48


def _rr(c, x1, y1, x2, y2, r, **kw):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, splinesteps=16, **kw)


def _c(name, fallback):
    return getattr(theme, name, None) or fallback


class MehrPanel(tk.Toplevel):
    """groups: [(Name, Icon, [(Icon, Text, Aktion), …]), …]; on_pick(aktion) wird nach dem Schließen gerufen."""

    def __init__(self, master, groups, on_pick, x, y, start=0, on_group=None):
        super().__init__(master)
        self.groups = [g for g in groups if g[2]]
        self.on_pick, self.on_group = on_pick, on_group
        self.sel = max(0, min(start, len(self.groups) - 1))
        self.hover = None
        self.closed = False
        import time as _t
        self._t0 = _t.time()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        win = sys.platform.startswith("win")
        bg = KEY if win else _c("BG", "#e9f1ed")
        if win:
            try:
                self.attributes("-transparentcolor", KEY)
            except tk.TclError:
                bg = _c("BG", "#e9f1ed")
        self.configure(bg=bg)
        self.cv = tk.Canvas(self, width=W, height=H, bg=bg, highlightthickness=0, bd=0)
        self.cv.pack()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        x = max(8, min(int(x), sw - W - 8))
        y = max(8, min(int(y), sh - H - 48))
        self.geometry(f"{W}x{H}+{x}+{y}")
        self.lift()
        self.cv.bind("<Motion>", self._motion)
        self.cv.bind("<Leave>", lambda e: self._set_hover(None))
        self.cv.bind("<Button-1>", self._click)
        self.cv.bind("<MouseWheel>", lambda e: "break")
        self.bind("<Escape>", lambda e: self.close())
        # Klick irgendwo anders in Hauskern oder Esc – egal welches Fenster gerade den Fokus hat
        self._ids = []
        for seq in ("<Button-1>", "<Button-3>", "<Escape>"):
            try:
                self._ids.append((seq, master.bind_all(seq, self._global, add="+")))
            except tk.TclError:
                pass
        for i in range(min(9, len(self.groups))):
            self.bind(str(i + 1), lambda e, i=i: self._select(i))
        self.bind("<Up>", lambda e: self._select((self.sel - 1) % len(self.groups)))
        self.bind("<Down>", lambda e: self._select((self.sel + 1) % len(self.groups)))
        self._draw()
        self.after(10, self._grab)
        self.after(300, self._watch)

    # ---- Zeichnen ----
    def _draw(self):
        c = self.cv
        c.delete("all")
        nav, nav_fg, act, act_fg = (_c("NAV_BG", "#0f2a24"), _c("NAV_FG", "#9fb8af"), _c("NAV_ACT", "#9be6c9"),
                                    _c("NAV_ACT_FG", "#0f2a24"))
        logo = _c("NAV_LOGO", "#f3faf6")
        card, fg, mut = _c("CARD", "#ffffff"), _c("FG", "#10201c"), _c("MUTED", "#6b7d77")
        hov = _c("CARD_ON", "#e2f5ed")
        _rr(c, 0, 0, W, H, R_PANEL, fill=nav, outline="")
        c.create_text(26, 34, text="Mehr", anchor="w", fill=logo, font=("Georgia", 18, "bold"))
        self.hit = []
        y = 66
        for i, (name, icon, items) in enumerate(self.groups):
            on = i == self.sel
            hv = self.hover == ("g", i)
            if on or hv:
                _rr(c, 12, y, LEFT_W - 4, y + 44, 22, fill=act if on else _c("NAV_HOVER", "#173a32"), outline="")
            col = act_fg if on else nav_fg
            c.create_text(32, y + 22, text=icon, anchor="w", fill=col, font=("Segoe UI Emoji", 12))
            c.create_text(60, y + 22, text=name, anchor="w", fill=col if on else logo,
                          font=("Segoe UI", 10, "bold"))
            c.create_text(LEFT_W - 20, y + 22, text=str(len(items)), anchor="e", fill=col, font=("Segoe UI", 9))
            self.hit.append(((12, y, LEFT_W - 4, y + 44), ("g", i)))
            y += 50
        # rechte Karte
        x1, y1, x2, y2 = LEFT_W + 8, 12, W - 12, H - 12
        _rr(c, x1, y1, x2, y2, R_CARD, fill=card, outline="")
        name, icon, items = self.groups[self.sel]
        c.create_text(x1 + 22, y1 + 26, text=name.upper(), anchor="w", fill=mut, font=("Segoe UI", 9, "bold"))
        xh = self.hover == ("x", 0)
        c.create_oval(x2 - 42, y1 + 10, x2 - 10, y1 + 42, fill=hov if xh else _c("CARD2", "#eef3f1"), outline="")
        c.create_text(x2 - 26, y1 + 26, text="✕", fill=fg if xh else mut, font=("Segoe UI", 11))
        self.hit.append(((x2 - 42, y1 + 10, x2 - 10, y1 + 42), ("x", 0)))
        tint = self._tint(self.sel)
        ry = y1 + 46
        for j, (ic, text, _act) in enumerate(items):
            hv = self.hover == ("i", j)
            if hv:
                _rr(c, x1 + 10, ry, x2 - 10, ry + ROW_H - 4, 18, fill=hov, outline="")
            cy = ry + (ROW_H - 4) / 2
            c.create_oval(x1 + 20, cy - 17, x1 + 54, cy + 17, fill=tint, outline="")
            c.create_text(x1 + 37, cy, text=ic, fill=fg, font=("Segoe UI Emoji", 12))
            c.create_text(x1 + 68, cy, text=text, anchor="w", fill=fg, font=("Segoe UI", 11),
                          width=x2 - x1 - 110)
            c.create_text(x2 - 26, cy, text="›", fill=_c("DIM", "#a9b7b2"), font=("Segoe UI", 15))
            self.hit.append(((x1 + 10, ry, x2 - 10, ry + ROW_H - 4), ("i", j)))
            ry += ROW_H

    def _unbind_all_id(self, seq, fid):
        """Nur unsere eigene bind_all-Bindung entfernen, andere bleiben."""
        m = self.master
        script = m.tk.call("bind", "all", seq) or ""
        keep = "\n".join(ln for ln in str(script).split("\n") if fid not in ln)
        m.tk.call("bind", "all", seq, keep)
        try:
            m.deletecommand(fid)
        except tk.TclError:
            pass

    def _tint(self, i):
        tints = [_c("TINT_AMBER", "#fde3d2"), _c("TINT_ON", "#d9f2e7"), _c("CARD2", "#e6eeea"),
                 _c("SEL", "#d6f0e5"), _c("CARD2", "#e6eeea")]
        return tints[i % len(tints)]

    # ---- Bedienung ----
    def _at(self, x, y):
        for (a, b, cc, d), key in self.hit:
            if a <= x <= cc and b <= y <= d:
                return key
        return None

    def _set_hover(self, key):
        if key != self.hover:
            self.hover = key
            self.cv.configure(cursor="hand2" if key else "")
            self._draw()

    def _motion(self, e):
        k = self._at(e.x, e.y)
        if k and k[0] == "g" and k[1] != self.sel:
            self._select(k[1])  # Gruppe wechselt schon beim Drüberfahren – wie ein Untermenü
        self._set_hover(k)

    def _select(self, i):
        if 0 <= i < len(self.groups) and i != self.sel:
            self.sel = i
            if self.on_group:
                try:
                    self.on_group(i)
                except Exception:  # noqa: BLE001
                    pass
            self._draw()

    def _click(self, e):
        if not (0 <= e.x <= W and 0 <= e.y <= H):
            self.close()
            return
        k = self._at(e.x, e.y)
        if not k:
            return
        if k[0] == "x":
            self.close()
        elif k[0] == "g":
            self._select(k[1])
        else:
            act = self.groups[self.sel][2][k[1]][2]
            m = self.master
            self.close()
            m.after_idle(lambda: self.on_pick(act))

    def _grab(self):
        # Bewusst KEIN grab: der hat unter Windows alle Klicks geschluckt – das Menü ließ sich nicht mehr schließen
        try:
            self.focus_force()
        except tk.TclError:
            pass

    def _global(self, e):
        """Klick/Esc irgendwo in Hauskern: außerhalb des Panels → zu."""
        if self.closed:
            return
        try:
            if e.keysym == "Escape":
                self.close()
                return
        except AttributeError:
            pass
        try:
            top = e.widget.winfo_toplevel() if hasattr(e.widget, "winfo_toplevel") else None
        except (tk.TclError, KeyError):
            top = None
        if top is not self:
            self.close()

    def _watch(self):
        """Hauskern verliert den Fokus (anderes Programm, minimiert) → Menü zu."""
        if self.closed:
            return
        import time as _t
        try:
            f = self.master.focus_get()
            if f is not None:
                self._had_focus = True
            elif getattr(self, "_had_focus", False) and _t.time() - self._t0 > 0.8:
                self.close()  # nur bei echtem Wechsel weg von Hauskern
                return
            if str(self.master.state()) in ("iconic", "withdrawn"):
                self.close()
                return
        except (tk.TclError, KeyError):
            pass
        self.after(300, self._watch)

    def close(self):
        if self.closed:
            return
        self.closed = True
        import time as _t
        try:
            self.master._more_closed_at = _t.time()  # gleicher Klick auf „Mehr“ soll nicht sofort wieder öffnen
        except Exception:  # noqa: BLE001
            pass
        for seq, fid in getattr(self, "_ids", []):
            try:
                self.master.unbind_all(seq) if not fid else self._unbind_all_id(seq, fid)
            except tk.TclError:
                pass
        try:
            self.grab_release()
        except tk.TclError:
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass
