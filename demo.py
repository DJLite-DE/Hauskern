# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
demo.py – Demo-Modus: `Hauskern.pyw --demo` zeigt Hauskern mit erfundenen Beispielgeräten.

Zum Ausprobieren ohne eigene Geräte, für Bildschirmfotos (GitHub, Anleitung) und zum Testen der Oberfläche.
• Eigener Datenordner („Hauskern-Demo“) – die echten Einstellungen bleiben unberührt.
• Nichts verbindet sich mit echten Geräten: FRITZ!Box, 3D-Drucker, Wetter und NAS sind nachgebaut.
• Schalten funktioniert (im Demo-Haus), der Druck läuft langsam weiter.
• Handy-Oberfläche: http://<PC>:8771 · PIN 1234
"""
import json
import math
import os
import random
import sys
import threading
import time

ACTIVE = "--demo" in sys.argv
PORT = 8771
PIN = "1234"
_t0 = time.time()


def data_dir(app_name="Hauskern"):
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, app_name + "-Demo")


def prepare(hash_pin, secret=lambda x: x):
    """Vor dem Start: eigenen Datenordner setzen und (einmalig) die Demo-Einstellungen anlegen."""
    d = os.environ.get("HAUSKERN_DATA") or data_dir()
    os.environ["HAUSKERN_DATA"] = d
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "config.json")
    if not os.path.exists(p):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(config(hash_pin, secret), f, ensure_ascii=False, indent=1)
    return d


# --------------------------------------------------------------------------- #
# Das Demo-Haus
# --------------------------------------------------------------------------- #
HOSTS = [  # (Name, MAC, WLAN?, aktiv)
    ("iPhone-Alex", "A4:83:E7:11:22:01", True, True), ("iPhone-Sam", "A4:83:E7:11:22:02", True, True),
    ("Tesla-Model-Y", "4C:FC:AA:10:20:30", True, False), ("Bambu-Lab-X2D", "08:3A:F2:44:55:66", True, True),
    ("Tapo-Eingang", "5C:62:8B:01:02:03", True, True), ("Tapo-Garten", "5C:62:8B:01:02:04", True, True),
    ("Tapo-Wohnzimmer", "5C:62:8B:01:02:05", True, True), ("Gaming-PC", "D8:BB:C1:AA:BB:CC", False, True),
    ("Heimserver", "C8:5A:CF:12:34:56", False, True), ("MacBook-Air", "F0:18:98:21:43:65", True, True),
    ("iPad", "F4:0F:24:77:88:99", True, False), ("Fire-TV-Stick", "74:C2:46:10:11:12", True, True),
    ("Chromecast", "F4:F5:D8:13:14:15", True, False), ("Echo-Dot", "08:84:9D:16:17:18", True, True),
    ("Nest-Mini", "1C:F2:9A:19:1A:1B", True, True), ("Dreame-Roboter", "B0:4A:39:1C:1D:1E", True, True),
    ("Fernseher", "00:1E:A6:1F:20:21", True, True), ("Drucker-Buero", "30:05:5C:22:23:24", True, False),
    ("Shelly-Plug-Kaffee", "C4:5B:BE:25:26:27", True, True), ("Hue-Bridge", "00:17:88:28:29:2A", False, True),
    ("Apple-Watch", "A4:83:E7:2B:2C:2D", True, True), ("Switch-Konsole", "98:B6:E9:2E:2F:30", True, False),
    ("Tablet-Kueche", "8C:F5:A3:31:32:33", True, True), ("Raspberry-Pi", "DC:A6:32:34:35:36", False, True),
    ("Sonos-Bad", "48:A6:B8:37:38:39", True, True), ("Laptop-Arbeit", "3C:22:FB:3A:3B:3C", True, True),
    ("Smartwatch-Sam", "60:AB:67:3D:3E:3F", True, False), ("Kindle", "74:75:48:40:41:42", True, False),
    ("Saugroboter-Dock", "B0:4A:39:43:44:45", True, True), ("Wetterstation", "EC:FA:BC:46:47:48", True, True),
    ("NAS-Backup", "00:11:32:49:4A:4B", False, True), ("Repeater-OG", "2C:91:AB:4C:4D:4E", False, True),
    ("Gast-Handy", "9A:3B:5C:4F:50:51", True, False), ("Steam-Deck", "E8:F4:08:52:53:54", True, True),
]

SMART = [  # (AIN, Name, Produkt, Art, Daten)
    ("11657 0000001", "Schreibtisch", "FRITZ!DECT 200", "switch", {"on": 1, "w": 112.4, "kwh": 186.2}),
    ("11657 0000002", "Waschmaschine", "FRITZ!DECT 210", "switch", {"on": 0, "w": 0.0, "kwh": 412.9}),
    ("11657 0000003", "Rackzilla", "FRITZ!DECT 200", "switch", {"on": 1, "w": 38.6, "kwh": 64.0}),
    ("11657 0000004", "Kaffeemaschine", "FRITZ!DECT 200", "switch", {"on": 0, "w": 0.0, "kwh": 22.3}),
    ("09995 0000005", "Heizung Wohnzimmer", "FRITZ!DECT 301", "hkr", {"ist": 21.0, "soll": 21.5, "bat": 80}),
    ("09995 0000006", "Heizung Bad", "FRITZ!DECT 301", "hkr", {"ist": 22.5, "soll": 22.0, "bat": 64}),
    ("13077 0000007", "Stehlampe", "FRITZ!DECT 500", "lamp", {"on": 1, "lvl": 70}),
    ("11960 0000008", "Stromzähler", "FRITZ!Smart Energy 250", "meter", {"w": 386.0, "kwh": 18432.7}),
]


def config(hash_pin, secret=lambda x: x):
    persons = [{"id": "p_alex", "name": "Alex", "macs": [HOSTS[0][1]], "delay": 10},
               {"id": "p_sam", "name": "Sam", "macs": [HOSTS[1][1]], "delay": 10},
               {"id": "i_auto", "name": "Auto", "macs": [HOSTS[2][1]], "delay": 5, "kind": "item"}]
    import users
    u = users.new_user("Alex", hash_pin(PIN), admin=True)
    return {
        "router": "fritz", "host": "fritz.box", "user": "demo", "password": secret("demo"), "wizard_done": True,
        "interval": 5, "smart_interval": 3, "persons": persons, "price_ct": 35.0,
        "printers": [{"name": "Bambu Lab X2D", "ip": "192.168.178.60", "serial": "DEMO00X2D0001", "code_plain": "demo"}],
        "weather": {"enabled": True, "mode": "manual", "name": "Musterstadt", "lat": 51.17, "lon": 7.08, "alerts": False},
        "web_enabled": True, "web_port": PORT, "web_users": [u], "tray": False, "tray_hint_shown": True,
        "backup": {"enabled": False, "time": "03:30", "extra_dir": "", "pi_pull": False},
        "calls": {"enabled": False, "last_id": 0}, "demo": True,
        "nas": {"data": {"uuid": "demo-daten", "mount": "/srv/hauskern/daten", "name": "WD Red Plus 6 TB", "fs": "ext4"},
                "backup": {"uuid": "demo-sicherung", "mount": "/srv/hauskern/sicherung", "name": "Seagate IronWolf 4 TB",
                           "fs": "ext4"},
                "folders": [dict(f) for f in DEMO_FOLDERS],
                "mirror": {"enabled": True, "time": "03:30", "mode": "wichtig", "trash_days": 30,
                           "last": {"ts": int(time.time()) - 6 * 3600, "ok": True, "msg": "", "files": 43516, "bytes": 531e9,
                                    "copied": 214, "copied_bytes": 3.2e9, "trashed": 3, "errors": 0, "folders": {}}},
                "sleep_min": 20, "share_user": "nas", "share_pw": "demo", "workgroup": "WORKGROUP"},
    }


DEMO_FOLDERS = [
    {"id": "fotos", "icon": "📸", "name": "Fotos", "info": "Die Bilder vom iPhone", "share": True, "readonly": False,
     "backup": True, "size": 412_000_000_000, "count": 38214},
    {"id": "familie", "icon": "🏡", "name": "Familie", "info": "Gemeinsame Dateien für alle im Haus", "share": True,
     "readonly": False, "backup": True, "size": 23_400_000_000, "count": 5120},
    {"id": "sicherungen", "icon": "💾", "name": "Sicherungen", "info": "Hauskern- und PC-Sicherungen", "share": True,
     "readonly": False, "backup": True, "size": 96_000_000_000, "count": 182},
    {"id": "kameras", "icon": "🎥", "name": "Kameras", "info": "Aufnahmen und Zeitraffer – ersetzbar, darum ohne Kopie",
     "share": False, "readonly": False, "backup": False, "size": 61_000_000_000, "count": 940},
    {"id": "bestand", "icon": "🗄", "name": "Bestehende Daten", "path": "", "info": "Was schon auf der Platte lag",
     "share": True, "readonly": True, "backup": False, "size": 2_100_000_000_000, "count": 81022},
]


def _wave(period, lo, hi, phase=0.0):
    return lo + (hi - lo) * (0.5 + 0.5 * math.sin((time.time() - _t0) / period * 2 * math.pi + phase))


# --------------------------------------------------------------------------- #
# FRITZ!Box-Nachbau
# --------------------------------------------------------------------------- #
class DemoFritz:
    def __init__(self, host="fritz.box", user="", password="", *a, **k):
        self.host = host
        self.state = {ain: dict(d) for ain, _n, _p, _k, d in SMART}

    def connect(self):
        return True

    def overview(self):
        return {"model": "FRITZ!Box 6690 Cable", "firmware": "8.03", "uptime": 12 * 86400 + 5 * 3600,
                "access": "Kabel", "link_status": "Up", "max_down": 1_000_000_000, "max_up": 50_000_000,
                "online": True, "ext_ip": "203.0.113.42", "wan_uptime": 3 * 86400 + 7200,
                "rate_down": _wave(40, 0.4e6, 6.5e6) + random.random() * 4e5, "rate_up": _wave(55, 0.1e6, 1.1e6, 1)}

    def hosts(self):
        out = []
        for i, (n, mac, wl, act) in enumerate(HOSTS):
            out.append({"name": n, "ip": f"192.168.178.{20 + i}", "mac": mac, "active": act,
                        "iface": "802.11" if wl else "Ethernet", "port": "" if wl else "LAN 1",
                        "speed": "" if not act else ("866" if wl else "1000"), "guest": n == "Gast-Handy"})
        return out

    def wlans(self):
        return [{"index": 1, "ssid": "Hauskern-WLAN", "enabled": True, "status": "Up", "channel": 6, "standard": "ax",
                 "band": "2,4 GHz", "clients": 9},
                {"index": 2, "ssid": "Hauskern-WLAN", "enabled": True, "status": "Up", "channel": 44, "standard": "ax",
                 "band": "5 GHz", "clients": 14},
                {"index": 3, "ssid": "Hauskern-Gast", "enabled": False, "status": "Disabled", "channel": 6,
                 "standard": "n", "band": "2,4 GHz", "clients": 0}]

    def mesh(self):
        boxes = [{"name": "fritz.box", "model": "FRITZ!Box 6690 Cable", "role": "Mesh Master", "mac": "3C:A6:2F:00:00:01",
                  "uid": "m1"},
                 {"name": "Repeater-OG", "model": "FRITZ!Box 7530 AX", "role": "Mesh Repeater", "mac": "2C:91:AB:4C:4D:4E",
                  "uid": "m2"}]
        mp = {}
        for i, (n, mac, wl, act) in enumerate(HOSTS):
            if act:
                ap = boxes[i % 3 == 2][ "name"] if wl else "fritz.box"
                mp[mac] = {"ap": ap, "model": "", "via": ("5 GHz" if i % 2 else "2,4 GHz") if wl else "LAN",
                           "rate": 866000 if wl else 1000000}
        return boxes, mp

    def smarthome(self):
        import fritz_api
        return fritz_api.parse_devicelist(self._xml())

    def _xml(self):
        parts = ["<devicelist>"]
        for ain, name, prod, kind, _ in SMART:
            s = self.state[ain]
            fb = {"switch": "35712", "hkr": "320", "lamp": "237572", "meter": "640"}[kind]
            x = f'<device identifier="{ain}" functionbitmask="{fb}" productname="{prod}"><present>1</present><name>{name}</name>'
            if kind == "switch":
                w = s["w"] if s["on"] else 0
                if s["on"]:
                    w = s["w"] + random.uniform(-2.5, 2.5)
                x += (f"<switch><state>{s['on']}</state></switch><powermeter><power>{int(w * 1000)}</power>"
                      f"<energy>{int(s['kwh'] * 1000)}</energy></powermeter><temperature><celsius>215</celsius></temperature>")
            elif kind == "meter":
                w = s["w"] + random.uniform(-40, 60)
                s["kwh"] += w / 1000 / 3600 * 10
                x += f"<powermeter><power>{int(w * 1000)}</power><energy>{int(s['kwh'] * 1000)}</energy></powermeter>"
            elif kind == "hkr":
                x += (f"<temperature><celsius>{int(s['ist'] * 10)}</celsius></temperature><hkr><tist>{int(s['ist'] * 2)}</tist>"
                      f"<tsoll>{int(s['soll'] * 2)}</tsoll><battery>{s['bat']}</battery><batterylow>0</batterylow>"
                      "<windowopenactiv>0</windowopenactiv></hkr>")
            else:
                x += (f"<simpleonoff><state>{s['on']}</state></simpleonoff><levelcontrol><level>{int(s['lvl'] * 2.55)}</level>"
                      f"<levelpercentage>{s['lvl']}</levelpercentage></levelcontrol>")
            parts.append(x + "</device>")
        return "".join(parts) + "</devicelist>"

    def _dev(self, dev):
        return self.state.get(dev["ain"] if isinstance(dev, dict) else dev)

    def toggle(self, dev):
        s = self._dev(dev)
        s["on"] = 0 if s.get("on") else 1

    def set_switch(self, dev, on):
        self._dev(dev)["on"] = 1 if on else 0

    def set_level(self, ain, pct):
        s = self._dev(ain)
        s["lvl"], s["on"] = int(pct), 1 if pct else 0

    def set_thermostat(self, ain, value):
        if not isinstance(value, str):
            self._dev(ain)["soll"] = float(value)

    def wake(self, mac):
        return True

    def set_wlan(self, index, enable):
        return True

    def wlan_details(self, index):
        w = next(x for x in self.wlans() if x["index"] == index)
        return dict(w, password="demo-passwort", beacon="11i", security="WPA")

    def set_wlan_password(self, index, password):
        return True

    def call_list(self, max_calls=60):
        return []

    def energy_stats(self, ain):
        from fritz_api import FritzError
        raise FritzError("Im Demo-Modus gibt es keine FRITZ!Box-Statistik")


# --------------------------------------------------------------------------- #
# 3D-Drucker-Nachbau (Bambu Lab X2D mit AMS 2 Pro)
# --------------------------------------------------------------------------- #
def make_printer_class(base):
    class DemoPrinter(base):
        def start(self):
            self.connected, self.error = True, ""
            self._paused = False
            self._fill()
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()

        def _loop(self):
            while not self._stop.wait(3):
                self._fill()
                self._emit()

        def _fill(self):
            pct = min(99, 63 + int((time.time() - _t0) / 90))
            st = "PAUSE" if getattr(self, "_paused", False) else "RUNNING"
            trays = [("PLA", "1D1D1FFF", 78), ("PETG", "F4F4F2FF", 41), ("PLA", "2F6FE0FF", 90), ("TPU", "E2463CFF", 12)]
            self.raw = {"gcode_state": st, "mc_percent": pct, "mc_remaining_time": max(1, int(72 * (100 - pct) / 37)),
                        "layer_num": int(290 * pct / 100), "total_layer_num": 290,
                        "subtask_name": "Rackzilla Seitenwand", "nozzle_temper": 220 + random.uniform(-.6, .6),
                        "nozzle_target_temper": 220, "bed_temper": 65 + random.uniform(-.3, .3), "bed_target_temper": 65,
                        "chamber_temper": 34, "lights_report": [{"node": "chamber_light", "mode": "on"}],
                        "ams": {"tray_now": "2", "ams": [{"id": "0", "humidity": "4", "humidity_raw": "18", "temp": "26.5",
                                                          "dry_time": 0, "tray": [
                            {"id": str(i), "tray_type": t, "tray_color": c, "remain": r, "tray_weight": "1000",
                             "tray_sub_brands": "Bambu " + t + (" Basic" if t == "PLA" else ""), "tag_uid": "A1B2C3D4"}
                            for i, (t, c, r) in enumerate(trays)]}]}}

        def stop(self):
            self._stop.set()

        def publish(self, obj):
            cmd = (obj.get("print") or {}).get("command")
            if cmd == "pause":
                self._paused = True
            elif cmd == "resume":
                self._paused = False

        def request_full(self):
            self._emit()
    return DemoPrinter


# --------------------------------------------------------------------------- #
# Wetter, NAS
# --------------------------------------------------------------------------- #
def weather_fetch(lat, lon):
    now = time.time()
    h0 = now - now % 3600
    hourly = [{"ts": h0 + i * 3600, "temp": round(4 + 3 * math.sin((i - 10) / 24 * 2 * math.pi), 1),
               "prob": [10, 20, 40, 60, 30][i % 5], "precip": 0.2 if i % 5 == 3 else 0.0, "code": [3, 3, 61, 3, 2][i % 5]}
              for i in range(-6, 72)]
    lt = time.localtime(now)
    d0 = time.mktime(lt[:3] + (0, 0, 0, 0, 0, -1))
    daily = [{"ts": d0 + i * 86400, "code": [3, 61, 2, 1, 71, 3, 2][i], "max": [6, 5, 8, 9, 2, 4, 7][i],
              "min": [1, 2, 3, 1, -2, -1, 2][i], "rain": [0.4, 4.2, 0, 0, 1.1, 0.2, 0][i],
              "prob": [20, 80, 10, 5, 60, 30, 10][i], "sunrise": "07:58", "sunset": "16:29", "gusts": 28} for i in range(7)]
    cur = {"temp": 4.2, "feels": 1.6, "hum": 86, "precip": 0.0, "code": 3, "wind": 12, "gusts": 26,
           "day": 7 <= lt.tm_hour < 17, "time": now, "raining": False, "rain_soon": False}
    for i, dd_ in enumerate(daily):
        dd_["uv"] = [1, 1, 2, 3, 1, 1, 2][i]
    minutely = [{"ts": now - now % 900 + i * 900, "mm": [0.0, 0.0, 0.3, 0.6, 0.2, 0.0, 0.0, 0.0][i]} for i in range(8)]
    air = {"european_aqi": 34, "pm10": 14.0, "pm2_5": 8.0, "pollen": {"Erle": 12.0, "Birke": 3.0}}
    return {"current": cur, "hourly": hourly, "daily": daily, "fetched": now, "minutely": minutely, "air": air}


DISKS = [
    {"id": "demo:sys", "dev": "/dev/nvme0n1", "name": "Samsung PM981 256 GB", "size": 256e9, "kind": "NVMe", "conn": "NVMe",
     "serial": "S4D…21", "system": True,
     "parts": [{"name": "nvme0n1p2", "fs": "ext4", "label": "", "uuid": "demo-sys", "mount": "/", "size": 250e9,
                "free": 188e9, "used": 62e9}],
     "values": {"temp": 38, "hours": 14200, "life": 93, "passed": True, "source": "smartctl"}},
    {"id": "demo:daten", "dev": "/dev/sda", "name": "WD Red Plus 6 TB", "size": 6e12, "kind": "HDD", "conn": "SATA",
     "serial": "WD-…7Q", "system": False,
     "parts": [{"name": "sda1", "fs": "ext4", "label": "Daten", "uuid": "demo-daten", "mount": "/srv/hauskern/daten",
                "size": 6e12, "free": 3.31e12, "used": 2.69e12}],
     "values": {"temp": 36, "hours": 9800, "realloc": 0, "pending": 0, "passed": True, "source": "smartctl"}},
    {"id": "demo:sich", "dev": "/dev/sdb", "name": "Seagate IronWolf 4 TB", "size": 4e12, "kind": "HDD", "conn": "USB",
     "serial": "ZW…3K", "system": False,
     "parts": [{"name": "sdb1", "fs": "ext4", "label": "Sicherung", "uuid": "demo-sicherung",
                "mount": "/srv/hauskern/sicherung", "size": 4e12, "free": 3.42e12, "used": 0.58e12}],
     "values": {"temp": 41, "hours": 31500, "realloc": 2, "pending": 0, "passed": True, "crc": 0, "source": "smartctl"}},
    {"id": "demo:alt", "dev": "/dev/sdc", "name": "Toshiba 1 TB", "size": 1e12, "kind": "HDD", "conn": "USB",
     "serial": "", "system": False,
     "parts": [{"name": "sdc1", "fs": "ntfs", "label": "Alt", "uuid": "demo-alt", "mount": "", "size": 1e12,
                "free": None, "used": None}],
     "values": {}},
]
USAGE = {"/srv/hauskern/daten": (6e12, 2.69e12, 3.31e12), "/srv/hauskern/sicherung": (4e12, 0.58e12, 3.42e12)}


def patch_nas(nas_mod):
    import disks as D
    import shutil as _sh

    for d in DISKS:
        d["size_text"] = D.fmt_size(d["size"])
        d["health"] = D.evaluate(d["values"], d["kind"])
    real_usage = _sh.disk_usage

    def usage(p):
        u = USAGE.get(str(p))
        if u:
            return _sh._ntuple_diskusage(int(u[0]), int(u[1]), int(u[2]))
        return real_usage(p)

    class _Sh:  # nur die Platten-Belegung wird für die Demo-Platten erfunden
        def __getattr__(self, k):
            return usage if k == "disk_usage" else getattr(_sh, k)

    nas_mod.shutil = _Sh()
    N = nas_mod.Nas

    def rescan(self, force=False):
        self.disks, self.disks_t = [dict(d) for d in DISKS], time.time()
        return self.disks

    N.rescan = rescan
    N.platform = lambda self: "server"
    N.mounted = lambda self, role: True
    N.refresh_smart = lambda self: (True, "Gesundheit gelesen (Demo)")
    N.app_host = lambda self: "heimserver"
    nas_mod.helper_send = lambda op, args=None, helper_dir=None, wait=90: (True, "Im Demo-Modus nur gespielt 🙂", {})


def install(g):
    """Im Hauptmodul (globals g) die echten Anschlüsse gegen das Demo-Haus tauschen."""
    import weather
    import wxalerts
    import nas
    g["FritzClient"] = DemoFritz
    g["BambuPrinter"] = make_printer_class(g["BambuPrinter"])
    weather.fetch = weather_fetch
    weather.locate_auto = lambda: {"name": "Musterstadt", "lat": 51.17, "lon": 7.08}
    wxalerts.fetch = lambda lat, lon: []
    patch_nas(nas)
