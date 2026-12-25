# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
weather.py – Wetter über Open-Meteo (kostenlos, ohne Konto/Schlüssel).

  locate_auto()        -> {"name", "lat", "lon"}  Standort grob aus der öffentlichen IP (Stadt-genau)
  search(name)         -> [{"name", "lat", "lon", "region"}]  Ortssuche für die manuelle Eingabe
  fetch(lat, lon)      -> {"current": {...}, "hourly": [...], "daily": [...]}
  describe(code)       -> ("Leichter Regen", "🌦")

Hinweis zur Veröffentlichung: Open-Meteo ist für nicht-kommerzielle Nutzung frei.
"""
import json
import time
import urllib.parse
import urllib.request

FORECAST = "https://api.open-meteo.com/v1/forecast"
AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"   # Luftqualität + Pollen (gleicher Anbieter)
GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"
IP_SERVICES = [  # (URL, Feld Breite, Feld Länge, Feld Stadt) – der Reihe nach probiert
    ("https://free.freeipapi.com/api/json", "latitude", "longitude", "cityName"),
    ("https://ipwho.is/", "latitude", "longitude", "city"),
    ("https://get.geojs.io/v1/ip/geo.json", "latitude", "longitude", "city"),
    ("https://ipapi.co/json/", "latitude", "longitude", "city"),
]
UA = {"User-Agent": "Hauskern (lokale Smart-Home-App)"}


class WeatherError(Exception):
    pass


def _get(url, timeout=12):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        raise WeatherError(f"nicht erreichbar ({getattr(e, 'reason', e)})")


def locate_auto():
    errs = []
    for url, la, lo, city in IP_SERVICES:
        try:
            d = _get(url, 8)
            lat, lon = float(d[la]), float(d[lo])
            if lat or lon:
                return {"name": d.get(city) or "Mein Standort", "lat": round(lat, 3), "lon": round(lon, 3)}
        except (WeatherError, KeyError, TypeError, ValueError) as e:
            errs.append(f"{urllib.parse.urlparse(url).hostname}: {e}")
    raise WeatherError("Standort automatisch nicht ermittelbar – bitte im Wetter-Fenster einen Ort wählen "
                       f"({'; '.join(errs)[:200]})")


def search(name, count=8):
    q = urllib.parse.urlencode({"name": name.strip(), "count": count, "language": "de", "format": "json"})
    d = _get(f"{GEOCODE}?{q}")
    out = []
    for r in d.get("results") or []:
        region = ", ".join(x for x in (r.get("admin1"), r.get("country")) if x)
        out.append({"name": r.get("name", "?"), "lat": round(r["latitude"], 3), "lon": round(r["longitude"], 3),
                    "region": region})
    return out


CODES = {
    0: ("Klar", "☀️", "🌙"), 1: ("Überwiegend klar", "🌤️", "🌙"), 2: ("Teilweise bewölkt", "⛅", "☁️"),
    3: ("Bedeckt", "☁️", "☁️"), 45: ("Nebel", "🌫️", "🌫️"), 48: ("Reifnebel", "🌫️", "🌫️"),
    51: ("Leichter Nieselregen", "🌦️", "🌧️"), 53: ("Nieselregen", "🌦️", "🌧️"), 55: ("Starker Nieselregen", "🌧️", "🌧️"),
    56: ("Gefrierender Niesel", "🌧️", "🌧️"), 57: ("Gefrierender Niesel", "🌧️", "🌧️"),
    61: ("Leichter Regen", "🌦️", "🌧️"), 63: ("Regen", "🌧️", "🌧️"), 65: ("Starker Regen", "🌧️", "🌧️"),
    66: ("Gefrierender Regen", "🌧️", "🌧️"), 67: ("Gefrierender Regen", "🌧️", "🌧️"),
    71: ("Leichter Schneefall", "🌨️", "🌨️"), 73: ("Schneefall", "🌨️", "🌨️"), 75: ("Starker Schneefall", "❄️", "❄️"),
    77: ("Schneegriesel", "🌨️", "🌨️"), 80: ("Regenschauer", "🌦️", "🌧️"), 81: ("Regenschauer", "🌧️", "🌧️"),
    82: ("Heftige Schauer", "⛈️", "⛈️"), 85: ("Schneeschauer", "🌨️", "🌨️"), 86: ("Schneeschauer", "🌨️", "🌨️"),
    95: ("Gewitter", "⛈️", "⛈️"), 96: ("Gewitter mit Hagel", "⛈️", "⛈️"), 99: ("Gewitter mit Hagel", "⛈️", "⛈️"),
}
RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
SNOW_CODES = {71, 73, 75, 77, 85, 86}


def describe(code, day=True):
    t, d, n = CODES.get(int(code or 0), ("–", "🌡️", "🌡️"))
    return t, (d if day else n)


def _ts(s):
    return time.mktime(time.strptime(s, "%Y-%m-%dT%H:%M" if "T" in s else "%Y-%m-%d"))


def fetch(lat, lon):
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 7,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,"
                   "wind_speed_10m,wind_gusts_10m,wind_direction_10m,surface_pressure,is_day",
        "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
                 "precipitation_probability_max,sunrise,sunset,wind_gusts_10m_max,uv_index_max",
        "minutely_15": "precipitation", "forecast_minutely_15": 8,   # Regen-Vorschau: die nächsten 2 Stunden
    })
    try:
        d = _get(f"{FORECAST}?{q}")
    except WeatherError as e:
        raise WeatherError(f"Wetterdienst Open-Meteo {e} – neuer Versuch in 2 Minuten")
    try:
        c = d["current"]
        cur = {"temp": c["temperature_2m"], "feels": c.get("apparent_temperature"), "hum": c.get("relative_humidity_2m"),
               "precip": c.get("precipitation") or 0.0, "code": c.get("weather_code", 0), "wind": c.get("wind_speed_10m"),
               "gusts": c.get("wind_gusts_10m"), "dir": c.get("wind_direction_10m"), "press": c.get("surface_pressure"), "day": bool(c.get("is_day", 1)), "time": _ts(c["time"])}
        h = d["hourly"]
        hourly = [{"ts": _ts(t), "temp": h["temperature_2m"][i], "prob": (h.get("precipitation_probability") or [None] * 999)[i],
                   "precip": h["precipitation"][i], "code": h["weather_code"][i]} for i, t in enumerate(h["time"])]
        dd = d["daily"]
        daily = [{"ts": _ts(t), "code": dd["weather_code"][i], "max": dd["temperature_2m_max"][i],
                  "min": dd["temperature_2m_min"][i], "rain": dd["precipitation_sum"][i],
                  "prob": (dd.get("precipitation_probability_max") or [None] * 99)[i],
                  "sunrise": dd["sunrise"][i][-5:], "sunset": dd["sunset"][i][-5:],
                  "gusts": (dd.get("wind_gusts_10m_max") or [None] * 99)[i],
                  "uv": (dd.get("uv_index_max") or [None] * 99)[i]} for i, t in enumerate(dd["time"])]
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise WeatherError(f"unerwartete Antwort ({e})")
    cur["raining"] = cur["code"] in RAIN_CODES or cur["precip"] > 0.1
    now = time.time()
    nxt = [x for x in hourly if now - 3600 < x["ts"] <= now + 3600]
    cur["rain_soon"] = any((x["prob"] or 0) >= 60 or x["code"] in RAIN_CODES for x in nxt)
    mm = []
    try:  # Regen in 15-Minuten-Schritten – fehlt es, gibt es nur keine Vorschau
        m = d.get("minutely_15") or {}
        mm = [{"ts": _ts(t), "mm": float(m["precipitation"][i] or 0)} for i, t in enumerate(m.get("time") or [])]
    except (KeyError, IndexError, TypeError, ValueError):
        mm = []
    return {"current": cur, "hourly": hourly, "daily": daily, "fetched": now, "minutely": mm,
            "air": _air_cached(lat, lon)}


# --------------------------------------------------------------------------- #
# Luftqualität, Pollen, Regen-Vorschau, Haus-Tipps
# --------------------------------------------------------------------------- #
POLLEN = [("alder_pollen", "Erle"), ("birch_pollen", "Birke"), ("grass_pollen", "Gräser"),
          ("mugwort_pollen", "Beifuß"), ("ragweed_pollen", "Ambrosia"), ("olive_pollen", "Olive")]


_AIR = {"key": None, "t": 0.0, "v": {}}


def _air_cached(lat, lon, max_age=3600):
    """Luft/Pollen ändern sich langsam: höchstens einmal pro Stunde nachfragen (schont den Dienst und den Akku am Handy)."""
    key = (round(lat, 2), round(lon, 2))
    now = time.time()
    if _AIR["key"] == key and now - _AIR["t"] < max_age and _AIR["v"]:
        return _AIR["v"]
    v = fetch_air(lat, lon)
    if v or _AIR["key"] != key:   # bei Ausfall den alten Wert behalten (gleicher Ort)
        _AIR.update(key=key, t=now, v=v)
    elif _AIR["v"]:
        _AIR["t"] = now - max_age + 300   # in 5 Minuten erneut versuchen
        return _AIR["v"]
    return v


def fetch_air(lat, lon):
    """Luftqualität (EAQI) und Pollen. Fällt der Dienst aus oder gibt es im Winter keine Pollen, bleibt es leer –
    das Wetter selbst ist davon nie betroffen."""
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": "auto",
        "current": "european_aqi,pm10,pm2_5," + ",".join(k for k, _ in POLLEN)})
    try:
        c = _get(f"{AIR}?{q}", 10).get("current") or {}
    except WeatherError:
        return {}
    out = {}
    for key in ("european_aqi", "pm10", "pm2_5"):
        if c.get(key) is not None:
            out[key] = c[key]
    pol = {name: c[k] for k, name in POLLEN if c.get(k) is not None and c[k] > 0}
    if pol:
        out["pollen"] = pol
    return out


def aqi_label(v):
    """Europäischer Luftqualitätsindex → (Wort, Farbe)."""
    if v is None:
        return "", ""
    for top, txt, col in ((20, "sehr gut", "#3ddc84"), (40, "gut", "#8be08b"), (60, "mäßig", "#ffcc33"),
                          (80, "schlecht", "#ff9a3c"), (100, "sehr schlecht", "#ff5a4d")):
        if v <= top:
            return txt, col
    return "extrem schlecht", "#b45cff"


def pollen_label(v):
    """Pollen pro m³ → Stufe 1–4 mit Wort (grobe Einteilung, orientiert an gängigen Pollenflug-Skalen)."""
    if v is None or v < 1:
        return 0, "keine"
    for top, lvl, txt in ((10, 1, "gering"), (50, 2, "mäßig"), (200, 3, "hoch")):
        if v <= top:
            return lvl, txt
    return 4, "sehr hoch"


def rain_preview(minutely, now=None):
    """Kurzer Satz zum Regen der nächsten zwei Stunden ('' wenn nichts zu sagen ist)."""
    now = now or time.time()
    pts = [x for x in (minutely or []) if x["ts"] >= now - 900]
    if not pts:
        return ""
    wet = [x for x in pts if x["mm"] >= 0.1]
    if not wet:
        return "Die nächsten 2 Stunden bleibt es trocken."
    first = wet[0]
    mins = max(0, round((first["ts"] - now) / 60))
    if mins <= 5:
        dry = next((x for x in pts if x["ts"] > first["ts"] and x["mm"] < 0.1), None)
        if dry:
            return f"Es regnet – voraussichtlich trocken ab {time.strftime('%H:%M', time.localtime(dry['ts']))} Uhr."
        return "Es regnet – und die nächsten 2 Stunden bleibt es nass."
    return f"Regen beginnt in etwa {mins} Minuten ({time.strftime('%H:%M', time.localtime(first['ts']))} Uhr)."


def house_tips(cur, today, air=None, minutely=None):
    """Praktische Hinweise fürs Haus aus den Wetterdaten (kurze Sätze, höchstens vier)."""
    tips = []
    if cur.get("temp") is not None and cur["temp"] <= 1 and today and today.get("min") is not None and today["min"] <= 0:
        tips.append("🧊 Frostgefahr – Auto-Scheiben, Wasserhähne draußen und Pflanzen schützen.")
    if today and (today.get("max") or 0) >= 28:
        tips.append("☀️ Heißer Tag – tagsüber Rollläden zu, abends und nachts lüften.")
    elif today and (99 if today.get("max") is None else today["max"]) < 8 and cur.get("hum") is not None:
        tips.append("🔥 Kalter Tag – Heizung läuft; kurz stoßlüften statt Fenster kippen.")
    if (cur.get("gusts") or 0) >= 60:
        tips.append("🌬️ Sturmböen – Sonnenschirm, Gartenmöbel und Fenster sichern.")
    if cur.get("rain_soon") or cur.get("raining") or any(x["mm"] >= 0.1 for x in (minutely or [])[:8]):
        tips.append("☂️ Regen im Anmarsch – Fenster zu, Wäsche nicht draußen lassen.")
    elif (cur.get("hum") or 0) >= 85:
        tips.append("💧 Draußen sehr feucht – Wäsche trocknet drinnen besser, danach lüften.")
    if (today or {}).get("uv") is not None and today["uv"] >= 6:
        tips.append(f"🧴 UV-Index {round(today['uv'])} – Sonnenschutz nicht vergessen.")
    a = (air or {}).get("european_aqi")
    if a is not None and a > 60:
        tips.append("😷 Luftqualität schlecht – Fenster nur kurz öffnen, draußen Anstrengung meiden.")
    if (air or {}).get("pollen") and max(air["pollen"].values()) >= 50:
        tips.append("🌼 Starker Pollenflug – abends lüften, Wäsche besser nicht draußen trocknen.")
    return tips[:4]
