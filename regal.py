# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
regal.py – „Dein Regal“: die Datenplatte im Browser durchstöbern (Seite /regal).

Bewusst vorsichtig:
  * nur für Admins (auf der Platte liegen private Dateien der ganzen Familie)
  * ansehen, suchen, herunterladen, hochladen, Ordner anlegen – KEIN Löschen, Umbenennen oder Überschreiben
  * Bereiche mit „Nur lesen“ bleiben unangetastet
  * alles bleibt innerhalb des Bereichs (keine „..“, keine Verknüpfungen nach außen, keine versteckten Dateien)
  * nur wenn die Datenplatte wirklich eingebunden ist (nie versehentlich auf die Systemplatte schreiben)
"""
import hashlib
import json
import logging
import os
import shutil
import subprocess
import threading
import time
from urllib.parse import parse_qs, quote, urlparse

log = logging.getLogger("hauskern")

HIDE = {"system volume information", "$recycle.bin", "lost+found", "hauskern-sicherung", ".hauskern-nas"}
INLINE = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif",
          ".webp": "image/webp", ".mp4": "video/mp4", ".mov": "video/quicktime", ".pdf": "application/pdf",
          ".m4v": "video/mp4", ".webm": "video/webm", ".heic": "image/heic", ".heif": "image/heif",
          ".txt": "text/plain; charset=utf-8"}
# Vorschau (8.20): Bilder, Videos, PDFs, Text
KIND = {**{e: "image" for e in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif")},
        **{e: "video" for e in (".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv", ".3gp", ".mts")},
        ".pdf": "pdf",
        **{e: "text" for e in (".txt", ".md", ".csv", ".log", ".json", ".ini", ".cfg", ".xml", ".py", ".sh", ".gcode")},
        **{e: "office" for e in (".doc", ".docx", ".odt", ".xls", ".xlsx", ".ods", ".ppt", ".pptx", ".odp", ".rtf")},
        **{e: "3d" for e in (".stl", ".3mf", ".obj", ".step", ".stp", ".f3d")}}
THUMB_PX = {"klein": 360, "gross": 1600}
CACHE_MAX = 3 * 1024 ** 3         # Vorschaubilder höchstens 3 GB, dann fliegen die ältesten raus
_gen_slots = threading.BoundedSemaphore(2)   # der ProDesk soll nebenbei noch Hauskern sein
MAX_ENTRIES = 2000
RESERVE = 1_000_000_000  # so viel bleibt auf der Platte immer frei


class RegalError(Exception):
    pass


def hidden(name, top_of_disk=False):
    n = name.lower()
    return name.startswith(".") or n in HIDE or (top_of_disk and n == "nas")


def areas(nas):
    """Bereiche der Datenplatte, die es gerade wirklich gibt."""
    if not nas.mounted("daten"):
        return []
    out = []
    for f in nas.cfg.get("folders", []):
        p = nas.folder_path(f)
        if p and os.path.isdir(p):
            out.append({"id": f["id"], "name": f["name"], "root": p, "readonly": bool(f.get("readonly"))})
    return out


def area(nas, aid):
    a = next((a for a in areas(nas) if a["id"] == aid), None)
    if not a:
        raise RegalError("Diesen Bereich gibt es gerade nicht – ist die Datenplatte angeschlossen?")
    return a


def resolve(a, rel):
    """Bereich + Unterpfad → echter Pfad. Alles, was aus dem Bereich hinausführen würde, wird abgelehnt."""
    parts = [p for p in str(rel or "").split("/") if p]
    top = a["id"] == "bestand"
    for i, p in enumerate(parts):
        if p in (".", "..") or "\\" in p or "\0" in p or hidden(p, top and i == 0):
            raise RegalError("Ungültiger Pfad")
    root = os.path.realpath(a["root"])
    full = os.path.realpath(os.path.join(root, *parts))
    if full != root and not full.startswith(root.rstrip(os.sep) + os.sep):
        raise RegalError("Ungültiger Pfad")
    return full


def clean_name(name):
    n = str(name or "").strip().rstrip(". ")
    if not n or hidden(n) or any(c in n for c in '/\\:*?"<>|') or any(ord(c) < 32 for c in n) \
            or len(n.encode("utf-8")) > 200:
        raise RegalError("Dieser Name geht nicht (keine Sonderzeichen wie / \\ : * ? \" < > |, nicht mit Punkt beginnen)")
    return n


def entry(path, name):
    st = os.stat(path)
    d = os.path.isdir(path)
    ext = os.path.splitext(name)[1].lower()
    return {"name": name, "dir": d, "size": None if d else st.st_size, "time": int(st.st_mtime),
            "view": not d and ext in INLINE, "kind": "" if d else KIND.get(ext, "")}


# --------------------------------------------------------------------------- #
# Vorschaubilder (nur lesen – an den Daten wird nichts verändert)
# --------------------------------------------------------------------------- #
def _tool(name):
    return shutil.which(name)


def tools():
    """Welche Vorschau-Werkzeuge gibt es auf diesem Rechner?"""
    try:
        import PIL  # noqa: F401
        pil = True
    except ImportError:
        pil = False
    return {"ffmpeg": bool(_tool("ffmpeg")), "pdftoppm": bool(_tool("pdftoppm")),
            "heif": bool(_tool("heif-convert") or _tool("heif-dec")), "pil": pil}


def _run(cmd, timeout=25):
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout,
                       stdin=subprocess.DEVNULL)
    return r.returncode == 0


def cache_dir(app):
    d = os.path.join(getattr(app, "data_dir", None) or os.path.expanduser("~/.config/Hauskern"), "vorschau")
    os.makedirs(d, exist_ok=True)
    return d


def _key(path, size):
    st = os.stat(path)
    raw = f"{path}|{st.st_mtime_ns}|{st.st_size}|{size}".encode("utf-8", "surrogateescape")
    return hashlib.sha1(raw).hexdigest()


def _scale(px):
    return f"scale='min({px},iw)':'min({px},ih)':force_original_aspect_ratio=decrease"


def _make_image(src, dst, px):
    ext = os.path.splitext(src)[1].lower()
    tmp = None
    try:
        if ext in (".heic", ".heif") and (_tool("heif-convert") or _tool("heif-dec")):
            tmp = dst + ".heif.jpg"
            conv = _tool("heif-convert") or _tool("heif-dec")
            if _run([conv, "-q", "90", src, tmp] if conv.endswith("convert") else [conv, src, "-o", tmp], 40) \
                    and os.path.exists(tmp):
                src = tmp
        try:
            from PIL import Image, ImageOps
            with Image.open(src) as im:
                im = ImageOps.exif_transpose(im)
                im.thumbnail((px, px))
                im.convert("RGB").save(dst, "JPEG", quality=82)
            return True
        except Exception:  # noqa: BLE001 – kein Pillow oder Format unbekannt → ffmpeg
            pass
        if _tool("ffmpeg"):
            return _run(["ffmpeg", "-v", "error", "-y", "-i", src, "-frames:v", "1", "-vf", _scale(px),
                         "-q:v", "4", dst])
        return False
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)


def _make_video(src, dst, px):
    if not _tool("ffmpeg"):
        return False
    for ss in ("1", "0"):  # ganz kurze Videos haben bei Sekunde 1 noch kein Bild
        if _run(["ffmpeg", "-v", "error", "-y", "-ss", ss, "-i", src, "-frames:v", "1", "-vf", _scale(px),
                 "-q:v", "4", dst], 40) and os.path.exists(dst) and os.path.getsize(dst) > 0:
            return True
    return False


def _make_pdf(src, dst, px):
    if not _tool("pdftoppm"):
        return False
    base = dst[:-4]
    ok = _run(["pdftoppm", "-jpeg", "-jpegopt", "quality=82", "-f", "1", "-l", "1", "-singlefile",
               "-scale-to", str(px), src, base], 40)
    return ok and os.path.exists(base + ".jpg")


def duration(path):
    """Länge eines Videos in Sekunden (oder None)."""
    if not _tool("ffprobe"):
        return None
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                           capture_output=True, text=True, timeout=15)
        return round(float(r.stdout.strip()))
    except (ValueError, OSError, subprocess.SubprocessError):
        return None


def thumb(app, path, size="klein"):
    """Vorschaubild (JPEG) für eine Datei – aus dem Zwischenspeicher oder frisch erzeugt. None = geht nicht."""
    kind = KIND.get(os.path.splitext(path)[1].lower())
    if kind not in ("image", "video", "pdf"):
        return None
    px = THUMB_PX.get(size, 360)
    cdir = cache_dir(app)
    key = _key(path, px)
    dst = os.path.join(cdir, key[:2], key + ".jpg")
    if os.path.exists(dst):
        try:
            os.utime(dst)  # „zuletzt benutzt“ fürs Aufräumen
        except OSError:
            pass
        return dst
    bad = dst + ".fehlt"
    if os.path.exists(bad) and time.time() - os.path.getmtime(bad) < 7 * 86400:
        return None  # ging vor Kurzem schon nicht – nicht bei jedem Öffnen neu probieren
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst[:-4] + f".{os.getpid()}.{threading.get_ident()}.jpg"
    if not _gen_slots.acquire(timeout=30):
        return None
    try:
        fn = {"image": _make_image, "video": _make_video, "pdf": _make_pdf}[kind]
        try:
            ok = fn(path, tmp, px) and os.path.exists(tmp) and os.path.getsize(tmp) > 0
        except (OSError, subprocess.SubprocessError) as e:
            log.info("Regal-Vorschau: %s", e)
            ok = False
        if ok:
            os.replace(tmp, dst)
            return dst
        open(bad, "w").close()
        return None
    finally:
        _gen_slots.release()
        if os.path.exists(tmp):
            os.remove(tmp)


def prune_cache(app, limit=CACHE_MAX):
    """Zwischenspeicher klein halten (älteste zuerst)."""
    files = []
    total = 0
    for r, _, fs in os.walk(cache_dir(app)):
        for f in fs:
            p = os.path.join(r, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            files.append((st.st_mtime, st.st_size, p))
            total += st.st_size
    files.sort()
    for _t, sz, p in files:
        if total <= limit * 0.8:
            break
        try:
            os.remove(p)
            total -= sz
        except OSError:
            pass
    return total


def peek(path, max_bytes=6000, max_lines=60):
    """Anfang einer Textdatei."""
    with open(path, "rb") as f:
        raw = f.read(max_bytes)
    for enc in ("utf-8", "cp1252"):
        try:
            txt = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        txt = raw.decode("utf-8", "replace")
    lines = txt.splitlines()
    return "\n".join(lines[:max_lines]), len(raw) >= max_bytes or len(lines) > max_lines


def listing(nas, aid, rel):
    a = area(nas, aid)
    p = resolve(a, rel)
    if not os.path.isdir(p):
        raise RegalError("Ordner nicht gefunden")
    at_top = a["id"] == "bestand" and p == os.path.realpath(a["root"])
    out, more = [], False
    with os.scandir(p) as it:
        for e in it:
            if hidden(e.name, at_top) or e.is_symlink():
                continue
            if len(out) >= MAX_ENTRIES:
                more = True
                break
            try:
                out.append(entry(e.path, e.name))
            except OSError:
                continue
    out.sort(key=lambda x: (not x["dir"], x["name"].lower()))
    return {"ok": True, "entries": out, "more": more, "readonly": a["readonly"]}


def search(nas, query, limit=200, seconds=8):
    q = str(query or "").strip().lower()
    if len(q) < 2:
        raise RegalError("Bitte mindestens 2 Zeichen eingeben")
    hits, until, more = [], time.time() + seconds, False
    for a in areas(nas):
        root = os.path.realpath(a["root"])
        for folder, dirs, files in os.walk(root):
            top = a["id"] == "bestand" and folder == root
            dirs[:] = [d for d in dirs if not hidden(d, top) and not os.path.islink(os.path.join(folder, d))]
            rel = os.path.relpath(folder, root).replace(os.sep, "/")
            rel = "" if rel == "." else rel
            for n in dirs + files:
                p = os.path.join(folder, n)
                if q in n.lower() and not hidden(n, top) and not os.path.islink(p):
                    try:
                        hits.append(dict(entry(p, n), area=a["id"], area_name=a["name"], path=rel))
                    except OSError:
                        continue
            if len(hits) >= limit or time.time() > until:
                more = True
                break
        if more:
            break
    return {"ok": True, "entries": hits[:limit], "more": more}


def make_dir(nas, aid, rel, name):
    a = area(nas, aid)
    if a["readonly"]:
        raise RegalError("Dieser Bereich ist nur zum Lesen")
    p = os.path.join(resolve(a, rel), clean_name(name))
    if os.path.lexists(p):
        raise RegalError("Das gibt es schon")
    os.mkdir(p)


def free_name(folder, name):
    """Legt eine neue, leere Zieldatei an – vorhandene werden nie überschrieben („Foto (2).jpg“)."""
    stem, ext = os.path.splitext(name)
    for i in range(1, 1000):
        n = name if i == 1 else f"{stem} ({i}){ext}"
        p = os.path.join(folder, n)
        try:
            with open(p, "xb"):
                return p
        except FileExistsError:
            continue
    raise RegalError("Zu viele Dateien mit diesem Namen")


def upload(nas, aid, rel, name, stream, length):
    a = area(nas, aid)
    if a["readonly"]:
        raise RegalError("Dieser Bereich ist nur zum Lesen")
    folder = resolve(a, rel)
    name = clean_name(name)
    if not os.path.isdir(folder):
        raise RegalError("Ordner nicht gefunden")
    if shutil.disk_usage(folder).free < length + RESERVE:
        raise RegalError("Dafür ist auf der Platte nicht genug Platz")
    tmp = os.path.join(folder, f".hochladen-{os.getpid()}-{time.monotonic_ns()}.teil")
    try:
        with open(tmp, "xb") as f:
            left = length
            while left > 0:
                chunk = stream.read(min(1024 * 1024, left))
                if not chunk:
                    raise RegalError("Übertragung abgebrochen")
                f.write(chunk)
                left -= len(chunk)
        target = free_name(folder, name)
        os.replace(tmp, target)
        return os.path.basename(target)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


_last_prune = [0.0]


def overview(app):
    import health
    nas = app.nas
    if time.time() - _last_prune[0] > 86400:
        _last_prune[0] = time.time()
        threading.Thread(target=lambda: prune_cache(app), daemon=True, name="Regal-Aufräumen").start()
    ars = areas(nas)
    spines = [{"area": a["id"], "path": "", "name": a["name"], "readonly": a["readonly"]} for a in ars]
    best = next((a for a in ars if a["id"] == "bestand"), None)
    if best:  # sortierte Ordner bekommen eigene Fächer
        s = os.path.join(best["root"], "Sortiert")
        if os.path.isdir(s) and not os.path.islink(s):
            subs = [{"area": "bestand", "path": "Sortiert/" + n, "name": n, "readonly": True}
                    for n in sorted(os.listdir(s)) if not hidden(n) and os.path.isdir(os.path.join(s, n)) and not os.path.islink(os.path.join(s, n))]
            order = ["Dokumente", "Bilder", "Videos", "3D-Druck", "Sonstiges"]
            subs.sort(key=lambda x: order.index(x["name"]) if x["name"] in order else len(order))
            spines = subs + spines
    disk = None
    if ars:
        u = shutil.disk_usage(nas.mount_of("daten"))
        disk = {"free": u.free, "total": u.total}
    mirror = nas.cfg.get("mirror", {}).get("last") or {}
    bk = app.backup_cfg()
    mem = health.meminfo()
    try:
        load = round(min(100, os.getloadavg()[0] / (os.cpu_count() or 1) * 100))
    except (AttributeError, OSError):
        load = None
    return {"ok": True, "spines": spines, "disk": disk, "load": load, "mem": mem, "temp": health.cpu_temp(),
            "mirror": {"ts": mirror.get("ts"), "ok": mirror.get("ok")} if nas.cfg.get("backup") else None,
            "hk_backup": {"ts": bk.get("last"), "ok": bk.get("last_ok", True)}}


# --------------------------------------------------------------------------- #
# Weboberfläche
# --------------------------------------------------------------------------- #
def _admin(h):
    u = h._need()
    if u and not u.get("admin"):
        h._send(403, {"ok": False, "msg": "Das Regal ist nur für Admins 🔒"})
        return None
    return u


def _q(h):
    return {k: v[0] for k, v in parse_qs(urlparse(h.path).query).items()}


def handle_get(h, srv, path):
    if path in ("/regal", "/regal/"):
        h._send(200, PAGE, "text/html; charset=utf-8")
        return True
    if not path.startswith("/api/regal/"):
        return False
    if not _admin(h):
        return True
    q, nas = _q(h), srv.api.nas
    try:
        if path == "/api/regal/overview":
            h._send(200, overview(srv.api))
        elif path == "/api/regal/list":
            h._send(200, listing(nas, q.get("area"), q.get("path")))
        elif path == "/api/regal/search":
            h._send(200, search(nas, q.get("q")))
        elif path == "/api/regal/thumb":
            p = resolve(area(nas, q.get("area")), q.get("path"))
            if not os.path.isfile(p):
                raise RegalError("Datei nicht gefunden")
            t = thumb(srv.api, p, "gross" if q.get("size") == "gross" else "klein")
            if not t:
                h._send(404, {"ok": False, "msg": "keine Vorschau"})
            else:
                h._send_file(t, "image/jpeg", {"X-Content-Type-Options": "nosniff"})
        elif path == "/api/regal/info":
            p = resolve(area(nas, q.get("area")), q.get("path"))
            if not os.path.isfile(p):
                raise RegalError("Datei nicht gefunden")
            kind = KIND.get(os.path.splitext(p)[1].lower(), "")
            out = {"ok": True, "kind": kind}
            if kind == "video":
                out["duration"] = duration(p)
            elif kind == "text":
                out["text"], out["cut"] = peek(p)
            h._send(200, out)
        elif path == "/api/regal/file":
            p = resolve(area(nas, q.get("area")), q.get("path"))
            if not os.path.isfile(p):
                raise RegalError("Datei nicht gefunden")
            name = os.path.basename(p)
            ctype = INLINE.get(os.path.splitext(name)[1].lower())
            how = "inline" if ctype and not q.get("dl") else "attachment"
            h._send_file(p, ctype if how == "inline" else "application/octet-stream",
                         {"Content-Disposition": f"{how}; filename*=UTF-8''{quote(name, safe='')}",
                          "X-Content-Type-Options": "nosniff"})
        else:
            h._send(404, {"ok": False, "msg": "nicht gefunden"})
    except RegalError as e:
        h._send(400, {"ok": False, "msg": str(e)})
    except OSError as e:
        h._send(400, {"ok": False, "msg": f"Die Platte meldet: {e.strerror or e}"})
    return True


def handle_post(h, srv, path):
    if not path.startswith("/api/regal/"):
        return False
    h.close_connection = True  # abgelehnte Uploads sollen keine Reste in der Verbindung lassen
    if not _admin(h):
        return True
    if h.headers.get("X-Hauskern-Regal") != "1":  # fremde Webseiten können diesen Kopf nicht setzen
        h._send(403, {"ok": False, "msg": "Anfrage abgelehnt"})
        return True
    q, nas = _q(h), srv.api.nas
    try:
        if path == "/api/regal/upload":
            length = int(h.headers.get("Content-Length") or -1)
            if length < 0:
                raise RegalError("Dateigröße fehlt")
            name = upload(nas, q.get("area"), q.get("path"), q.get("name"), h.rfile, length)
            log.info("Regal: Datei hochgeladen")
            h._send(200, {"ok": True, "msg": f"{name} hochgeladen"})
        elif path == "/api/regal/mkdir":
            make_dir(nas, q.get("area"), q.get("path"), q.get("name"))
            h._send(200, {"ok": True, "msg": "Ordner angelegt"})
        else:
            h._send(404, {"ok": False, "msg": "nicht gefunden"})
    except (RegalError, ValueError) as e:
        h._send(400, {"ok": False, "msg": str(e)})
    except OSError as e:
        h._send(400, {"ok": False, "msg": f"Die Platte meldet: {e.strerror or e}"})
    return True


PAGE = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Hauskern · Regal</title><style>
:root{--g:#14352c;--m:#9be3c4;--p:#ffb08a;--bg:#e9f1ed;--mut:#4f675f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--g);font:15px -apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1320px;width:100%;margin:0 auto;padding:20px 16px 40px;display:flex;flex-direction:column;gap:20px}
h1,h2,.serif{font-family:Georgia,"Times New Roman",serif;margin:0}
.top{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}
nav{display:flex;flex-wrap:wrap;gap:4px;background:var(--g);padding:6px;border-radius:30px}
nav a{color:#dcefe7;text-decoration:none;font-weight:700;padding:12px 14px;border-radius:22px}nav a.on{background:var(--m);color:var(--g)}
input[type=search]{height:44px;border:0;border-radius:22px;padding:0 18px;font:inherit;width:240px;max-width:100%}
.board{background:var(--g);color:#fff;border-radius:28px;padding:22px 22px 0}
.head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:10px;margin-bottom:12px}
.head h1{font-size:36px}.head em{color:var(--p)}
.shelf{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;border-bottom:12px solid #c98d6b;min-height:60px}
.spine{flex:1 1 130px;max-width:260px;height:150px;border:4px solid transparent;border-radius:18px 18px 4px 4px;color:var(--g);font:inherit;text-align:left;display:flex;flex-direction:column;justify-content:flex-end;gap:4px;padding:14px;cursor:pointer;overflow:hidden}
.spine b{font:600 20px Georgia,serif;overflow-wrap:anywhere}.spine small{font-size:12px}
.spine:not(.on){margin-top:14px;height:136px}.spine.on{border-color:var(--g);outline:2px solid var(--g)}
input[type=file]{display:none}.side,.card{min-width:0}
.cols{display:flex;flex-wrap:wrap;gap:20px;align-items:flex-start}
.card{background:#fff;border-radius:24px;box-shadow:0 8px 24px rgba(20,53,44,.08);padding:20px}
.main{flex:999 1 520px;min-width:0}.side{flex:1 1 280px;display:flex;flex-direction:column;gap:20px}
.bar{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;align-items:center;margin-bottom:12px}
button.b,label.b{min-height:44px;border:0;border-radius:22px;padding:11px 20px;background:var(--bg);color:var(--g);font-family:inherit;font-size:15px;font-weight:700;cursor:pointer}
label.b{background:var(--p)}
.crumbs{color:var(--mut);font-size:13px;overflow-wrap:anywhere}.crumbs a{color:var(--g);cursor:pointer;text-decoration:underline}
.row{display:flex;align-items:center;gap:12px;padding:11px 14px;border-radius:14px;background:#f4f8f6;margin-top:8px;color:inherit;text-decoration:none;width:100%;border:0;font:inherit;text-align:left}
button.row,a.name{cursor:pointer}.row .n{flex:1;min-width:0;overflow-wrap:anywhere;font-weight:600;color:inherit;text-decoration:none}
.row small{color:var(--mut);white-space:nowrap}.ico{width:26px;text-align:center}
.dl{color:var(--g);text-decoration:none;padding:8px 12px;border-radius:14px;background:#fff;font-weight:700}
.meter{height:10px;border-radius:9px;background:var(--bg);margin:6px 0}.meter i{display:block;height:10px;border-radius:9px;background:#3d9b7a}
.mut{color:var(--mut);font-size:13px}#msg{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);background:var(--g);color:#fff;padding:12px 20px;border-radius:22px;display:none;max-width:92vw}
.lin{background:#fff;border-radius:24px;padding:24px;text-align:center}.lin a{color:var(--g);font-weight:700}
.ico img{width:40px;height:40px;object-fit:cover;border-radius:8px;display:block}.ico.th{width:40px}
.vt{display:flex;background:var(--bg);border-radius:20px;padding:3px}.vt button{border:0;background:none;font:inherit;font-weight:700;padding:8px 12px;border-radius:17px;color:var(--g);cursor:pointer;min-height:38px}.vt button.on{background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.12)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin-top:8px}
.tile{position:relative;aspect-ratio:1;border:0;padding:0;border-radius:14px;overflow:hidden;background:#f4f8f6;cursor:pointer;color:var(--g);font:inherit}
.tile img{width:100%;height:100%;object-fit:cover;display:block}.tile .fi{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;padding:8px;text-align:center;font-size:12px;overflow-wrap:anywhere}.tile .fi b{font-size:34px}
.tile .cap{position:absolute;left:0;right:0;bottom:0;padding:16px 8px 6px;background:linear-gradient(transparent,rgba(0,0,0,.55));color:#fff;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:left}
.tile .pl{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:44px;height:44px;border-radius:50%;background:rgba(0,0,0,.5);color:#fff;display:flex;align-items:center;justify-content:center;font-size:18px}
.tile .du{position:absolute;right:6px;top:6px;background:rgba(0,0,0,.55);color:#fff;font-size:11px;padding:2px 6px;border-radius:8px}
.tile.dir .fi b{font-size:40px}.tile .pdf{position:absolute;left:6px;top:6px;background:#c0392b;color:#fff;font-size:10px;font-weight:800;padding:2px 5px;border-radius:5px}
#lb{position:fixed;inset:0;background:#000;z-index:50;display:none;flex-direction:column;color:#fff;touch-action:pan-y}
#lb .lt{display:flex;align-items:center;gap:8px;padding:calc(env(safe-area-inset-top) + 8px) 10px 8px;background:rgba(0,0,0,.6)}
#lb .lt b{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:600}
#lb .lt a,#lb .lt button{color:#fff;background:rgba(255,255,255,.14);border:0;border-radius:18px;padding:9px 13px;font:inherit;font-weight:700;text-decoration:none;cursor:pointer;min-height:40px}
#lb .st{flex:1;display:flex;align-items:center;justify-content:center;overflow:hidden;position:relative}
#lb .st img,#lb .st video{max-width:100%;max-height:100%;object-fit:contain;transition:transform .2s}
#lb .st pre{background:#111;color:#e8e8e8;max-width:100%;max-height:100%;overflow:auto;margin:0;padding:16px;white-space:pre-wrap;font-size:13px;border-radius:10px;width:min(900px,96vw);box-sizing:border-box}
#lb .nv{position:absolute;top:50%;transform:translateY(-50%);background:rgba(255,255,255,.15);border:0;color:#fff;width:46px;height:46px;border-radius:50%;font-size:22px;cursor:pointer}
#lb .nv.l{left:8px}#lb .nv.r{right:8px}#lb .lf{padding:8px 12px calc(env(safe-area-inset-bottom) + 10px);font-size:12px;color:#bbb;text-align:center}
#lb .ph{display:flex;flex-direction:column;align-items:center;gap:14px;text-align:center;padding:20px}#lb .ph b{font-size:60px}
@media(hover:none){#lb .nv{display:none}}
@media(max-width:600px){.grid{grid-template-columns:repeat(3,1fr);gap:4px}.tile{border-radius:8px}.tile .cap{display:none}.tile.dir .cap,.tile.doc .cap{display:block}.main,.side{flex:1 1 100%}.top input{width:100%}.bar>div{max-width:100%}.row{gap:8px;padding:10px}.row small:not(.t){white-space:normal;overflow-wrap:anywhere;min-width:0}.spine,.spine:not(.on){flex-basis:100%;max-width:none;height:auto!important;min-height:52px;margin-top:0!important;border-radius:14px;flex-direction:row;justify-content:space-between;align-items:center;padding:12px}.shelf{border-bottom:0;padding-bottom:16px}.row small.t{display:none}}
</style></head><body><div class="wrap">
<div class="top"><div class="serif" style="font-size:22px;font-weight:700">Hauskern · Speicher</div>
<nav><a class="on" href="/regal">Regal</a><a href="/nas">Platten &amp; Sicherung</a><a href="/">Zuhause</a></nav>
<input type="search" id="q" placeholder="Suchen, z. B. Zeugnis" aria-label="Suchen"></div>
<div id="lock" class="lin" hidden></div>
<div id="app" hidden style="flex-direction:column;gap:20px">
<section class="board"><div class="head"><h1>Dein <em>Regal</em></h1><div id="disk"></div></div><div class="shelf" id="shelf"></div></section>
<div class="cols"><section class="card main"><div class="bar"><div style="min-width:0"><h2 id="title"></h2><div class="crumbs" id="crumbs"></div></div>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><div class="vt" id="vt"><button data-v="liste">☰ Liste</button><button data-v="galerie">▦ Galerie</button></div>
<div id="tools" style="display:flex;gap:8px"><button class="b" id="mk">Neuer Ordner</button><label class="b">Hochladen<input type="file" id="up" multiple hidden></label></div></div></div>
<div id="list"></div></section>
<aside class="side"><div class="card"><h2 style="font-size:20px;margin-bottom:8px">Alles gesichert?</h2><div id="safe"></div></div>
<div class="card"><h2 style="font-size:20px;margin-bottom:8px">Puls des Servers</h2><div id="pulse"></div></div></aside></div></div></div>
<div id="msg" role="status"></div>
<div id="lb" role="dialog" aria-modal="true"><div class="lt"><button id="lbx" aria-label="Schließen">✕</button><b id="lbn"></b><a id="lbd" href="#" aria-label="Herunterladen">⬇</a></div>
<div class="st" id="lbs"></div><div class="lf" id="lbf"></div></div>
<script>
const $=s=>document.querySelector(s);let O=null,cur={area:"",path:"",name:""};
const COL=["#ffd9c7","#9be3c4","#ffb08a","#c9e8dc","#dfe6e3","#f6e3a1"];
function el(t,a,...k){const e=document.createElement(t);for(const[n,v]of Object.entries(a||{})){if(n==="on")e.onclick=v;else e.setAttribute(n,v)}e.append(...k.filter(x=>x!=null));return e}
const size=n=>n>=1e12?(n/1e12).toFixed(1).replace(".",",")+" TB":n>=1e9?(n/1e9).toFixed(1).replace(".",",")+" GB":n>=1e6?(n/1e6).toFixed(1).replace(".",",")+" MB":Math.max(1,Math.round(n/1e3))+" kB";
const when=t=>t?new Date(t*1000).toLocaleString("de-DE",{day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit"}):"";
function toast(t){const m=$("#msg");m.textContent=t;m.style.display="block";clearTimeout(m.t);m.t=setTimeout(()=>m.style.display="none",4000)}
async function api(u,o){const r=await fetch(u,Object.assign({credentials:"same-origin"},o));const j=await r.json().catch(()=>({}));
 if(r.status===401){lock("Bitte zuerst anmelden: ",true);throw 0}if(!r.ok){if(r.status===403&&!o)lock(j.msg||j.error,false);else toast(j.msg||j.error||"Fehler");throw 0}return j}
function lock(t,link){$("#app").hidden=true;$("#app").style.display="none";const l=$("#lock");l.hidden=false;l.textContent=t;if(link)l.append(el("a",{href:"/?weiter=regal"},"Zur Anmeldung"))}
const qs=o=>new URLSearchParams(o).toString();
const file=(a,p,dl)=>"/api/regal/file?"+qs(dl?{area:a,path:p,dl:1}:{area:a,path:p});
function shelf(){$("#shelf").replaceChildren(...O.spines.map((s,i)=>{const on=s.area===cur.area&&(cur.path===s.path||(s.path&&cur.path.startsWith(s.path+"/")));
 const b=el("button",{class:"spine"+(on?" on":""),on:()=>open(s.area,s.path,s.name)},el("b",{},s.name),el("small",{},s.readonly?"nur lesen":"lesen & ablegen"));b.style.background=COL[i%COL.length];return b}))}
const ICON={image:"🖼",video:"🎬",pdf:"📕",text:"📝",office:"📄","3d":"🧊"};
const thumb=(a,p,big)=>"/api/regal/thumb?"+qs(big?{area:a,path:p,size:"gross"}:{area:a,path:p});
const hasThumb=e=>["image","video","pdf"].includes(e.kind);
function icoFor(a,p,e){if(!hasThumb(e))return el("span",{class:"ico"},ICON[e.kind]||"📄");const i=el("img",{loading:"lazy",alt:"",src:thumb(a,p)});
 const s=el("span",{class:"ico th"},i);i.onerror=()=>s.replaceChildren(ICON[e.kind]||"📄");return s}
let VIEW=null,LIST=[],LB=-1;
try{VIEW=localStorage.getItem("regal_view")}catch(e){}
function setView(v,save){if(save){VIEW=v;try{localStorage.setItem("regal_view",v)}catch(e){}}document.querySelectorAll("#vt button").forEach(b=>b.classList.toggle("on",b.dataset.v===v))}
function viewable(e){return !e.dir&&(["image","video","pdf","text"].includes(e.kind))}
function tile(a,folder,e){const p=(folder?folder+"/":"")+e.name;
 if(e.dir)return el("button",{class:"tile dir",on:()=>open(a,p,e.name)},el("span",{class:"fi"},el("b",{},"📁"),e.name));
 const t=el("button",{class:"tile"+(hasThumb(e)?"":" doc"),on:()=>show(a,p,e)});
 if(hasThumb(e)){const i=el("img",{loading:"lazy",alt:e.name,src:thumb(a,p)});i.onerror=()=>i.replaceWith(el("span",{class:"fi"},el("b",{},ICON[e.kind]||"📄"),e.name));t.append(i)}
 else t.append(el("span",{class:"fi"},el("b",{},ICON[e.kind]||"📄"),e.name));
 if(e.kind==="video")t.append(el("span",{class:"pl"},"▶"));if(e.kind==="pdf")t.append(el("span",{class:"pdf"},"PDF"));
 t.append(el("span",{class:"cap"},e.name));return t}
function show(a,p,e){if(!viewable(e)){location.href=file(a,p,1);return}
 LB=LIST.findIndex(x=>x.a===a&&x.p===p);if(LB<0){LIST=[{a,p,e}];LB=0}lbRender();$("#lb").style.display="flex";document.body.style.overflow="hidden";
 try{history.pushState({lb:1},"")}catch(x){}}
function lbClose(back){const v=$("#lbs video");if(v)v.pause();$("#lb").style.display="none";$("#lbs").replaceChildren();document.body.style.overflow="";if(back)try{history.back()}catch(x){}}
window.addEventListener("popstate",()=>{if($("#lb").style.display==="flex")lbClose(false)});
async function lbRender(){const it=LIST[LB];if(!it)return;const{a,p,e}=it,st=$("#lbs");$("#lbn").textContent=e.name;$("#lbd").href=file(a,p,1);
 $("#lbf").textContent=(LIST.length>1?(LB+1)+" / "+LIST.length+" · ":"")+size(e.size)+" · "+when(e.time);
 let m;if(e.kind==="image"){m=el("img",{alt:e.name,src:thumb(a,p,true)});m.onerror=()=>{if(e.view)m.src=file(a,p);else st.replaceChildren(ph(e,a,p))}}
 else if(e.kind==="video"){m=el("video",{src:file(a,p),controls:"",playsinline:"",preload:"metadata",poster:thumb(a,p,true)});
  m.onerror=()=>st.replaceChildren(ph(e,a,p,"Dieses Video kann der Browser nicht abspielen – auf dem iPhone klappt es meist, sonst herunterladen."))}
 else if(e.kind==="pdf"){m=el("div",{class:"ph"});const i=el("img",{alt:"",src:thumb(a,p,true),style:"max-height:60vh;max-width:90vw;border-radius:6px;background:#fff"});i.onerror=()=>i.remove();
  m.append(i,el("a",{href:file(a,p),target:"_blank",rel:"noopener",style:"color:#fff;background:#c0392b;padding:12px 18px;border-radius:22px;font-weight:700;text-decoration:none"},"PDF öffnen"))}
 else if(e.kind==="text"){m=el("pre",{},"lädt …");api("/api/regal/info?"+qs({area:a,path:p})).then(j=>{m.textContent=j.text+(j.cut?"\\n\\n… (gekürzt – zum Lesen herunterladen)":"")}).catch(()=>{})}
 st.replaceChildren(m);
 if(LIST.length>1){st.append(el("button",{class:"nv l","aria-label":"Vorheriges",on:()=>lbGo(-1)},"‹"),el("button",{class:"nv r","aria-label":"Nächstes",on:()=>lbGo(1)},"›"))}
 if(e.kind==="video")api("/api/regal/info?"+qs({area:a,path:p})).then(j=>{if(j.duration&&LIST[LB]===it)$("#lbf").textContent+=" · "+dur(j.duration)}).catch(()=>{});
 const n=LIST[LB+1];if(n&&n.e.kind==="image")new Image().src=thumb(n.a,n.p,true)}
function ph(e,a,p,t){return el("div",{class:"ph"},el("b",{},ICON[e.kind]||"📄"),el("div",{},t||e.name),el("a",{href:file(a,p,1),style:"color:#fff;font-weight:700"},"Herunterladen"))}
const dur=s=>Math.floor(s/60)+":"+String(s%60).padStart(2,"0");
function lbGo(d){const v=$("#lbs video");if(v)v.pause();LB=(LB+d+LIST.length)%LIST.length;lbRender()}
(()=>{let x0=null,y0=0;const s=$("#lbs");s.addEventListener("touchstart",e=>{if(e.touches.length===1){x0=e.touches[0].clientX;y0=e.touches[0].clientY}},{passive:true});
 s.addEventListener("touchend",e=>{if(x0==null)return;const dx=e.changedTouches[0].clientX-x0,dy=e.changedTouches[0].clientY-y0;x0=null;
  if(Math.abs(dx)>60&&Math.abs(dx)>Math.abs(dy)*1.5&&LIST.length>1)lbGo(dx<0?1:-1);else if(dy>110&&Math.abs(dy)>Math.abs(dx)*1.5)lbClose(true)},{passive:true})})();
$("#lbx").onclick=()=>lbClose(true);
document.addEventListener("keydown",e=>{if($("#lb").style.display!=="flex")return;if(e.key==="Escape")lbClose(true);else if(e.key==="ArrowRight")lbGo(1);else if(e.key==="ArrowLeft")lbGo(-1)});
document.querySelectorAll("#vt button").forEach(b=>b.onclick=()=>{setView(b.dataset.v,true);render()});
let LAST=null;
function render(){if(!LAST)return;const{a,path,entries,where}=LAST;const L=$("#list");
 LIST=entries.filter(viewable).map(e=>({a:e.area||a,p:where?(e.path?e.path+"/":"")+e.name:(path?path+"/":"")+e.name,e}));
 const media=entries.filter(e=>hasThumb(e)).length,auto=media>0&&media>=entries.filter(e=>!e.dir).length/2?"galerie":"liste";
 const v=VIEW||auto;setView(v,false);
 if(v==="galerie"&&!where){L.replaceChildren(el("div",{class:"grid"},...entries.map(e=>tile(a,path,e))))}
 else L.replaceChildren(...entries.map(e=>where?row(e.area,e.path,e,where(e)):row(a,path,e)))}
function row(a,folder,e,where){const p=(folder?folder+"/":"")+e.name;
 if(e.dir)return el("button",{class:"row",on:()=>open(a,p,e.name)},el("span",{class:"ico"},"📁"),el("span",{class:"n"},e.name),where?el("small",{},where):null);
 const name=viewable(e)?el("a",{class:"n",href:"#",on:ev=>{ev.preventDefault();show(a,p,e)}},e.name):e.view?el("a",{class:"n",href:file(a,p),target:"_blank",rel:"noopener"},e.name):el("span",{class:"n"},e.name);
 return el("div",{class:"row"},icoFor(a,p,e),name,where?el("small",{},where):el("small",{class:"t"},when(e.time)),el("small",{},size(e.size)),el("a",{class:"dl",href:file(a,p,1),"aria-label":e.name+" herunterladen"},"⬇"))}
async function open(a,path,name){const j=await api("/api/regal/list?"+qs({area:a,path}));const top=O.spines.find(s=>s.area===a&&s.path===path);
 cur={area:a,path,name:name||path.split("/").pop()||(top&&top.name)||""};$("#q").value="";shelf();$("#title").textContent=cur.name;
 const base=O.spines.find(s=>s.area===a&&!s.path),parts=path?path.split("/"):[];const c=$("#crumbs");c.replaceChildren(el("a",{on:()=>open(a,"",base&&base.name)},base?base.name:"Bereich"));
 parts.forEach((x,i)=>c.append(" › ",el("a",{on:()=>open(a,parts.slice(0,i+1).join("/"),x)},x)));
 $("#tools").style.display=j.readonly?"none":"flex";
 LAST={a,path,entries:j.entries};render();$("#vt").style.display="flex";if(!j.entries.length)$("#list").append(el("p",{class:"mut"},"Hier ist noch nichts."));if(j.more)$("#list").append(el("p",{class:"mut"},"Nur die ersten 2000 Einträge – am PC im Explorer siehst du alle."))}
async function find(){const q=$("#q").value.trim();if(q.length<2)return;$("#title").textContent="Suche läuft …";const j=await api("/api/regal/search?"+qs({q}));
 $("#title").textContent="Treffer für „"+q+"“";$("#crumbs").textContent=j.entries.length+" gefunden"+(j.more?" (Suche gekürzt)":"");$("#tools").style.display="none";
 LAST={a:"",path:"",entries:j.entries,where:e=>e.area_name+(e.path?" › "+e.path:"")};$("#vt").style.display="none";render()}
function meter(label,val,pct){const m=el("div",{style:"margin-bottom:10px"},el("div",{style:"display:flex;justify-content:space-between"},el("b",{},label),el("span",{},val)));
 if(pct!=null){const i=el("i",{});i.style.width=Math.max(2,Math.min(100,pct))+"%";m.append(el("div",{class:"meter"},i))}return m}
function side(){const s=$("#safe");const m=O.mirror,h=O.hk_backup;
 s.replaceChildren(el("p",{},"Platte: ",el("b",{},!m?"noch keine Sicherungsplatte":!m.ts?"noch nicht gesichert":(m.ok?"ja, ":"⚠ fehlgeschlagen, ")+when(m.ts))),
  el("p",{},"Hauskern: ",el("b",{},!h.ts?"noch nicht gesichert":(h.ok?"ja, ":"⚠ fehlgeschlagen, ")+when(h.ts))));
 const p=$("#pulse");p.replaceChildren();if(O.load!=null)p.append(meter("Prozessor",O.load+" %",O.load));
 if(O.mem)p.append(meter("Arbeitsspeicher",size(O.mem.total-O.mem.available),(1-O.mem.available/O.mem.total)*100));
 if(O.temp)p.append(meter("Temperatur",Math.round(O.temp)+" °C",null));
 if(O.disk)p.append(meter("Datenplatte",size(O.disk.free)+" frei",(1-O.disk.free/O.disk.total)*100))}
async function start(){O=await api("/api/regal/overview");$("#app").hidden=false;$("#app").style.display="flex";
 $("#disk").textContent=O.disk?"Datenplatte "+size(O.disk.total):"Noch keine Datenplatte";side();shelf();
 if(O.spines.length)open(O.spines[0].area,O.spines[0].path,O.spines[0].name);
 else{$("#title").textContent="Noch leer";$("#tools").style.display="none";$("#list").replaceChildren(el("p",{},"Schließ die Datenplatte an den Server an und richte sie unter ",el("a",{href:"/nas"},"Platten & Sicherung")," ein."))}}
const post=(u,body)=>api(u,{method:"POST",headers:{"X-Hauskern-Regal":"1"},body});
$("#mk").onclick=async()=>{const n=prompt("Name des neuen Ordners");if(!n)return;try{const j=await post("/api/regal/mkdir?"+qs({area:cur.area,path:cur.path,name:n}));toast(j.msg);open(cur.area,cur.path,cur.name)}catch(e){}};
$("#up").onchange=async ev=>{const fs=[...ev.target.files],to=Object.assign({},cur);ev.target.value="";let ok=0;
 for(const[i,f]of fs.entries()){toast("Lade hoch "+(i+1)+" von "+fs.length+" …");$("#msg").style.display="block";clearTimeout($("#msg").t);
  try{await post("/api/regal/upload?"+qs({area:to.area,path:to.path,name:f.name}),f);ok++}catch(e){}}
 toast(ok+" von "+fs.length+" hochgeladen");if(cur.area===to.area&&cur.path===to.path)open(to.area,to.path,to.name)};
$("#q").addEventListener("keydown",e=>{if(e.key==="Enter")find()});
start().catch(()=>{});
</script></body></html>"""
