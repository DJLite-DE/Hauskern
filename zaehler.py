# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
zaehler.py – Hauszähler (z. B. FRITZ!Smart Energy 250 am Stromzähler) richtig auswerten.

• Erkennen: Ein Zähler-Ausleser misst den GANZEN Haushalt. Er darf nicht wie eine Steckdose zu den
  anderen addiert werden (sonst zählt alles doppelt).
• Aufräumen: Verliert der Ausleser die Verbindung, rechnet die FRITZ!Box nach dem Wiederverbinden
  manchmal den kompletten Zählerstand (z. B. 5.000 kWh) als Verbrauch EINES Tages. Solche Werte
  werden verworfen – dort zählt dann die eigene Minuten-Aufzeichnung von Hauskern.
• Zählerstand, Ablesungen, Abschlag-Check (Nachzahlung oder Guthaben?), Grundlast, Verbindungsabbrüche.

Nur Standardbibliothek, keine Netzwerkzugriffe – alles hier ist rein rechnerisch und testbar.
"""
import datetime as dt
import statistics
import time

# Größter plausibler Verbrauch je Stunde: Hausanschluss 3 × 63 A × 230 V ≈ 43 kW
MAX_KW_HAUS = 45.0
# Steckdosen: max. 16 A × 230 V ≈ 3,7 kW
MAX_KW_STECKDOSE = 3.7

DEFAULT = {
    "ain": "auto",            # "auto" = selbst erkennen, "" = keinen Hauszähler verwenden, sonst die AIN
    "abschlag_eur": 0.0,      # monatlicher Abschlag an den Stromanbieter
    "grundpreis_eur": 0.0,    # Grundpreis pro Monat
    "start": "",              # Beginn des Abrechnungszeitraums (JJJJ-MM-TT)
    "start_kwh": None,        # Zählerstand zu Beginn (vom Zähler/der letzten Rechnung abgelesen)
    "offset_kwh": 0.0,        # Unterschied zwischen echtem Zähler und Ausleser (aus einer Ablesung)
    "ablesungen": [],         # [{"ts", "kwh", "quelle": "auto"|"hand", "notiz"}]
    "offline_push": True,
}


def cfg_of(app_cfg):
    c = app_cfg.get("zaehler")
    if not isinstance(c, dict):
        c = {}
        app_cfg["zaehler"] = c
    for k, v in DEFAULT.items():
        c.setdefault(k, list(v) if isinstance(v, list) else v)
    return c


def looks_like_meter(dev):
    """Zähler-Ausleser erkennen: misst Energie, kann aber NICHTS schalten.
    Achtung: AVM nennt auch die Steckdosen inzwischen „FRITZ!Smart Energy 200/210“ – die schalten aber.
    (Fehler in 8.20.0: der 3D-Drucker an einer Smart-Energy-200-Steckdose galt als Hauszähler.)"""
    if dev.get("switch") is not None or dev.get("simpleonoff") is not None:
        return False
    prod = (dev.get("product") or "").lower()
    name = (dev.get("name") or "").lower()
    return "smart energy" in prod or "smart energy 250" in name or "stromzähler" in name or "zähler" in name


def find_meter(devs, zcfg):
    """AIN des Hauszählers oder None."""
    want = (zcfg or {}).get("ain", "auto")
    if not want:
        return None
    cands = [d for d in devs if not d.get("is_group") and d.get("energy_kwh") is not None]
    if want != "auto":
        return want if any(d.get("ain") == want for d in devs) else None
    for d in cands:
        if looks_like_meter(d):
            return d.get("ain")
    return None


# --------------------------------------------------------------------------- #
# Box-Statistik aufräumen
# --------------------------------------------------------------------------- #
def _median(vals):
    vals = [v for v in vals if v is not None and v > 0]
    return statistics.median(vals) if vals else None


def plausible_day(kwh, meter, typical=None):
    """Ist ein Tageswert glaubwürdig?"""
    if kwh is None:
        return True
    if kwh < 0:
        return False
    if kwh > 24 * (MAX_KW_HAUS if meter else MAX_KW_STECKDOSE):
        return False
    # Deutlich über allem Üblichen (Faktor 8) und dabei absolut groß → Wiederverbindungs-Sprung
    if typical and kwh > max(30.0 if meter else 10.0, typical * 8):
        return False
    return True


def plausible_month(kwh, meter, typical=None):
    if kwh is None:
        return True
    if kwh < 0 or kwh > 31 * 24 * (MAX_KW_HAUS if meter else MAX_KW_STECKDOSE):
        return False
    if typical and kwh > max(400.0 if meter else 120.0, typical * 5):
        return False
    return True


def clean_stats(days, months, meter):
    """days: {"JJJJ-MM-TT": kWh}, months: {"JJJJ-MM": kWh} (aus getbasicdevicestats).
    Gibt (days, months, entfernt) zurück; entfernte Werte fehlen danach ganz – dann rechnet Hauskern
    für diesen Zeitraum mit der eigenen Aufzeichnung."""
    removed = []
    td = _median(list(days.values()))
    good_days = {}
    for k, v in days.items():
        if plausible_day(v, meter, td):
            good_days[k] = v
        else:
            removed.append(("Tag", k, v))
    tm = _median(list(months.values()))
    good_months = {}
    for k, v in months.items():
        # Ein Monat, in dem ein Tag aussortiert wurde, ist sicher auch verfälscht
        bad_day = any(r[1].startswith(k) for r in removed)
        if not bad_day and plausible_month(v, meter, tm):
            good_months[k] = v
        else:
            removed.append(("Monat", k, v))
    return good_days, good_months, removed


def max_delta_wh(dt_s):
    """Größter glaubwürdiger Zuwachs des Zählerstands (Wh) zwischen zwei Messungen – auch für Steckdosen
    großzügig (Hausanschluss-Grenze), damit echte Werte nach Messlücken nie verloren gehen."""
    return min(50000.0, MAX_KW_HAUS * 1000 * max(dt_s, 60) / 3600 + 500)


# --------------------------------------------------------------------------- #
# Zählerstand, Abschlag, Grundlast
# --------------------------------------------------------------------------- #
def reading(device_kwh, zcfg):
    """Zählerstand wie am Zähler: Ausleser-Wert + Unterschied aus der letzten Hand-Ablesung."""
    if device_kwh is None:
        return None
    return device_kwh + float(zcfg.get("offset_kwh") or 0)


def clean_readings(zcfg, ain):
    """Ablesungen, die nicht zu diesem Zähler gehören (oder aus 8.20.0 ohne Zuordnung stammen), entfernen."""
    lst = zcfg.get("ablesungen") or []
    keep = [a for a in lst if a.get("ain") == ain or (a.get("quelle") == "hand" and not a.get("ain"))]
    if len(keep) != len(lst):
        zcfg["ablesungen"] = keep
        return True
    return False


def add_reading(zcfg, kwh_shown, quelle="hand", device_kwh=None, notiz="", now=None, ain=None):
    """Ablesung speichern. Bei einer Hand-Ablesung wird der Unterschied zum Ausleser gemerkt."""
    now = now or time.time()
    if quelle == "hand" and device_kwh is not None:
        zcfg["offset_kwh"] = round(float(kwh_shown) - float(device_kwh), 3)
    lst = zcfg.setdefault("ablesungen", [])
    lst.append({"ts": int(now), "kwh": round(float(kwh_shown), 3), "quelle": quelle, "notiz": str(notiz)[:80],
                "ain": ain})
    lst.sort(key=lambda a: a["ts"])
    del lst[:-120]  # reicht für 10 Jahre Monatsablesungen
    return lst[-1]


def auto_reading_due(zcfg, now=None):
    """Einmal am Monatsersten automatisch den Zählerstand notieren."""
    now = dt.datetime.fromtimestamp(now or time.time())
    key = now.strftime("%Y-%m")
    return not any(a.get("quelle") == "auto" and a.get("ain") and
                   dt.datetime.fromtimestamp(a["ts"]).strftime("%Y-%m") == key for a in zcfg.get("ablesungen") or [])


def abschlag_check(zcfg, current_kwh, price_ct, now=None):
    """Prognose bis zum Ende des Abrechnungsjahres.
    Braucht: Beginn + Zählerstand zu Beginn, Abschlag. Gibt None zurück, solange etwas fehlt."""
    start, start_kwh = zcfg.get("start"), zcfg.get("start_kwh")
    ab = float(zcfg.get("abschlag_eur") or 0)
    if not start or start_kwh is None or current_kwh is None or ab <= 0:
        return None
    try:
        d0 = dt.date.fromisoformat(start)
    except ValueError:
        return None
    now = dt.datetime.fromtimestamp(now or time.time())
    days = (now.date() - d0).days + now.hour / 24
    if days < 7:
        return {"ready": False, "days": max(0, days), "msg": "Noch zu früh – nach einer Woche gibt's eine erste Schätzung."}
    used = float(current_kwh) - float(start_kwh)
    if used < 0:
        return {"ready": False, "days": days, "msg": "Der Zählerstand zu Beginn ist größer als der jetzige – bitte prüfen."}
    try:
        d1 = d0.replace(year=d0.year + 1)
    except ValueError:      # 29. Februar
        d1 = d0 + dt.timedelta(days=365)
    period = (d1 - d0).days
    year_kwh = used / days * period
    gp = float(zcfg.get("grundpreis_eur") or 0)
    cost = year_kwh * float(price_ct) / 100 + gp * 12
    paid = ab * 12
    diff = paid - cost          # > 0: Guthaben, < 0: Nachzahlung
    fit = cost / 12             # passender Abschlag
    return {"ready": True, "days": round(days), "period_days": period, "end": d1.isoformat(),
            "used_kwh": used, "year_kwh": year_kwh, "cost_eur": cost, "paid_eur": paid, "diff_eur": diff,
            "fit_abschlag": fit, "uncertain": days < 60}


def grundlast(samples):
    """Grundlast = was immer läuft: unteres Zehntel der Leistungswerte (W)."""
    vals = sorted(v for v in samples if v is not None and v >= 0)
    if len(vals) < 60:
        return None
    return vals[int(len(vals) * 0.1)]


def grundlast_alarm(now_w, before_w):
    """Dauerhaft deutlich gestiegen? (mind. +25 % UND +30 W)"""
    if now_w is None or before_w is None or before_w <= 0:
        return False
    return now_w >= before_w * 1.25 and now_w - before_w >= 30


def fmt_kwh(v, digits=1):
    if v is None:
        return "–"
    s = f"{v:,.{digits}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")
