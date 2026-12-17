# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
disks.py – alle Festplatten und SSDs des Rechners mit ihrer Gesundheit, verständlich erklärt.

    scan()               → [Platte, …]   (je Platte: Name, Größe, Art, Anschluss, Partitionen, Werte, Bewertung)
    evaluate(werte, art) → {"status": "gut"|"beobachten"|"kritisch"|"unbekannt", "title", "reasons": [...]}

Linux (Heimserver): Liste aus „lsblk“, Gesundheitswerte aus den SMART-Dateien in /var/lib/hauskern, die der
kleine Systemdienst aus install.sh alle 6 Stunden schreibt (schlafende Platten weckt er dafür nicht auf).

Windows (PC): „Get-PhysicalDisk“ ohne Admin-Rechte. Die genauen Werte (Temperatur, Betriebsstunden, Lesefehler)
gibt Windows nur mit Admin-Rechten heraus – dafür gibt es „Genau prüfen“, das einmal die Windows-Abfrage
(Benutzerkontensteuerung) zeigt und das Ergebnis eine Woche lang merkt. Ist „smartmontools“ installiert, nimmt
Hauskern dessen Werte (die kommen auch durch viele USB-Gehäuse durch).
"""
import json
import os
import re
import subprocess
import time

SMART_DIR = "/var/lib/hauskern"
SMART_MAX_AGE = 8 * 86400       # schlafende Platten werden nicht geweckt → ältere Werte sind normal
ADMIN_MAX_AGE = 7 * 86400
HDD_TEMP_WARN, HDD_TEMP_BAD = 50, 58
SSD_TEMP_WARN, SSD_TEMP_BAD = 65, 75
OLD_HOURS = 50_000               # ≈ 5,7 Jahre Dauerbetrieb
LIFE_WARN, LIFE_BAD = 25, 10

STATUS_ORDER = {"kritisch": 3, "beobachten": 2, "unbekannt": 1, "gut": 0}
STATUS_TITLE = {"gut": "Gesund", "beobachten": "Im Blick behalten", "kritisch": "Bitte handeln",
                "unbekannt": "Keine Werte"}


# --------------------------------------------------------------------------- #
# Hilfen
# --------------------------------------------------------------------------- #
def fmt_size(b):
    """1000er-Schritte wie auf der Verpackung („6 TB“, nicht „5,46 TiB“)."""
    if b is None:
        return "–"
    for unit, f in (("TB", 1e12), ("GB", 1e9), ("MB", 1e6)):
        if b >= f * 0.95:
            v = b / f
            s = f"{v:.1f}" if v < 10 else f"{v:.0f}"
            if s.endswith(".0"):
                s = s[:-2]
            return s.replace(".", ",") + " " + unit
    return f"{b / 1e3:.0f} KB"


def fmt_hours(h):
    if h is None:
        return ""
    if h < 48:
        return f"{h} Stunden"
    d = h / 24
    if d < 60:
        return f"{d:.0f} Tage"
    y = d / 365
    if y < 1:
        return f"{d / 30.4:.0f} Monate"
    return f"{y:.1f} Jahre".replace(".", ",")


def mask_serial(s):
    s = (s or "").strip()
    return ("…" + s[-4:]) if len(s) > 4 else s


def _run(cmd, timeout=15, **kw):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return -1, ""


def _int(v):
    try:
        return int(v) if v is not None and v != "" else None
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- #
# SMART (smartctl -j) → einheitliche Werte
# --------------------------------------------------------------------------- #
def _attr(table, *ids):
    for a in table or []:
        if a.get("id") in ids:
            return a
    return None


def _raw(table, *ids):
    a = _attr(table, *ids)
    if not a:
        return None
    raw = a.get("raw") or {}
    v = raw.get("value")
    if v is None:
        return None
    if a.get("id") in (194, 190):  # Temperatur: im Rohwert stecken oft noch Min/Max in den oberen Bytes
        return int(v) & 0xFF
    if a.get("id") == 9 and v > 1_000_000:  # manche Hersteller packen Minuten dazu
        return int(v) & 0xFFFFFFFF
    return int(v)


def parse_smartctl(j):
    """smartctl -j -a/-H -A -i → einheitliche Werte (fehlende = None)."""
    out = {"source": "smartctl", "passed": None, "temp": None, "hours": None, "realloc": None, "pending": None,
           "uncorrectable": None, "crc": None, "life": None, "media_err": None, "starts": None,
           "model": (j.get("model_name") or j.get("model_family") or "").strip(),
           "serial": (j.get("serial_number") or "").strip(),
           "rotation": j.get("rotation_rate")}
    st = j.get("smart_status")
    if isinstance(st, dict) and "passed" in st:
        out["passed"] = bool(st["passed"])
    t = j.get("temperature")
    if isinstance(t, dict) and t.get("current") is not None:
        out["temp"] = _int(t["current"])
    pot = j.get("power_on_time")
    if isinstance(pot, dict) and pot.get("hours") is not None:
        out["hours"] = _int(pot["hours"])
    nv = j.get("nvme_smart_health_information_log")
    if isinstance(nv, dict):
        if nv.get("percentage_used") is not None:
            out["life"] = max(0, 100 - int(nv["percentage_used"]))
        out["media_err"] = _int(nv.get("media_errors"))
        out["hours"] = out["hours"] if out["hours"] is not None else _int(nv.get("power_on_hours"))
        if out["temp"] is None and nv.get("temperature") is not None:
            out["temp"] = _int(nv["temperature"])
        spare, thr = nv.get("available_spare"), nv.get("available_spare_threshold")
        if spare is not None and thr is not None and spare <= thr:
            out["passed"] = False
        if nv.get("critical_warning"):
            out["passed"] = False
        return out
    table = (j.get("ata_smart_attributes") or {}).get("table") or []
    out["realloc"] = _raw(table, 5)
    out["pending"] = _raw(table, 197)
    out["uncorrectable"] = _raw(table, 198, 187)
    out["crc"] = _raw(table, 199)
    out["starts"] = _raw(table, 4)
    if out["hours"] is None:
        out["hours"] = _raw(table, 9)
    if out["temp"] is None:
        out["temp"] = _raw(table, 194, 190)
    for i in (231, 233, 202, 177, 169):  # „Lebensdauer übrig“ – je SSD-Hersteller ein anderes Feld
        a = _attr(table, i)
        if a and a.get("value") is not None and 0 <= int(a["value"]) <= 100:
            out["life"] = int(a["value"])
            break
    for a in table:  # ein Wert unter seiner Schwelle = die Platte meldet selbst „Ausfall droht“
        w = a.get("when_failed")
        if w and w != "" and w != "-":
            out["passed"] = False
            out.setdefault("failed_attr", a.get("name", ""))
    return out


def evaluate(v, kind="HDD"):
    """Werte → Ampel mit Begründungen in einfachen Worten."""
    if not v or all(v.get(k) is None for k in ("passed", "temp", "hours", "realloc", "pending", "life", "media_err")):
        return {"status": "unbekannt", "title": STATUS_TITLE["unbekannt"], "reasons": []}
    only_passed = v.get("passed") is not None and all(v.get(k) is None for k in ("temp", "hours", "realloc", "pending", "life", "media_err"))
    ssd = kind in ("SSD", "NVMe")
    R = []  # (stufe, text)

    if v.get("passed") is False:
        R.append(("kritisch", "Die Platte meldet selbst, dass sie bald ausfallen kann. Daten sichern und tauschen."))
    bad = (v.get("pending") or 0) + (v.get("uncorrectable") or 0) + (v.get("media_err") or 0)
    if bad > 0:
        R.append(("kritisch", f"{bad} Stellen lassen sich nicht mehr sicher lesen. Wichtige Daten jetzt sichern."))
    rl = v.get("realloc")
    if rl is not None and rl >= 100:
        R.append(("kritisch", f"Schon {rl} defekte Stellen ersetzt – die Platte verschleißt sichtbar."))
    elif rl:
        R.append(("beobachten", f"{rl} defekte Stelle{'n' if rl != 1 else ''} wurde{'n' if rl != 1 else ''} "
                                "automatisch ersetzt. Kommt das öfter vor, die Platte tauschen."))
    life = v.get("life")
    if life is not None and life <= LIFE_BAD:
        R.append(("kritisch", f"Nur noch {life} % Lebensdauer übrig."))
    elif life is not None and life <= LIFE_WARN:
        R.append(("beobachten", f"Noch {life} % Lebensdauer übrig – kein Grund zur Eile."))
    t = v.get("temp")
    tw, tb = (SSD_TEMP_WARN, SSD_TEMP_BAD) if ssd else (HDD_TEMP_WARN, HDD_TEMP_BAD)
    if t is not None and t >= tb:
        R.append(("kritisch", f"Sehr heiß ({t} °C). Für Luft sorgen – Hitze verkürzt das Leben der Platte."))
    elif t is not None and t >= tw:
        R.append(("beobachten", f"Etwas warm ({t} °C). Ein bisschen mehr Luft ums Gehäuse hilft."))
    if v.get("crc"):
        R.append(("beobachten", f"{v['crc']} Übertragungsfehler – meist ein wackeliges Kabel oder USB-Gehäuse, "
                                "nicht die Platte selbst."))
    h = v.get("hours")
    if h is not None and h >= OLD_HOURS and not ssd:
        R.append(("beobachten", f"Schon {fmt_hours(h)} in Betrieb. Ältere Platten fallen öfter aus – "
                                "nur nicht als einzige Kopie benutzen."))
    if not R:
        good = ["Keine Fehler gefunden."]
        if t is not None:
            good.append(f"Temperatur {t} °C.")
        if life is not None:
            good.append(f"{life} % Lebensdauer übrig.")
        if only_passed:
            good = ["Die Platte meldet: alles in Ordnung. Ihr USB-Gehäuse gibt keine weiteren Werte (Temperatur, Betriebsstunden) heraus."]
        return {"status": "gut", "title": STATUS_TITLE["gut"], "reasons": [" ".join(good)]}
    worst = max(R, key=lambda r: STATUS_ORDER[r[0]])[0]
    R.sort(key=lambda r: -STATUS_ORDER[r[0]])
    return {"status": worst, "title": STATUS_TITLE[worst], "reasons": [r[1] for r in R]}


# --------------------------------------------------------------------------- #
# Linux
# --------------------------------------------------------------------------- #
LSBLK_COLS = "NAME,PATH,SIZE,TYPE,ROTA,TRAN,MODEL,SERIAL,VENDOR,FSTYPE,LABEL,UUID,MOUNTPOINT,FSAVAIL,FSSIZE,FSUSED,HOTPLUG"


def _kind_linux(d):
    name = d.get("name", "")
    if name.startswith("nvme"):
        return "NVMe"
    if name.startswith("mmcblk"):
        return "SD"
    if str(d.get("rota")) in ("1", "True", "true"):
        return "HDD"
    return "SSD"


def _conn_linux(d):
    tran = (d.get("tran") or "").lower()
    if tran == "usb":
        return "USB"
    if tran == "nvme" or (d.get("name") or "").startswith("nvme"):
        return "NVMe"
    if tran in ("sata", "ata"):
        return "SATA"
    if (d.get("name") or "").startswith("mmcblk"):
        return "SD-Karte"
    return tran.upper() or "intern"


def smart_file(base, folder=SMART_DIR, now=None):
    p = os.path.join(folder, f"smart-{base}.json")
    try:
        age = (now or time.time()) - os.path.getmtime(p)
        with open(p, encoding="utf-8") as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    if age > SMART_MAX_AGE or not isinstance(j, dict):
        return None
    if not (j.get("smart_status") or j.get("ata_smart_attributes") or j.get("nvme_smart_health_information_log")):
        return None
    v = parse_smartctl(j)
    v["age"] = int(age)
    return v


POWER_MAX_AGE = 15 * 60          # der Zustand wird alle 2 Minuten erneuert – ältere Angaben gelten nicht


def power_file(base, folder=SMART_DIR, now=None):
    """Schlafzustand einer Platte (vom Timer geschrieben, weckt nichts): 'standby' | 'active' | None."""
    p = os.path.join(folder, f"power-{base}.txt")
    try:
        age = (now or time.time()) - os.path.getmtime(p)
        with open(p, encoding="utf-8") as f:
            word = (f.read().split() or [""])[0]
    except OSError:
        return None
    if age > POWER_MAX_AGE or word not in ("standby", "active"):
        return None
    return word


def power_periods(base, folder=SMART_DIR, now=None, limit=8):
    """Wachphasen einer Platte aus powerlog-<platte>.txt: [{"von": ts, "bis": ts|None, "min": Minuten}], neueste zuerst.
    „bis“ ist None, solange die Platte noch wach ist. Fehlt die Datei, kommt eine leere Liste."""
    now = now or time.time()
    try:
        with open(os.path.join(folder, f"powerlog-{base}.txt"), encoding="utf-8") as f:
            rows = [l.split() for l in f if l.strip()]
    except OSError:
        return []
    ev = []
    for r in rows:
        try:
            ev.append((int(r[0]), r[1]))
        except (IndexError, ValueError):
            continue
    ev.sort()
    out, start = [], None
    for ts, st in ev:
        if st == "active" and start is None:
            start = ts
        elif st == "standby" and start is not None:
            out.append({"von": start, "bis": ts, "min": max(1, round((ts - start) / 60))})
            start = None
    if start is not None:
        out.append({"von": start, "bis": None, "min": max(1, round((now - start) / 60))})
    return out[::-1][:limit]


def _collect_parts(node, out):
    for c in node.get("children") or []:
        if c.get("type") in ("part", "crypt", "lvm", "md"):
            out.append(c)
        _collect_parts(c, out)
    return out


def parse_lsblk(j, smart=smart_file, sys_mounts=("/", "/boot", "/boot/efi", "[SWAP]"), power=power_file):
    disks = []
    for d in (j or {}).get("blockdevices") or []:
        if d.get("type") != "disk" or (d.get("name") or "").startswith(("loop", "zram", "ram", "sr")):
            continue
        size = _int(d.get("size"))
        if not size:
            continue
        kind = _kind_linux(d)
        parts = []
        for p in _collect_parts(d, []) or ([d] if d.get("fstype") else []):
            parts.append({"name": p.get("name"), "path": p.get("path") or "/dev/" + (p.get("name") or ""),
                          "fs": (p.get("fstype") or "").lower(), "label": p.get("label") or "",
                          "uuid": p.get("uuid") or "", "mount": p.get("mountpoint") or "",
                          "size": _int(p.get("fssize")) or _int(p.get("size")),
                          "free": _int(p.get("fsavail")), "used": _int(p.get("fsused"))})
        system = any(p["mount"] in sys_mounts for p in parts)
        v = smart(d.get("name")) if smart else None
        pw = power(d.get("name")) if power else None
        vend, mod = (d.get("vendor") or "").strip(), (d.get("model") or "").strip()
        if vend.upper() in ("ATA", "USB", "GENERIC", "") or mod.upper().startswith(vend.upper()):
            vend = ""
        model = " ".join(x for x in (vend, mod) if x) or (v or {}).get("model") or d.get("name")
        model = re.sub(r"\s+", " ", model).strip()
        if (v or {}).get("rotation") is not None and kind in ("HDD", "SSD"):  # smartctl weiß es genau
            kind = "HDD" if v["rotation"] > 0 else "SSD"
        elif _conn_linux(d) == "USB" and kind in ("HDD", "SSD"):  # USB-Brücken flunkern hier gern
            kind = guess_kind(model) if guess_kind(model) != "?" else kind
        disks.append({"id": "lx:" + ((d.get("serial") or (v or {}).get("serial") or d.get("name")) or ""),
                      "dev": d.get("path") or "/dev/" + d.get("name", ""), "name": model, "size": size,
                      "size_text": fmt_size(size), "kind": kind, "conn": _conn_linux(d),
                      "serial": mask_serial(d.get("serial") or (v or {}).get("serial")), "system": system,
                      "parts": parts, "values": v, "health": evaluate(v, kind), "power": pw,
                      "awake": power_periods(d.get("name")) if power else []})
    return disks


def scan_linux():
    code, out = _run(["lsblk", "-J", "-b", "-o", LSBLK_COLS])
    if code != 0:
        return []
    try:
        return parse_lsblk(json.loads(out))
    except ValueError:
        return []


# --------------------------------------------------------------------------- #
# Windows
# --------------------------------------------------------------------------- #
PS_LIST = r"""
$ErrorActionPreference='SilentlyContinue'
$adm=([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$d=@(Get-PhysicalDisk | ForEach-Object { $r=$null; try { $r = $_ | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
 [pscustomobject]@{Num=[string]$_.DeviceId; Name=$_.FriendlyName; Serial=$_.SerialNumber; Media=[string]$_.MediaType; Spin=$_.SpindleSpeed;
  Bus=[string]$_.BusType; Size=$_.Size; Health=[string]$_.HealthStatus; Op=(($_.OperationalStatus|%{[string]$_}) -join ',');
  Temp=$r.Temperature; TempMax=$r.TemperatureMax; Hours=$r.PowerOnHours; Wear=$r.Wear; ReadErr=$r.ReadErrorsUncorrected;
  WriteErr=$r.WriteErrorsUncorrected; Starts=$r.StartStopCycleCount} })
$v=@(Get-Partition | Where-Object DriveLetter | ForEach-Object { $vol = $_ | Get-Volume
 [pscustomobject]@{Num=[string]$_.DiskNumber; Letter=[string]$_.DriveLetter; Label=$vol.FileSystemLabel; Fs=$vol.FileSystem;
  Size=$vol.Size; Free=$vol.SizeRemaining} })
$sys=[string]$env:SystemDrive
@{disks=$d; vols=$v; admin=$adm; sys=$sys} | ConvertTo-Json -Depth 4 -Compress
"""

SMARTCTL_WIN = (r"C:\Program Files\smartmontools\bin\smartctl.exe", r"C:\Program Files (x86)\smartmontools\bin\smartctl.exe")


HDD_MODEL = re.compile(r"(^|\s)(WDC\s*)?WD\d{2,}[A-Z]{2}|(^|\s)ST\d{3,}[A-Z]{2}|HGST|HITACHI\s*H|(^|\s)HD[STU]\d|TOSHIBA\s*(DT|MG|MD|MQ|HDW|P300|N300|X300)|"
                       r"SAMSUNG\s*HD\d|IRONWOLF|BARRACUDA|WD\s*(RED|BLUE|BLACK|PURPLE|GOLD)|HDD|FESTPLATTE|EXOS|SKYHAWK", re.I)
SSD_MODEL = re.compile(r"SSD|NVME|M\.2|EVO|\bPRO\s*\d{3,}|CRUCIAL\s*(MX|BX|P\d)|SDSSD|SA400|KINGSTON\s*(A|NV|KC)|"
                       r"(^|\s)WDS\d|SN\d{3}|FLASH|970|980|990|860|870", re.I)


def guess_kind(model):
    """Art der Platte aus dem Modellnamen raten (für USB-Gehäuse, die nichts verraten). → "HDD"|"SSD"|"?" """
    m = model or ""
    if HDD_MODEL.search(m):
        return "HDD"
    if SSD_MODEL.search(m):
        return "SSD"
    return "?"


def _win_media(m, bus):
    m = (m or "").upper()
    if (bus or "").upper() == "NVME":
        return "NVMe"
    if m in ("HDD", "3"):
        return "HDD"
    if m in ("SSD", "4"):
        return "SSD"
    if m in ("SCM", "5"):
        return "SSD"
    return "?"


def _win_bus(b):
    b = (b or "").upper()
    return {"USB": "USB", "SATA": "SATA", "NVME": "NVMe", "RAID": "RAID", "SAS": "SAS", "ATA": "SATA",
            "SD": "SD-Karte", "11": "SATA", "7": "USB", "17": "NVMe"}.get(b, b or "intern")


def win_values(d):
    """Get-PhysicalDisk + Zuverlässigkeitszähler → einheitliche Werte."""
    h = str(d.get("Health") or "")
    passed = None
    if h in ("Healthy", "0"):
        passed = True
    elif h in ("Warning", "Unhealthy", "1", "2"):
        passed = False
    wear = _int(d.get("Wear"))
    return {"source": "windows", "passed": passed, "temp": _int(d.get("Temp")) or None, "hours": _int(d.get("Hours")),
            "realloc": None, "pending": None, "uncorrectable": _int(d.get("ReadErr")), "crc": None,
            "life": (100 - wear) if wear is not None and 0 <= wear <= 100 else None, "media_err": None,
            "starts": _int(d.get("Starts")), "model": d.get("Name") or "", "serial": (d.get("Serial") or "").strip(),
            "win_health": h, "win_op": d.get("Op") or ""}


def _merge_detail(base, det):
    """Genauere Werte (Admin/smartctl) über die einfachen legen – nur wo sie etwas wissen."""
    if not det:
        return base
    out = dict(base or {})
    for k, val in det.items():
        if val is not None and (k not in out or out[k] is None or k in ("source",)):
            out[k] = val
    if det.get("passed") is False:
        out["passed"] = False
    return out


def parse_windows(j, admin_detail=None):
    """PowerShell-JSON (+ optional Admin-Ergebnis) → Plattenliste."""
    j = j or {}
    disks_raw = j.get("disks") or []
    if isinstance(disks_raw, dict):
        disks_raw = [disks_raw]
    vols = j.get("vols") or []
    if isinstance(vols, dict):
        vols = [vols]
    sysdrv = (j.get("sys") or "C:").rstrip(":\\").upper()
    det = {}
    for x in (admin_detail or {}).get("disks") or []:
        key = (x.get("serial") or "").strip() or str(x.get("num"))
        det[key] = x
    out = []
    for d in disks_raw:
        num = str(d.get("Num") or "")
        kind = _win_media(d.get("Media"), d.get("Bus"))
        v = win_values(d)
        dv = det.get((d.get("Serial") or "").strip()) or det.get(num)
        if dv:
            v = _merge_detail(v, dv.get("values"))
            if kind == "?" and dv.get("kind"):
                kind = dv["kind"]
        spin = _int(d.get("Spin"))
        if v.get("rotation") is not None:  # smartctl weiß es genau
            kind = "HDD" if v["rotation"] > 0 else ("NVMe" if kind == "NVMe" else "SSD")
        elif kind == "?" and spin is not None and 0 < spin < 100000:
            kind = "HDD"  # Drehzahl bekannt (5400/7200) – 4294967295 heißt „unbekannt“
        elif _win_bus(d.get("Bus")) == "USB" and guess_kind(d.get("Name")) != "?":
            kind = guess_kind(d.get("Name"))  # USB-Gehäuse melden den Typ oft falsch – der Modellname stimmt
        if kind == "?":
            kind = guess_kind(d.get("Name"))
        parts = []
        for p in vols:
            if str(p.get("Num")) == num:
                size, free = _int(p.get("Size")), _int(p.get("Free"))
                parts.append({"name": p.get("Letter", "") + ":", "path": p.get("Letter", "") + ":\\",
                              "fs": (p.get("Fs") or "").lower(), "label": p.get("Label") or "", "uuid": "",
                              "mount": p.get("Letter", "") + ":", "size": size, "free": free,
                              "used": (size - free) if size is not None and free is not None else None})
        size = _int(d.get("Size"))
        out.append({"id": "win:" + ((d.get("Serial") or "").strip() or num), "dev": "Datenträger " + num,
                    "name": (d.get("Name") or "Laufwerk").strip(), "size": size, "size_text": fmt_size(size),
                    "kind": kind, "conn": _win_bus(d.get("Bus")), "serial": mask_serial(d.get("Serial")),
                    "system": any(p["mount"].upper().rstrip(":") == sysdrv for p in parts), "parts": parts,
                    "values": v, "health": evaluate(v, kind), "detail_age": (admin_detail or {}).get("age")})
    out.sort(key=lambda x: (not x["system"], x["dev"]))
    return out


def admin_file(data_dir):
    return os.path.join(data_dir, "platten-genau.json")


def load_admin(data_dir, now=None):
    p = admin_file(data_dir)
    try:
        age = (now or time.time()) - os.path.getmtime(p)
        with open(p, encoding="utf-8-sig") as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    if age > ADMIN_MAX_AGE:
        return None
    j["age"] = int(age)
    return j


def scan_windows(data_dir=None):
    code, out = _run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", PS_LIST],
                     timeout=40, creationflags=0x08000000)
    try:
        j = json.loads(out or "null")
    except ValueError:
        j = None
    if not j:
        return []
    if data_dir:  # Rohdaten für die Fehlersuche (bleibt auf diesem PC)
        try:
            with open(os.path.join(data_dir, "platten-roh.json"), "w", encoding="utf-8") as f:
                json.dump(j, f, indent=1)
        except OSError:
            pass
    return parse_windows(j, load_admin(data_dir) if data_dir else None)


def detail_script(out_path):
    """PowerShell-Skript für „Genau prüfen“ (läuft einmal mit Admin-Rechten)."""
    sc = " ".join('"' + p + '"' for p in SMARTCTL_WIN)
    return r"""
$ErrorActionPreference='SilentlyContinue'
$res=@()
$sc=$null; foreach($p in @(""" + sc.replace('" "', '","') + r""")){ if(Test-Path $p){$sc=$p} }
Get-PhysicalDisk | ForEach-Object {
 $r=$null; try { $r = $_ | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
 $wear=$r.Wear
 $vals=@{source='windows-admin'; temp=$r.Temperature; hours=$r.PowerOnHours; uncorrectable=$r.ReadErrorsUncorrected;
  starts=$r.StartStopCycleCount; life=$(if($wear -ne $null -and $wear -le 100){100-$wear}else{$null})}
 if($vals.temp -eq 0){$vals.temp=$null}
 $res += [pscustomobject]@{num=[string]$_.DeviceId; serial=[string]$_.SerialNumber; values=$vals; smart=$null}
}
if($sc){
 $scan = & $sc --scan-open -j | ConvertFrom-Json
 foreach($dv in $scan.devices){
  $raw = & $sc -a -j $dv.name $(if($dv.type){'-d'; $dv.type}) | Out-String
  try { $j = $raw | ConvertFrom-Json } catch { continue }
  $ser = [string]$j.serial_number
  $hit = $res | Where-Object { $_.serial.Trim() -eq $ser.Trim() } | Select-Object -First 1
  if($hit){ $hit.smart = $raw } else { $res += [pscustomobject]@{num=''; serial=$ser; values=@{}; smart=$raw} }
 }
}
@{disks=$res; smartctl=[bool]$sc; time=(Get-Date -Format o)} | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 -Path '""" + \
        out_path.replace("'", "''") + "'\n"


def normalize_admin(j):
    """Admin-Ergebnis: eingebettete smartctl-Ausgaben gleich in Werte umrechnen."""
    for x in (j or {}).get("disks") or []:
        vals = {k: v for k, v in (x.get("values") or {}).items() if v is not None}
        if x.get("smart"):
            try:
                sv = parse_smartctl(json.loads(x["smart"]))
                vals = _merge_detail(sv, vals) if sv else vals
                vals["source"] = "smartctl"
                vals["rotation"] = sv.get("rotation")
                if sv.get("rotation"):
                    x["kind"] = "HDD"
                elif sv.get("rotation") == 0:
                    x["kind"] = "SSD"
            except (ValueError, TypeError):
                pass
            x.pop("smart", None)
        x["values"] = vals
    return j


def run_detail_windows(data_dir, timeout=120):
    """Zeigt einmal die Windows-Abfrage (Benutzerkontensteuerung) und liest die genauen Werte. → (ok, Meldung)"""
    out = admin_file(data_dir)
    ps1 = os.path.join(data_dir, "platten-genau.ps1")
    tmp = out + ".neu"
    with open(ps1, "w", encoding="utf-8-sig") as f:
        f.write(detail_script(tmp))
    try:
        os.remove(tmp)
    except OSError:
        pass
    arg = f"-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"{ps1}\""
    code, _ = _run(["powershell", "-NoProfile", "-Command",
                    f"Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '{arg}'"],
                   timeout=timeout, creationflags=0x08000000)
    if not os.path.exists(tmp):
        return False, "Abgebrochen – ohne die Windows-Abfrage gibt es nur die einfachen Werte."
    try:
        with open(tmp, encoding="utf-8-sig") as f:
            j = normalize_admin(json.load(f))
        with open(out, "w", encoding="utf-8") as f:
            json.dump(j, f)
        os.remove(tmp)
    except (OSError, ValueError) as e:
        return False, f"Ergebnis nicht lesbar: {e}"
    return True, ("Genaue Werte gelesen (mit smartmontools)" if j.get("smartctl") else
                  "Genaue Werte gelesen. Tipp: Mit dem kostenlosen „smartmontools“ sieht Hauskern noch mehr, "
                  "auch bei Platten im USB-Gehäuse.")


# --------------------------------------------------------------------------- #
def scan(data_dir=None):
    return scan_windows(data_dir) if os.name == "nt" else scan_linux()


def worst(disks):
    s = "gut"
    for d in disks or []:
        st = d["health"]["status"]
        if st != "unbekannt" and STATUS_ORDER[st] > STATUS_ORDER[s]:
            s = st
    return s


def problems(disks):
    """Für Push: [(schlüssel, "warn"|"bad", titel, text)] – nur echte Auffälligkeiten."""
    out = []
    for d in disks or []:
        h = d["health"]
        if h["status"] not in ("beobachten", "kritisch"):
            continue
        lvl = "bad" if h["status"] == "kritisch" else "warn"
        icon = "🔴" if lvl == "bad" else "🟡"
        out.append((f"platte:{d['id']}:{h['status']}", lvl, f"{icon} Platte „{d['name']}“ ({d['size_text']}): {h['title']}",
                    h["reasons"][0] if h["reasons"] else ""))
    return out
