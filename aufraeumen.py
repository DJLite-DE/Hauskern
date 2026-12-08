"""
aufraeumen.py – alte Hauskern-Pakete aus dem Download-Ordner in den Papierkorb legen (nur Windows).

Angefasst werden ausschließlich Dateien, die genau wie ein Hauskern-Paket heißen. Je Variante bleibt das neueste
Paket liegen, und nichts, was gleich alt oder neuer als die laufende Version ist. Nichts wird endgültig gelöscht.
"""
import ctypes
import os
import re

import updater

PAKET = re.compile(r"^(hauskern-familie|consumer-hauskern)-(\d+(?:\.\d+){1,2})(?: ?\(\d+\))?\.zip$", re.IGNORECASE)


def alte_pakete(ordner, version):
    try:
        namen = os.listdir(ordner)
    except OSError:
        return []
    funde = {}
    for n in namen:
        m = PAKET.match(n)
        p = os.path.join(ordner, n)
        if m and os.path.isfile(p) and not os.path.islink(p):
            funde.setdefault(m.group(1).lower(), []).append((updater.vtuple(m.group(2)), p))
    weg = []
    for liste in funde.values():
        neueste = max(v for v, _ in liste)
        weg += [p for v, p in liste if v < neueste and v < updater.vtuple(version)]
    return sorted(weg)


def in_den_papierkorb(pfad):
    if os.name != "nt":
        return False
    from ctypes import wintypes as w

    class Auftrag(ctypes.Structure):
        if ctypes.sizeof(ctypes.c_void_p) == 4:
            _pack_ = 1
        _fields_ = [("hwnd", w.HWND), ("wFunc", w.UINT), ("pFrom", ctypes.c_void_p), ("pTo", ctypes.c_void_p),
                    ("fFlags", w.WORD), ("abgebrochen", w.BOOL), ("zuordnung", ctypes.c_void_p),
                    ("titel", ctypes.c_void_p)]

    quelle = ctypes.create_unicode_buffer(os.path.abspath(pfad) + "\0")  # doppelt mit Null beendet
    # Papierkorb (ALLOWUNDO), ohne Rückfrage und Fenster; wäre nur endgültiges Löschen möglich, fragt Windows nach
    flags = 0x0040 | 0x0010 | 0x0004 | 0x0400 | 0x4000
    a = Auftrag(None, 3, ctypes.cast(quelle, ctypes.c_void_p), None, flags, False, None, None)
    return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(a)) == 0 and not a.abgebrochen


def downloads_aufraeumen(version, ordner=None):
    ordner = ordner or os.path.join(os.path.expanduser("~"), "Downloads")
    return [os.path.basename(p) for p in alte_pakete(ordner, version) if in_den_papierkorb(p)]
