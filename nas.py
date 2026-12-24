# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
nas.py – der Netzwerkspeicher (NAS) auf dem Heimserver.

Grundidee (für Einsteiger gedacht):
  • Eine Platte ist die DATENPLATTE. Darauf legt Hauskern im Ordner „NAS“ die Bereiche an
    (Fotos, Familie, Sicherungen, Kameras …). Was schon auf der Platte liegt, bleibt unangetastet und ist
    auf Wunsch als „Bestehende Daten“ nur zum Lesen freigegeben.
  • Eine zweite Platte ist die SICHERUNGSPLATTE. Jede Nacht kopiert Hauskern die wichtigen Bereiche dorthin
    (oder alles, wenn sie groß genug ist). Gelöschtes landet dort erst 30 Tage im Papierkorb – ein
    Versehen auf der Datenplatte frisst also nicht sofort auch die Sicherung.
  • Die Platten werden NIE ungefragt formatiert. Einbinden, Freigaben im Netz (Windows/Mac/iPhone „Dateien“)
    und Schlafmodus erledigt ein kleiner Helfer mit Admin-Rechten (nas_helfer.py, kommt mit install.sh),
    dem Hauskern nur Aufträge hinlegt. Hauskern selbst läuft ohne Admin-Rechte.
"""
import json
import os
import re
import shutil
import threading
import time
import uuid as _uuid

HELPER_DIR = "/var/lib/hauskern/auftrag"
MOUNT_BASE = "/srv/hauskern"
MARKER = ".hauskern-nas"
NAS_DIR = "NAS"
BACKUP_DIR = "Hauskern-Sicherung"
TRASH_DIR = ".papierkorb"
FS_OK = ("ext4", "ntfs", "ntfs3", "exfat", "xfs", "btrfs", "vfat")

DEFAULT_FOLDERS = [
    {"id": "fotos", "icon": "📸", "name": "Fotos", "info": "Die Bilder vom iPhone (später mit Immich)",
     "share": True, "readonly": False, "backup": True},
    {"id": "familie", "icon": "🏡", "name": "Familie", "info": "Gemeinsame Dateien für alle im Haus",
     "share": True, "readonly": False, "backup": True},
    {"id": "sicherungen", "icon": "💾", "name": "Sicherungen", "info": "Hauskern- und PC-Sicherungen",
     "share": True, "readonly": False, "backup": True},
    {"id": "kameras", "icon": "🎥", "name": "Kameras", "info": "Aufnahmen und Zeitraffer – ersetzbar, darum ohne Kopie",
     "share": False, "readonly": False, "backup": False},
]
BESTAND = {"id": "bestand", "icon": "🗄", "name": "Bestehende Daten", "path": "",
           "info": "Was schon auf der Platte lag – Hauskern verändert hier nichts", "share": True, "readonly": True,
           "backup": False}


def default_cfg():
    return {"data": None, "backup": None, "folders": [], "mirror": {"enabled": True, "time": "03:30", "mode": "wichtig",
            "trash_days": 30, "last": None}, "sleep_min": 20, "share_user": "nas", "share_pw": "",
            "workgroup": "WORKGROUP"}


def slug(name):
    s = re.sub(r"[^A-Za-z0-9ÄÖÜäöüß _.-]", "", name or "").strip()
    return s[:40]


def valid_time(t):
    m = re.match(r"^([01]?\d|2[0-3]):([0-5]\d)$", str(t or "").strip())
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else None


# --------------------------------------------------------------------------- #
# Sicherungskopie (Spiegel) – reines Python, mit Papierkorb und Sicherheitsbremsen
# --------------------------------------------------------------------------- #
class MirrorError(Exception):
    pass


def _walk_files(root, skip=(TRASH_DIR,), onerror=None):
    for cur, dirs, files in os.walk(root, onerror=onerror):
        rel = os.path.relpath(cur, root)
        dirs[:] = [d for d in dirs if not (rel == "." and d in skip) and not d.startswith(".Trash")]
        for f in files:
            if f == MARKER:
                continue
            yield os.path.normpath(os.path.join(rel, f)) if rel != "." else f


def mirror_folder(src, dst, trash_root, stamp, progress=None, stop=None, min_free=2e9, force=False):
    """Kopiert src → dst. Geänderte/verschwundene Dateien in dst wandern vorher in den Papierkorb.
    Gibt Statistik zurück. Bricht ab, wenn die Quelle leer aussieht, das Ziel aber nicht (Platte weg?)."""
    st = {"files": 0, "bytes": 0, "copied": 0, "copied_bytes": 0, "trashed": 0, "errors": []}
    if not os.path.isdir(src):
        raise MirrorError(f"Quelle fehlt: {src}")
    os.makedirs(dst, exist_ok=True)
    unlesbar = []   # Ordner, die sich gerade nicht lesen lassen – ihr Inhalt ist NICHT gelöscht

    def merken(e):
        if not isinstance(e, FileNotFoundError):  # gerade eben gelöscht ist in Ordnung
            unlesbar.append(f"{os.path.relpath(e.filename or src, src)}: {e.strerror or e}")
    src_files = set(_walk_files(src, onerror=merken))
    st["errors"] += unlesbar
    dst_files = set(_walk_files(dst))
    if not src_files and len(dst_files) > 20:
        raise MirrorError("Die Quelle ist plötzlich leer, die Sicherung aber nicht – vorsichtshalber nichts geändert. "
                          "Ist die Datenplatte richtig angeschlossen?")
    if not force and dst_files and len(src_files) < len(dst_files) * 0.2 and len(dst_files) > 500:
        raise MirrorError(f"In der Quelle fehlen auf einmal {len(dst_files) - len(src_files)} Dateien – "
                          "vorsichtshalber nichts gelöscht. Bitte nachsehen und dann „Trotzdem sichern“ wählen.")

    def to_trash(rel):
        p = os.path.join(dst, rel)
        t = os.path.join(trash_root, stamp, os.path.basename(dst), rel)
        os.makedirs(os.path.dirname(t), exist_ok=True)
        os.replace(p, t)
        st["trashed"] += 1

    for rel in sorted(dst_files - src_files) if not unlesbar else ():  # bei Lesefehlern nichts wegräumen
        if stop and stop.is_set():
            return st
        try:
            to_trash(rel)
        except OSError as e:
            st["errors"].append(f"{rel}: {e}")
    for rel in sorted(src_files):
        if stop and stop.is_set():
            return st
        sp, dp = os.path.join(src, rel), os.path.join(dst, rel)
        try:
            s = os.stat(sp)
        except FileNotFoundError:
            continue  # inzwischen gelöscht (z. B. Zwischendatei) – kein Fehler
        except OSError as e:
            st["errors"].append(f"{rel}: {e}")
            continue
        st["files"] += 1
        st["bytes"] += s.st_size
        alt = False
        try:
            d = os.stat(dp)
            if d.st_size == s.st_size and abs(d.st_mtime - s.st_mtime) < 2.1:  # FAT/exFAT: 2 s Raster
                continue
            alt = True
        except FileNotFoundError:
            pass
        except OSError as e:
            st["errors"].append(f"{rel}: {e}")
            continue
        try:
            if shutil.disk_usage(dst).free - s.st_size < min_free:
                raise MirrorError("Die Sicherungsplatte ist voll. Weniger Bereiche sichern oder eine größere Platte nehmen.")
            os.makedirs(os.path.dirname(dp), exist_ok=True)
            tmp = dp + ".hk-teil"
            shutil.copyfile(sp, tmp)
            shutil.copystat(sp, tmp)
            if alt:  # die alte Fassung erst weglegen, wenn die neue vollständig da ist
                to_trash(rel)
            os.replace(tmp, dp)
            st["copied"] += 1
            st["copied_bytes"] += s.st_size
        except MirrorError:
            raise
        except OSError as e:
            if os.path.exists(sp):
                st["errors"].append(f"{rel}: {e}")
            try:
                os.remove(dp + ".hk-teil")
            except OSError:
                pass
        if progress and st["files"] % 50 == 0:
            progress(rel, st)
    return st


def clean_trash(trash_root, days, now=None):
    now = now or time.time()
    n = 0
    try:
        names = os.listdir(trash_root)
    except OSError:
        return 0
    for name in names:
        p = os.path.join(trash_root, name)
        try:
            ts = time.mktime(time.strptime(name[:10], "%Y-%m-%d"))
        except ValueError:
            continue
        if now - ts > days * 86400:
            shutil.rmtree(p, ignore_errors=True)
            n += 1
    return n


def tree_size(root, skip=(TRASH_DIR,)):
    total = count = 0
    for rel in _walk_files(root, skip):
        try:
            total += os.path.getsize(os.path.join(root, rel))
            count += 1
        except OSError:
            pass
    return total, count


# --------------------------------------------------------------------------- #
# Helfer-Aufträge (Linux, Admin-Rechte)
# --------------------------------------------------------------------------- #
def helper_ready(folder=HELPER_DIR):
    return os.name != "nt" and os.path.isdir(folder) and os.access(folder, os.W_OK)


def helper_send(op, args=None, folder=HELPER_DIR, wait=90):
    """Auftrag hinlegen und auf das Ergebnis warten → (ok, msg, daten)."""
    jid = time.strftime("%Y%m%d-%H%M%S-") + _uuid.uuid4().hex[:6]
    job = dict(args or {}, op=op, id=jid)
    tmp = os.path.join(folder, jid + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(job, f)
    os.replace(tmp, os.path.join(folder, jid + ".auftrag"))
    res = os.path.join(folder, jid + ".ergebnis")
    end = time.time() + wait
    while time.time() < end:
        if os.path.exists(res):
            try:
                with open(res, encoding="utf-8") as f:
                    r = json.load(f)
                os.remove(res)
            except (OSError, ValueError):
                time.sleep(0.3)
                continue
            return bool(r.get("ok")), r.get("msg", ""), r.get("data") or {}
        time.sleep(0.4)
    return False, "Der NAS-Helfer antwortet nicht. Läuft der Heimserver mit der aktuellen install.sh?", {}


# --------------------------------------------------------------------------- #
# Der NAS-Bereich in Hauskern
# --------------------------------------------------------------------------- #
class Nas:
    """app muss liefern: cfg (dict), save(), notify(kind, title, text, warn), log(kind, name, text),
    protect(pw), unprotect(s), data_dir."""

    def __init__(self, app, helper_dir=HELPER_DIR, mount_base=MOUNT_BASE, sender=None):
        self.app = app
        self.helper_dir = helper_dir
        self.mount_base = mount_base
        self.sender = sender or (lambda op, args=None, wait=90: helper_send(op, args, helper_dir, wait))
        self.disks = []
        self.disks_t = 0
        self.scanning = False
        self.mirror_state = {"running": False, "file": "", "done": 0, "total": 0, "folder": "", "started": 0}
        self._est_t = 0.0          # letzte Größen-Schätzung (Sicherung „Alles“ vorab beurteilen)
        self._est_running = False
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self.last_error = ""
        self._geheilt = False

    # ---- Einstellungen ----
    @property
    def cfg(self):
        c = self.app.cfg.get("nas")
        if not isinstance(c, dict):
            c = default_cfg()
            self.app.cfg["nas"] = c
        for k, v in default_cfg().items():
            c.setdefault(k, v)
        for k, v in default_cfg()["mirror"].items():
            c["mirror"].setdefault(k, v)
        return c

    def platform(self):
        if os.name == "nt":
            return "windows"
        return "server" if helper_ready(self.helper_dir) else "linux-ohne-helfer"

    # ---- Platten ----
    def rescan(self, force=False):
        import disks as D
        if self.scanning or (not force and time.time() - self.disks_t < 60):
            return self.disks
        self.scanning = True
        try:
            self.disks = D.scan(self.app.data_dir)
            self.disks_t = time.time()
        finally:
            self.scanning = False
        self._selbstheilung()
        return self.disks

    def part_by_uuid(self, u):
        for d in self.disks:
            for p in d["parts"]:
                if u and p.get("uuid") == u:
                    return d, p
        return None, None

    def role_of(self, part_uuid):
        c = self.cfg
        if c.get("data") and c["data"].get("uuid") == part_uuid:
            return "daten"
        if c.get("backup") and c["backup"].get("uuid") == part_uuid:
            return "sicherung"
        return ""

    def mount_of(self, role):
        r = self.cfg.get("data" if role == "daten" else "backup") or {}
        return r.get("mount") or ""

    def mounted(self, role):
        m = self.mount_of(role)
        return bool(m) and os.path.isdir(m) and (os.path.ismount(m) or os.path.exists(os.path.join(m, MARKER)))

    def folder_path(self, f):
        base = self.mount_of("daten")
        if not base:
            return ""
        if f.get("id") == "bestand":
            return base
        return os.path.join(base, NAS_DIR, f.get("dir") or f["name"])

    # ---- Aktionen (laufen im Hintergrund-Thread, liefern (ok, Meldung)) ----
    def assign(self, part_uuid, role, label=""):
        if role not in ("daten", "sicherung"):
            return False, "Unbekannte Rolle"
        self.rescan(force=True)
        d, p = self.part_by_uuid(part_uuid)
        if not p:
            return False, "Diese Platte finde ich gerade nicht – ist sie angeschlossen?"
        if d["system"]:
            return False, "Das ist die Systemplatte – die nimmt Hauskern nicht fürs NAS."
        if (p.get("fs") or "") not in FS_OK:
            return False, ("Auf dieser Platte ist kein lesbares Dateisystem. Du kannst sie unter „Platte vorbereiten“ "
                           "leeren und neu einrichten (dabei wird alles gelöscht).")
        other = "sicherung" if role == "daten" else "daten"
        if self.role_of(part_uuid) == other:
            return False, "Diese Platte hat schon die andere Rolle. Erst dort entfernen."
        target = os.path.join(self.mount_base, role)
        if self.platform() == "server":
            ok, msg, data = self.sender("mount", {"uuid": part_uuid, "target": target, "role": role,
                                                  "spindown": self.cfg.get("sleep_min", 20)})
            if not ok:
                return False, msg
            target = data.get("target") or target
        entry = {"uuid": part_uuid, "mount": target, "name": d["name"], "size": d["size"], "fs": p.get("fs", ""),
                 "since": int(time.time()), "disk_id": d["id"]}
        c = self.cfg
        c["data" if role == "daten" else "backup"] = entry
        if role == "daten":
            had = {f["id"] for f in c["folders"]}
            if "bestand" not in had:  # da liegt schon was → als „Bestehende Daten“ zeigen
                self._bestand_pruefen()
            for f in DEFAULT_FOLDERS:
                if f["id"] not in had:
                    c["folders"].append(dict(f))
            self._make_dirs()
            if self.platform() == "server":
                self.apply_shares()
        else:
            try:
                os.makedirs(os.path.join(target, BACKUP_DIR), exist_ok=True)
                open(os.path.join(target, MARKER), "a").close()
            except OSError:
                pass
        self.app.save()
        self.app.log("NAS", d["name"], f"als {'Datenplatte' if role == 'daten' else 'Sicherungsplatte'} eingebunden")
        return True, ("Datenplatte eingebunden ✅ Deine bisherigen Daten bleiben, wo sie sind."
                      if role == "daten" else "Sicherungsplatte eingebunden ✅ Die erste Kopie läuft heute Nacht.")

    def unassign(self, role):
        c = self.cfg
        key = "data" if role == "daten" else "backup"
        e = c.get(key)
        if not e:
            return True, "War nicht eingebunden"
        if self.mirror_state["running"]:
            return False, "Es läuft gerade eine Sicherung – bitte kurz warten."
        if self.platform() == "server":
            ok, msg, _ = self.sender("unmount", {"uuid": e["uuid"], "target": e["mount"]})
            if not ok:
                return False, msg
        c[key] = None
        if role == "daten" and self.platform() == "server":
            self.apply_shares()
        self.app.save()
        self.app.log("NAS", e.get("name", ""), "aus dem NAS entfernt (Daten bleiben auf der Platte)")
        return True, "Entfernt. Auf der Platte wurde nichts gelöscht – du kannst sie jetzt abziehen."

    def prepare(self, part_or_dev, confirm, label="Hauskern"):
        """Platte LEEREN und neu einrichten (ext4). Nur mit Bestätigung „LÖSCHEN“."""
        if str(confirm).strip().upper() != "LÖSCHEN":
            return False, "Zur Sicherheit bitte genau LÖSCHEN eintippen."
        if self.platform() != "server":
            return False, "Das geht nur auf dem Heimserver."
        self.rescan(force=True)
        disk = next((d for d in self.disks if d["dev"] == part_or_dev or d["id"] == part_or_dev), None)
        if not disk:
            return False, "Platte nicht gefunden."
        if disk["system"]:
            return False, "Die Systemplatte wird nicht angefasst."
        for role in ("daten", "sicherung"):
            e = self.cfg.get("data" if role == "daten" else "backup") or {}
            if any(p.get("uuid") == e.get("uuid") for p in disk["parts"] if e):
                return False, "Diese Platte ist im NAS eingebunden – erst entfernen."
        ok, msg, data = self.sender("format", {"dev": disk["dev"], "label": slug(label) or "Hauskern",
                                               "confirm": "LÖSCHEN"}, wait=300)
        if ok:
            self.app.log("NAS", disk["name"], "geleert und neu eingerichtet")
            self.rescan(force=True)
        return ok, msg

    def _bestand_pruefen(self):
        """Liegt auf der eingebundenen Datenplatte schon etwas (außer unserem NAS-Ordner)? Dann erscheint es als
        „Bestehende Daten“. Geprüft wird am eingebundenen Ordner selbst – eine noch nicht eingebundene Platte meldet
        ihre Belegung oft gar nicht (so ging das bei NTFS-Platten schief)."""
        c = self.cfg
        base = self.mount_of("daten")
        if not base or any(f.get("id") == "bestand" for f in c["folders"]) or not self.mounted("daten"):
            return False
        ignorieren = {NAS_DIR, MARKER, "System Volume Information", "$RECYCLE.BIN", "lost+found", "desktop.ini"}
        try:
            etwas = any(n not in ignorieren for n in os.listdir(base))
        except OSError:
            return False
        if not etwas:
            return False
        c["folders"].insert(0, dict(BESTAND))
        return True

    def _selbstheilung(self):
        """Einmal je Start: hat eine Datenplatte schon Inhalt, aber „Bestehende Daten“ fehlt (Fehler bis 8.19.0)?"""
        if self._geheilt or self.platform() != "server":
            return
        self._geheilt = True

        def arbeit():
            try:
                if self._bestand_pruefen():
                    self.app.save()
                    self.apply_shares()
                    self.app.log("NAS", "Bestehende Daten", "nachträglich erkannt und freigegeben")
            except Exception:  # noqa: BLE001
                pass
        threading.Thread(target=arbeit, daemon=True).start()

    def _make_dirs(self):
        base = self.mount_of("daten")
        if not base:
            return
        try:
            open(os.path.join(base, MARKER), "a").close()
        except OSError:
            pass
        for f in self.cfg["folders"]:
            if f["id"] != "bestand":
                try:
                    os.makedirs(self.folder_path(f), exist_ok=True)
                except OSError:
                    pass

    def set_folder(self, fid, values):
        c = self.cfg
        f = next((x for x in c["folders"] if x["id"] == fid), None)
        if not f:
            return False, "Bereich nicht gefunden"
        for k in ("share", "readonly", "backup"):
            if k in values:
                f[k] = bool(values[k])
        if f["id"] == "bestand":
            f["readonly"] = True if values.get("readonly") is not False else False
        if "name" in values and f["id"] not in ("bestand",):
            n = slug(values["name"])
            if not n:
                return False, "Bitte einen Namen eingeben"
            if any(x is not f and x["name"].lower() == n.lower() for x in c["folders"]):
                return False, "Den Namen gibt es schon"
            if n != f["name"]:
                f.setdefault("dir", f["name"])  # der Ordner auf der Platte behält seinen Namen
                f["name"] = n
        self.app.save()
        if self.platform() == "server":
            self.apply_shares()
        return True, "Gespeichert"

    def add_folder(self, name, icon="📁"):
        n = slug(name)
        if not n:
            return False, "Bitte einen Namen eingeben"
        c = self.cfg
        if any(x["name"].lower() == n.lower() for x in c["folders"]):
            return False, "Den Bereich gibt es schon"
        fid = re.sub(r"[^a-z0-9]", "", n.lower())[:20] or "bereich"
        while any(x["id"] == fid for x in c["folders"]):
            fid += "x"
        c["folders"].append({"id": fid, "icon": icon or "📁", "name": n, "info": "", "share": True,
                             "readonly": False, "backup": True})
        self._make_dirs()
        self.app.save()
        if self.platform() == "server":
            self.apply_shares()
        return True, f"Bereich „{n}“ angelegt"

    def remove_folder(self, fid):
        c = self.cfg
        f = next((x for x in c["folders"] if x["id"] == fid), None)
        if not f:
            return False, "Bereich nicht gefunden"
        c["folders"].remove(f)
        self.app.save()
        if self.platform() == "server":
            self.apply_shares()
        return True, "Bereich ausgeblendet – die Dateien liegen weiter auf der Platte."

    def set_login(self, user, pw):
        user = re.sub(r"[^a-z0-9_-]", "", (user or "").lower())[:20] or "nas"
        if len(pw or "") < 8:
            return False, "Das Passwort braucht mindestens 8 Zeichen."
        c = self.cfg
        c["share_user"] = user
        c["share_pw"] = self.app.protect(pw)
        self.app.save()
        if self.platform() == "server":
            return self.apply_shares(pw)
        return True, "Gespeichert"

    def apply_shares(self, pw=None):
        c = self.cfg
        shares = []
        if c.get("data") and self.mounted("daten"):
            for f in c["folders"]:
                if f.get("share"):
                    shares.append({"name": f["name"], "path": self.folder_path(f), "readonly": bool(f.get("readonly")),
                                   "hide": [NAS_DIR] if f["id"] == "bestand" else []})
        if pw is None and c.get("share_pw"):
            try:
                pw = self.app.unprotect(c["share_pw"])
            except Exception:  # noqa: BLE001
                pw = None
        ok, msg, _ = self.sender("samba", {"shares": shares, "user": c.get("share_user") or "nas",
                                           "password": pw or "", "workgroup": c.get("workgroup") or "WORKGROUP"})
        return ok, msg

    def set_sleep(self, minutes):
        try:
            m = max(0, min(240, int(minutes)))
        except (TypeError, ValueError):
            return False, "Bitte eine Zahl"
        self.cfg["sleep_min"] = m
        self.app.save()
        if self.platform() == "server":
            for key in ("data", "backup"):
                e = self.cfg.get(key)
                if e:
                    self.sender("spindown", {"uuid": e["uuid"], "minutes": m})
        return True, ("Platten schlafen nach " + (f"{m} Minuten Ruhe" if m else "– nie (immer wach)"))

    def set_mirror(self, values):
        m = self.cfg["mirror"]
        if "enabled" in values:
            m["enabled"] = bool(values["enabled"])
        if "time" in values:
            t = valid_time(values["time"])
            if not t:
                return False, "Uhrzeit bitte als HH:MM"
            m["time"] = t
        if values.get("mode") in ("wichtig", "alles"):
            m["mode"] = values["mode"]
        if "trash_days" in values:
            try:
                m["trash_days"] = max(1, min(365, int(values["trash_days"])))
            except (TypeError, ValueError):
                pass
        self.app.save()
        return True, "Gespeichert"

    def refresh_smart(self):
        if self.platform() == "server":
            ok, msg, _ = self.sender("smart", {}, wait=120)
            self.rescan(force=True)
            return ok, ("Gesundheit neu gelesen ✅" if ok else msg)
        if os.name == "nt":
            import disks as D
            ok, msg = D.run_detail_windows(self.app.data_dir)
            self.rescan(force=True)
            return ok, msg
        self.rescan(force=True)
        return True, "Neu eingelesen"

    # ---- Sicherungskopie ----
    def mirror_plan(self):
        """Was würde kopiert, passt es auf die Sicherungsplatte?"""
        c = self.cfg
        mode = c["mirror"]["mode"]
        sel = [f for f in c["folders"] if (mode == "alles" or f.get("backup"))]
        if mode != "alles":
            sel = [f for f in sel if f["id"] != "bestand"]
        return sel

    def estimate_sizes(self, max_age=24 * 3600):
        """Größen aller Bereiche im Hintergrund schätzen (nur lesen, nichts kopieren), damit „passt/passt nicht“
        schon VOR der ersten Sicherung angezeigt werden kann – auch für „Alles“ inkl. „Bestehende Daten“."""
        if self._est_running or self.mirror_state["running"] or not self.cfg.get("data"):
            return False
        if time.time() - self._est_t < max_age:
            return False
        if not self.mounted("daten"):
            return False
        self._est_running = True
        self._est_t = time.time()

        def walk_size(root, skip_top=()):
            total = n = 0
            stack = [root]
            while stack and not self._stop.is_set():
                d = stack.pop()
                try:
                    with os.scandir(d) as it:
                        for e in it:
                            if d == root and (e.name in skip_top or e.name.startswith(".Trash")):
                                continue
                            try:
                                if e.is_dir(follow_symlinks=False):
                                    stack.append(e.path)
                                elif e.is_file(follow_symlinks=False):
                                    total += e.stat(follow_symlinks=False).st_size
                                    n += 1
                            except OSError:
                                pass
                except OSError:
                    pass
            return total, n

        def run():
            try:
                for f in list(self.cfg["folders"]):
                    src = self.folder_path(f)
                    if not src or not os.path.isdir(src):
                        continue
                    skip = (NAS_DIR, MARKER, TRASH_DIR, "lost+found", "System Volume Information", "$RECYCLE.BIN") \
                        if f["id"] == "bestand" else ()
                    b, n = walk_size(src, skip)
                    f["size_est"], f["count_est"], f["size_est_t"] = b, n, int(time.time())
            except Exception:  # noqa: BLE001
                import logging
                logging.getLogger("hauskern").exception("NAS-Größen schätzen")
            finally:
                self._est_running = False
                try:
                    self.app.save()
                except Exception:  # noqa: BLE001
                    pass
        threading.Thread(target=run, daemon=True, name="NAS-Größen").start()
        return True

    @staticmethod
    def _fsize(f):
        """Bekannte Größe: echte aus der letzten Sicherung, sonst die Schätzung."""
        if f.get("size") is not None:
            return f["size"]
        return f.get("size_est")

    def mirror_now(self, force=False):
        c = self.cfg
        if self.mirror_state["running"]:
            return False, "Läuft schon"
        if not c.get("data") or not c.get("backup"):
            return False, "Dafür braucht es eine Daten- und eine Sicherungsplatte."
        if not self.mounted("daten") or not self.mounted("sicherung"):
            return False, "Eine der Platten ist gerade nicht da – angeschlossen und eingeschaltet?"
        self._stop.clear()
        threading.Thread(target=self._mirror_run, args=(force,), daemon=True, name="NAS-Sicherung").start()
        return True, "Sicherung gestartet"

    def mirror_stop(self):
        self._stop.set()
        return True, "Wird angehalten …"

    def _mirror_run(self, force=False):  # force = „Trotzdem sichern“ nach der Viele-Dateien-fehlen-Bremse
        c = self.cfg
        ms = self.mirror_state
        ms.update(running=True, started=time.time(), done=0, file="", folder="", total=0)
        stamp = time.strftime("%Y-%m-%d_%H%M")
        broot = os.path.join(self.mount_of("sicherung"), BACKUP_DIR)
        trash = os.path.join(broot, TRASH_DIR)
        res = {"ts": int(time.time()), "ok": True, "msg": "", "files": 0, "bytes": 0, "copied": 0, "copied_bytes": 0,
               "trashed": 0, "errors": 0, "folders": {}}
        beispiele = []
        try:
            clean_trash(trash, c["mirror"].get("trash_days", 30))  # zuerst – sonst bliebe eine volle Platte voll
            for f in self.mirror_plan():
                if self._stop.is_set():
                    res.update(ok=False, msg="Angehalten")
                    break
                src = self.folder_path(f)
                dst = os.path.join(broot, f.get("dir") or f["name"])
                ms["folder"] = f["name"]
                skip_nas = f["id"] == "bestand"

                def prog(rel, st, _f=f):
                    ms.update(file=rel, done=res["files"] + st["files"])
                if skip_nas:  # „Bestehende Daten“ = Plattenwurzel ohne den NAS-Ordner
                    st = self._mirror_root(src, dst, trash, stamp, prog, force)
                else:
                    st = mirror_folder(src, dst, trash, stamp, prog, self._stop, force=force)
                for k in ("files", "bytes", "copied", "copied_bytes", "trashed"):
                    res[k] += st[k]
                res["errors"] += len(st["errors"])
                beispiele += st["errors"][:3]
                res["folders"][f["id"]] = {"bytes": st["bytes"], "files": st["files"]}
                f["size"], f["count"], f["size_t"] = st["bytes"], st["files"], int(time.time())
        except MirrorError as e:
            res.update(ok=False, msg=str(e))
        except Exception as e:  # noqa: BLE001
            import logging
            logging.getLogger("hauskern").exception("NAS-Sicherung")
            res.update(ok=False, msg=f"{type(e).__name__}: {e}")
        finally:
            ms.update(running=False, file="")
        teilweise = res["ok"] and bool(res["errors"])
        if teilweise:
            n = res["errors"]
            res.update(ok=False, msg=f"{n} Datei{'en' if n != 1 else ''} oder Ordner ließen sich nicht sichern "
                                     f"(z. B. {beispiele[0][:120]}) – {res['copied']} neue oder geänderte sind gesichert.")
        # Dieselben paar Dateien nicht jede Nacht melden – nur bei Änderung und sonst einmal pro Woche
        vor = c["mirror"].get("gemeldet") or {}
        stumm = teilweise and vor.get("n") == res["errors"] and res["ts"] - (vor.get("ts") or 0) < 7 * 86400 - 3600
        c["mirror"]["gemeldet"] = None if res["ok"] else vor if stumm else {"n": res["errors"], "ts": res["ts"]}
        c["mirror"]["last"] = res
        self.app.save()
        import disks as D
        if res["ok"]:
            self.app.log("NAS", "Sicherung", f"fertig – {res['copied']} neu/geändert ({D.fmt_size(res['copied_bytes'])}), "
                                             f"{res['trashed']} in den Papierkorb")
        else:
            self.app.log("NAS", "Sicherung", "⚠ " + res["msg"])
            if not stumm:
                self.app.notify("health", "💽 NAS-Sicherung nicht vollständig" if teilweise else
                                "💽 NAS-Sicherung hat nicht geklappt", res["msg"], warn=True)

    def _mirror_root(self, src, dst, trash, stamp, prog, force=False):
        """Plattenwurzel spiegeln, aber ohne NAS-Ordner (der wird bereichsweise gesichert)."""
        st = {"files": 0, "bytes": 0, "copied": 0, "copied_bytes": 0, "trashed": 0, "errors": []}
        for name in sorted(os.listdir(src)):
            if name in (NAS_DIR, MARKER, TRASH_DIR, "lost+found", "System Volume Information", "$RECYCLE.BIN") \
                    or name.startswith(".Trash"):
                continue
            p = os.path.join(src, name)
            if os.path.isdir(p):
                s = mirror_folder(p, os.path.join(dst, name), trash, stamp, prog, self._stop, force=force)
            else:
                try:
                    os.makedirs(dst, exist_ok=True)
                    s0 = os.stat(p)
                    dp = os.path.join(dst, name)
                    s = {"files": 1, "bytes": s0.st_size, "copied": 0, "copied_bytes": 0, "trashed": 0, "errors": []}
                    if not (os.path.exists(dp) and os.path.getsize(dp) == s0.st_size
                            and abs(os.path.getmtime(dp) - s0.st_mtime) < 2.1):
                        shutil.copy2(p, dp)
                        s.update(copied=1, copied_bytes=s0.st_size)
                except OSError as e:
                    s = {"files": 0, "bytes": 0, "copied": 0, "copied_bytes": 0, "trashed": 0, "errors": [str(e)]}
            for k in ("files", "bytes", "copied", "copied_bytes", "trashed"):
                st[k] += s[k]
            st["errors"] += s["errors"]
        return st

    def tick(self, now=None):
        """Alle paar Minuten aus Hauskern aufrufen: nächtliche Sicherung starten."""
        c = self.cfg
        m = c["mirror"]
        if not (m.get("enabled") and c.get("data") and c.get("backup")) or self.mirror_state["running"]:
            return
        now = now or time.time()
        lt = time.localtime(now)
        hh, mm = (int(x) for x in m.get("time", "03:30").split(":"))
        due = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))
        last = (m.get("last") or {}).get("ts", 0)
        if due <= now < due + 3 * 3600 and last < due:
            self.mirror_now()

    # ---- Anzeige ----
    def state(self, can_edit=False):
        import disks as D
        c = self.cfg
        plat = self.platform()
        roles = {}
        for key, role in (("data", "daten"), ("backup", "sicherung")):
            if c.get(key):
                roles[c[key]["uuid"]] = role
        disks = []
        for d in self.disks:
            parts = []
            role = ""
            for p in d["parts"]:
                r = roles.get(p.get("uuid"), "")
                role = role or r
                parts.append({"name": p.get("label") or p.get("name"), "fs": p.get("fs"), "uuid": p.get("uuid"),
                              "mount": p.get("mount"), "size": p.get("size"), "free": p.get("free"),
                              "used": p.get("used"), "role": r,
                              "size_text": D.fmt_size(p.get("size")), "free_text": D.fmt_size(p.get("free")),
                              "used_pct": round(p["used"] / p["size"] * 100) if p.get("used") is not None and p.get("size")
                              else None})
            v = d.get("values") or {}
            disks.append({"id": d["id"], "dev": d["dev"], "name": d["name"], "size_text": d["size_text"],
                          "kind": d["kind"], "conn": d["conn"], "serial": d["serial"], "system": d["system"],
                          "role": role, "parts": parts, "health": d["health"], "power": d.get("power"), "awake": d.get("awake") or [],
                          "temp": v.get("temp"), "hours": v.get("hours"), "age_text": D.fmt_hours(v.get("hours")),
                          "life": v.get("life"), "realloc": v.get("realloc"), "pending": v.get("pending"),
                          "uncorrectable": v.get("uncorrectable"), "crc": v.get("crc"), "source": v.get("source", ""),
                          "detail": v.get("source") in ("smartctl", "windows-admin") or bool(d.get("detail_age"))})
        free = {}
        for key, role in (("data", "daten"), ("backup", "sicherung")):
            e = c.get(key)
            if e:
                try:
                    u = shutil.disk_usage(e["mount"]) if self.mounted(role) else None
                except OSError:
                    u = None
                free[role] = {"name": e.get("name"), "mount": e.get("mount"), "online": bool(u), "fs": e.get("fs"),
                              "total": u.total if u else None, "free": u.free if u else None,
                              "used_pct": round((u.total - u.free) / u.total * 100) if u and u.total else None,
                              "total_text": D.fmt_size(u.total) if u else "", "free_text": D.fmt_size(u.free) if u else ""}
        sel = self.mirror_plan()
        self.estimate_sizes()
        need = sum(self._fsize(f) or 0 for f in sel)
        unknown = any(self._fsize(f) is None for f in sel)
        alles = [f for f in c["folders"]]
        need_all = sum(self._fsize(f) or 0 for f in alles)
        all_unknown = any(self._fsize(f) is None for f in alles)
        bfree = (free.get("sicherung") or {}).get("total")
        folders = [{"id": f["id"], "icon": f.get("icon", "📁"), "name": f["name"], "info": f.get("info", ""),
                    "share": f.get("share", False), "readonly": f.get("readonly", False), "backup": f.get("backup", False),
                    "in_backup": f in sel,
                    "size_text": D.fmt_size(self._fsize(f)) if self._fsize(f) is not None else "",
                    "size_estimated": f.get("size") is None and f.get("size_est") is not None,
                    "count": f.get("count"), "path": self.folder_path(f)} for f in c["folders"]]
        m = c["mirror"]
        return {"ok": True, "platform": plat, "can_edit": can_edit, "scanning": self.scanning,
                "scanned": int(self.disks_t), "disks": disks, "worst": D.worst(self.disks), "roles": free,
                "folders": folders,
                "mirror": {"enabled": m["enabled"], "time": m["time"], "mode": m["mode"], "trash_days": m["trash_days"],
                           "last": m.get("last"), "running": self.mirror_state["running"],
                           "progress": dict(self.mirror_state), "need_text": D.fmt_size(need) if need else "",
                           "fits": None if not (need and bfree) else need < bfree * 0.95,
                           "need_pct": round(need / bfree * 100) if need and bfree else None,
                           "estimating": self._est_running, "need_unknown": unknown,
                           # Vorschau für den jeweils ANDEREN Modus – v. a. „Alles“ vor dem Umschalten
                           "all_text": D.fmt_size(need_all) if need_all else "",
                           "all_fits": None if (all_unknown or not need_all or not bfree) else need_all < bfree * 0.95,
                           "all_pct": round(need_all / bfree * 100) if need_all and bfree and not all_unknown else None},
                "sleep_min": c["sleep_min"], "share_user": c.get("share_user") or "nas",
                "share_pw_set": bool(c.get("share_pw")), "host": self.app_host()}

    def app_host(self):
        import socket
        try:
            return socket.gethostname()
        except OSError:
            return "heimserver"

    def summary(self):
        """Kurzfassung für die Kachel auf der Startseite."""
        import disks as D
        c = self.cfg
        if not self.disks and not c.get("data"):
            return None
        last = c["mirror"].get("last") or {}
        st = {"worst": D.worst(self.disks), "count": len(self.disks), "configured": bool(c.get("data")),
              "running": self.mirror_state["running"], "last_ok": last.get("ok"), "last_ts": last.get("ts")}
        e = c.get("data")
        if e and self.mounted("daten"):
            try:
                u = shutil.disk_usage(e["mount"])
                st.update(free_text=D.fmt_size(u.free), used_pct=round((u.total - u.free) / u.total * 100))
            except OSError:
                pass
        return st
