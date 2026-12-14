# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
dialoge.py – runde Hauskern-Meldungen und -Rückfragen am PC (statt der eckigen Windows-Fenster).

Gleiche Aufrufe wie tkinter.messagebox und tkinter.simpledialog, damit der Rest von Hauskern
nur den Import tauschen muss:
    import dialoge as messagebox      → messagebox.showinfo(...), askyesno(...), …
    import dialoge as simpledialog    → simpledialog.askstring(...), askinteger(...), …
Geht beim Zeichnen etwas schief, kommt automatisch das normale Windows-Fenster (nie „keine Meldung“).
"""
import sys
import tkinter as tk
from tkinter import messagebox as _mb
from tkinter import simpledialog as _sd

import theme

KEY = "#010203"
WIDTH = 440
PAD = 26

# Rückgabewerte wie bei tkinter.messagebox
YES, NO, OK, CANCEL, RETRY = "yes", "no", "ok", "cancel", "retry"
INFO, WARNING, ERROR, QUESTION = "info", "warning", "error", "question"


def _c(name, fallback):
    return getattr(theme, name, None) or fallback


def _rr(c, x1, y1, x2, y2, r, **kw):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, splinesteps=16, **kw)


def _root(parent):
    if parent is not None:
        return parent
    return tk._default_root


class _Dialog(tk.Toplevel):
    """kind: info|warning|error|question; buttons: [(Wert, Text, primär?)]; entry: None oder dict."""

    def __init__(self, parent, title, message, kind, buttons, entry=None, default=None):
        super().__init__(parent)
        self.result = None
        self.buttons = buttons
        self.entry_cfg = entry
        self.kind = kind
        self.hover = None
        self.withdraw()
        self.overrideredirect(True)
        win = sys.platform.startswith("win")
        bg = KEY if win else _c("BG", "#e9f1ed")
        if win:
            try:
                self.attributes("-transparentcolor", KEY)
            except tk.TclError:
                bg = _c("BG", "#e9f1ed")
        self.attributes("-topmost", True)
        self.configure(bg=bg)
        self.cv = tk.Canvas(self, width=WIDTH, height=200, bg=bg, highlightthickness=0, bd=0)
        self.cv.pack()
        self.var = tk.StringVar(value="" if not entry else str(entry.get("initial") or ""))
        self.ent = None
        self._layout(title, message)
        self.cv.bind("<Motion>", self._motion)
        self.cv.bind("<Button-1>", self._click)
        self.bind("<Escape>", lambda e: self._finish(self._cancel_value()))
        self.bind("<Return>", lambda e: self._finish(self._default_value(default)))
        self._place(parent)
        self.deiconify()
        self.lift()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        (self.ent or self).focus_force()

    # ---- Aufbau ----
    def _layout(self, title, message):
        c = self.cv
        card, fg, mut = _c("CARD", "#ffffff"), _c("FG", "#10201c"), _c("MUTED", "#6b7d77")
        accent = {"warning": _c("WARN", "#d07f22"), "error": _c("BAD", "#dd5b45")}.get(self.kind, _c("NAV_BG", "#0f2a24"))
        icon = {"info": "i", "warning": "!", "error": "×", "question": "?"}.get(self.kind, "i")
        tw = WIDTH - 2 * PAD - 56
        # Höhe vorab messen
        t1 = c.create_text(0, 0, text=title or "", anchor="nw", font=("Segoe UI", 12, "bold"), width=tw)
        t2 = c.create_text(0, 0, text=message or "", anchor="nw", font=("Segoe UI", 10), width=tw)
        h1 = (c.bbox(t1)[3] - c.bbox(t1)[1]) if title else 0
        h2 = (c.bbox(t2)[3] - c.bbox(t2)[1]) if message else 0
        c.delete(t1, t2)
        text_h = h1 + (8 if title and message else 0) + h2
        ent_h = 52 if self.entry_cfg else 0
        btn_h = 44
        height = int(PAD + max(44, text_h) + 18 + ent_h + btn_h + PAD)
        height = min(height, int(self.winfo_screenheight() * 0.85))
        c.configure(height=height)
        self.H = height
        _rr(c, 2, 2, WIDTH - 2, height - 2, 26, fill=card, outline=_c("EDGE_HOVER", "#d5e3dd"), width=1)
        c.create_oval(PAD, PAD, PAD + 40, PAD + 40, fill=accent, outline="")
        c.create_text(PAD + 20, PAD + 20, text=icon, fill="#ffffff", font=("Segoe UI", 15, "bold"))
        x = PAD + 56
        y = PAD
        if title:
            c.create_text(x, y, text=title, anchor="nw", fill=fg, font=("Segoe UI", 12, "bold"), width=tw)
            y += h1 + 8
        if message:
            c.create_text(x, y, text=message, anchor="nw", fill=fg if (not title or title == "Hauskern") else mut,
                          width=tw)
        y = PAD + max(44, text_h) + 18
        if self.entry_cfg:
            frame = tk.Frame(c, bg=_c("CARD2", "#e6eeea"), highlightthickness=0)
            self.ent = tk.Entry(frame, textvariable=self.var, relief="flat", bd=0, font=("Segoe UI", 11),
                                highlightthickness=0, selectbackground=_c("TINT_ON", "#9be6c9"),
                                selectforeground=fg,
                                bg=_c("CARD2", "#e6eeea"), fg=fg, insertbackground=fg,
                                show=self.entry_cfg.get("show") or "")
            self.ent.pack(fill="both", expand=True, padx=12, pady=8)
            _rr(c, x - 4, y, WIDTH - PAD, y + 40, 18, fill=_c("CARD2", "#e6eeea"), outline="")
            c.create_window(x + 6, y + 3, window=frame, anchor="nw", width=WIDTH - PAD - x - 16, height=34)
            self.ent.select_range(0, "end")
            y += ent_h
        # Knöpfe rechtsbündig
        self.btn_boxes = []
        bx = WIDTH - PAD
        for val, label, primary in reversed(self.buttons):
            w = max(92, 34 + len(label) * 9)
            self.btn_boxes.append(((bx - w, y, bx, y + 40), val, label, primary))
            bx -= w + 10
        self.btn_y = y
        self._draw_buttons()

    def _draw_buttons(self):
        c = self.cv
        c.delete("btn")
        for (x1, y1, x2, y2), val, label, primary in self.btn_boxes:
            hv = self.hover == val
            if primary:
                fill = _c("ACCENT_ACTIVE", "#1d4a3f") if hv else _c("NAV_BG", "#0f2a24")
                col = _c("NAV_LOGO", "#f3faf6")
            else:
                fill = _c("BTN_ACTIVE", "#dfe9e4") if hv else _c("CARD2", "#e6eeea")
                col = _c("FG", "#10201c")
            _rr(c, x1, y1, x2, y2, 20, fill=fill, outline="", tags="btn")
            c.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=label, fill=col, font=("Segoe UI", 10, "bold"),
                          tags="btn")

    def _place(self, parent):
        self.update_idletasks()
        try:
            if parent is not None and parent.winfo_viewable():
                px, py = parent.winfo_rootx(), parent.winfo_rooty()
                pw, ph = parent.winfo_width(), parent.winfo_height()
            else:
                raise tk.TclError
        except (tk.TclError, AttributeError):
            px, py, pw, ph = 0, 0, self.winfo_screenwidth(), self.winfo_screenheight()
        x = px + (pw - WIDTH) // 2
        y = py + (ph - self.H) // 3
        x = max(8, min(x, self.winfo_screenwidth() - WIDTH - 8))
        y = max(8, min(y, self.winfo_screenheight() - self.H - 48))
        self.geometry(f"{WIDTH}x{self.H}+{x}+{y}")

    # ---- Bedienung ----
    def _hit(self, x, y):
        for (x1, y1, x2, y2), val, _l, _p in self.btn_boxes:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return val
        return None

    def _motion(self, e):
        h = self._hit(e.x, e.y)
        if h != self.hover:
            self.hover = h
            self.cv.configure(cursor="hand2" if h is not None else "")
            self._draw_buttons()

    def _click(self, e):
        h = self._hit(e.x, e.y)
        if h is not None:
            self._finish(h)

    def _cancel_value(self):
        vals = [b[0] for b in self.buttons]
        for v in (CANCEL, NO):
            if v in vals:
                return v
        return vals[-1] if len(vals) == 1 else None

    def _default_value(self, default):
        if default is not None:
            return default
        for v, _l, primary in self.buttons:
            if primary:
                return v
        return self.buttons[0][0]

    def _finish(self, val):
        if self.entry_cfg and val == OK:
            self.result = (OK, self.var.get())
        else:
            self.result = (val, None)
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()


def _show(title, message, kind, buttons, parent=None, default=None, entry=None, detail=None):
    if detail:
        message = f"{message}\n\n{detail}" if message else detail
    root = _root(parent)
    if root is None:
        raise tk.TclError("kein Fenster")
    d = _Dialog(root, title, message, kind, buttons, entry=entry, default=default)
    root.wait_window(d)
    return d.result or (None, None)


def _safe(fallback):
    def deco(fn):
        def wrap(title=None, message=None, **kw):
            try:
                return fn(title, message, **kw)
            except tk.TclError:
                return fallback(title, message, **kw)
        wrap.__name__ = fn.__name__
        return wrap
    return deco


def _opts(kw):
    return {"parent": kw.get("parent"), "default": kw.get("default"), "detail": kw.get("detail")}


# ---- wie tkinter.messagebox ----
@_safe(_mb.showinfo)
def showinfo(title=None, message=None, **kw):
    _show(title, message, kw.get("icon") or INFO, [(OK, "OK", True)], **_opts(kw))
    return OK


@_safe(_mb.showwarning)
def showwarning(title=None, message=None, **kw):
    _show(title, message, WARNING, [(OK, "OK", True)], **_opts(kw))
    return OK


@_safe(_mb.showerror)
def showerror(title=None, message=None, **kw):
    _show(title, message, ERROR, [(OK, "OK", True)], **_opts(kw))
    return OK


@_safe(_mb.askyesno)
def askyesno(title=None, message=None, **kw):
    v, _ = _show(title, message, kw.get("icon") or QUESTION, [(YES, "Ja", True), (NO, "Nein", False)], **_opts(kw))
    return v == YES


@_safe(_mb.askokcancel)
def askokcancel(title=None, message=None, **kw):
    v, _ = _show(title, message, kw.get("icon") or QUESTION, [(OK, "OK", True), (CANCEL, "Abbrechen", False)],
                 **_opts(kw))
    return v == OK


@_safe(_mb.askyesnocancel)
def askyesnocancel(title=None, message=None, **kw):
    v, _ = _show(title, message, kw.get("icon") or QUESTION,
                 [(YES, "Ja", True), (NO, "Nein", False), (CANCEL, "Abbrechen", False)], **_opts(kw))
    return True if v == YES else False if v == NO else None


@_safe(_mb.askretrycancel)
def askretrycancel(title=None, message=None, **kw):
    v, _ = _show(title, message, kw.get("icon") or WARNING,
                 [(RETRY, "Nochmal", True), (CANCEL, "Abbrechen", False)], **_opts(kw))
    return v == RETRY


@_safe(_mb.askquestion)
def askquestion(title=None, message=None, **kw):
    v, _ = _show(title, message, kw.get("icon") or QUESTION, [(YES, "Ja", True), (NO, "Nein", False)], **_opts(kw))
    return YES if v == YES else NO


# ---- wie tkinter.simpledialog ----
def _ask(title, prompt, conv, kw, fallback):
    try:
        while True:
            v, text = _show(title, prompt, QUESTION, [(OK, "OK", True), (CANCEL, "Abbrechen", False)],
                            parent=kw.get("parent"),
                            entry={"initial": kw.get("initialvalue"), "show": kw.get("show")})
            if v != OK:
                return None
            try:
                val = conv(text)
            except ValueError:
                showwarning(title, "Bitte eine gültige Zahl eingeben.", parent=kw.get("parent"))
                continue
            lo, hi = kw.get("minvalue"), kw.get("maxvalue")
            if (lo is not None and val < lo) or (hi is not None and val > hi):
                showwarning(title, f"Bitte einen Wert zwischen {lo} und {hi} eingeben.", parent=kw.get("parent"))
                continue
            return val
    except tk.TclError:
        return fallback(title, prompt, **kw)


def askstring(title, prompt, **kw):
    return _ask(title, prompt, str, kw, _sd.askstring)


def askinteger(title, prompt, **kw):
    return _ask(title, prompt, lambda t: int(str(t).strip()), kw, _sd.askinteger)


def askfloat(title, prompt, **kw):
    return _ask(title, prompt, lambda t: float(str(t).strip().replace(",", ".")), kw, _sd.askfloat)
