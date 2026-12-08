# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
netzprotokoll.py – Internet-Protokoll: Abbrüche, Neuverbindungen, neue IP und Leitungsgeschwindigkeit.

Wertet die Übersicht der FRITZ!Box aus (die Hauskern ohnehin regelmäßig abfragt, TR-064) und schreibt
Auffälligkeiten in eine eigene Tabelle. Daraus entstehen Monatsübersicht und CSV-Export – z. B. als
Nachweis gegenüber dem Anbieter, wenn die Leitung nicht hält, was der Vertrag verspricht.
Kein Speedtest, kein zusätzlicher Datenverbrauch.
"""
import csv
import io
import time

SYNC_SAMPLE_S = 15 * 60          # Leitungsgeschwindigkeit alle 15 Minuten festhalten
SYNC_DROP = 0.15                 # mehr als 15 % weniger Sync → Eintrag


def _fmt_bits(v):
    if not v:
        return "–"
    if v >= 1e9:
        return f"{v / 1e9:.1f} Gbit/s".replace(".", ",")
    if v >= 1e6:
        return f"{v / 1e6:.0f} Mbit/s"
    return f"{v / 1e3:.0f} kbit/s"


def _dauer(s):
    s = int(s or 0)
    if s < 120:
        return f"{s} Sek."
    if s < 7200:
        return f"{s // 60} Min."
    return f"{s // 3600} Std. {(s % 3600) // 60} Min."


class Protokoll:
    def __init__(self, store):
        self.store = store
        with store.lock, store.db:
            store.db.executescript("""
                CREATE TABLE IF NOT EXISTS inet_log (ts INTEGER, kind TEXT, text TEXT, dauer INTEGER,
                                                     down INTEGER, up INTEGER, ip TEXT);
                CREATE INDEX IF NOT EXISTS ix_inet_log ON inet_log (ts);
            """)
        self.prev = None          # letzte Übersicht
        self.off_since = None
        self.last_sync_t = 0
        self.ref_sync = None      # „normale“ Leitungsgeschwindigkeit (gleitend)

    def _add(self, kind, text, dauer=None, down=None, up=None, ip=None, ts=None):
        with self.store.lock, self.store.db:
            self.store.db.execute("INSERT INTO inet_log VALUES (?,?,?,?,?,?,?)",
                                  (int(ts or time.time()), kind, text, dauer, down, up, ip))

    def feed(self, d, now=None):
        """Eine Übersicht der FRITZ!Box verarbeiten. Gibt die neuen Einträge zurück (für das Logbuch)."""
        now = now or time.time()
        neu = []
        p = self.prev or {}
        online = d.get("online")
        if online is False and self.off_since is None:
            self.off_since = now
        elif online and self.off_since is not None:
            dauer = int(now - self.off_since)
            t = f"Internet war {_dauer(dauer)} weg"
            self._add("abbruch", t, dauer, ts=self.off_since)
            neu.append(t)
            self.off_since = None
        wu, pu = d.get("wan_uptime"), p.get("wan_uptime")
        if online and wu is not None and pu is not None and wu + 120 < pu and not neu:
            # Verbindungszeit ist zurückgesprungen → neu verbunden (z. B. Zwangstrennung), auch ohne erkannte Lücke
            t = "Neu verbunden (Verbindungszeit begann von vorn)"
            self._add("neu", t, ip=d.get("ext_ip"), ts=now)
            neu.append(t)
        ip, pip = d.get("ext_ip"), p.get("ext_ip")
        if ip and pip and ip != pip:
            t = "Neue öffentliche IP-Adresse"
            self._add("ip", t, ip=ip, ts=now)
            neu.append(t)
        dn, up = d.get("max_down") or 0, d.get("max_up") or 0
        if dn and now - self.last_sync_t >= SYNC_SAMPLE_S:
            self.last_sync_t = now
            self._add("sync", "Leitungsgeschwindigkeit", down=dn, up=up, ts=now)
            if self.ref_sync and dn < self.ref_sync * (1 - SYNC_DROP):
                t = f"Leitung langsamer: {_fmt_bits(dn)} statt sonst {_fmt_bits(self.ref_sync)}"
                self._add("langsam", t, down=dn, up=up, ts=now)
                neu.append(t)
            self.ref_sync = dn if not self.ref_sync else max(dn, self.ref_sync * 0.98 + dn * 0.02)
        self.prev = {"wan_uptime": wu if wu is not None else p.get("wan_uptime"),
                     "ext_ip": ip or pip}
        return neu

    def rows(self, start, end=None, kinds=None):
        q = "SELECT ts, kind, text, dauer, down, up, ip FROM inet_log WHERE ts >= ? AND ts < ?"
        args = [int(start), int(end or time.time() + 60)]
        if kinds:
            q += " AND kind IN (%s)" % ",".join("?" * len(kinds))
            args += list(kinds)
        with self.store.lock:
            return self.store.db.execute(q + " ORDER BY ts", args).fetchall()

    def summary(self, days=30, now=None):
        now = now or time.time()
        rs = self.rows(now - days * 86400)
        ab = [r for r in rs if r[1] == "abbruch"]
        sync = [r[4] for r in rs if r[1] == "sync" and r[4]]
        sync_up = [r[5] for r in rs if r[1] == "sync" and r[5]]
        events = [{"ts": r[0], "kind": r[1], "text": r[2], "dauer": r[3]} for r in rs if r[1] != "sync"]
        offline = sum(r[3] or 0 for r in ab)
        return {"days": days, "abbrueche": len(ab), "offline_s": offline, "offline_text": _dauer(offline),
                "neu": sum(1 for r in rs if r[1] == "neu"), "ip": sum(1 for r in rs if r[1] == "ip"),
                "langsam": sum(1 for r in rs if r[1] == "langsam"),
                "verfuegbar_pct": round(100 - offline / (days * 864), 2),
                "sync_min": _fmt_bits(min(sync)) if sync else "–", "sync_max": _fmt_bits(max(sync)) if sync else "–",
                "sync_avg": _fmt_bits(sum(sync) / len(sync)) if sync else "–",
                "up_avg": _fmt_bits(sum(sync_up) / len(sync_up)) if sync_up else "–",
                "events": list(reversed(events))[:80], "laeuft_seit": None if self.off_since is None else self.off_since}

    def csv_text(self, days=90):
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["Zeitpunkt", "Ereignis", "Beschreibung", "Dauer (Sek.)", "Download (bit/s)", "Upload (bit/s)"])
        for ts, kind, text, dauer, down, up, _ip in self.rows(time.time() - days * 86400):
            w.writerow([time.strftime("%d.%m.%Y %H:%M:%S", time.localtime(ts)), kind, text, dauer or "",
                        down or "", up or ""])
        return "﻿" + buf.getvalue()  # BOM: Excel erkennt so die Umlaute
