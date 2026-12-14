# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
ghupdate.py – neue Versionen direkt von der GitHub-Projektseite (nur Consumer-Variante).

Einmal am Tag fragt Hauskern die öffentliche Release-Liste ab (eine einzige Anfrage, ohne Daten über dich).
Gibt es eine neuere Version, fragt Hauskern nach und lädt die ZIP. Installiert wird über den normalen Updater:
die digitale Unterschrift wird dabei wie immer geprüft – eine veränderte ZIP wird abgelehnt.
Abschaltbar: "update_github": false in config.json (bzw. in den Einstellungen).
"""
import json
import re
import urllib.error
import urllib.request

import updater

API = "https://api.github.com/repos/{repo}/releases/latest"
UA = "Hauskern-Updatepruefung"


class GhError(Exception):
    pass


def _open(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        raise GhError(f"GitHub meldet HTTP {e.code}") from None
    except (urllib.error.URLError, OSError) as e:
        raise GhError(f"GitHub nicht erreichbar ({getattr(e, 'reason', e)})") from None


def latest(repo, timeout=12):
    """→ {"version", "url", "size", "notes", "page"} der neuesten Consumer-ZIP oder None."""
    if not repo or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        return None
    with _open(API.format(repo=repo), timeout) as r:
        try:
            j = json.loads(r.read(1_000_000) or b"{}")
        except ValueError:
            raise GhError("Unerwartete Antwort von GitHub") from None
    if j.get("draft") or j.get("prerelease"):
        return None
    for a in j.get("assets") or []:
        m = re.fullmatch(r"Consumer-Hauskern-(\d+(?:\.\d+)+)\.zip", a.get("name") or "")
        if m and str(a.get("browser_download_url", "")).startswith("https://github.com/"):
            return {"version": m.group(1), "url": a["browser_download_url"], "size": a.get("size") or 0,
                    "notes": (j.get("body") or "")[:2000], "page": j.get("html_url") or ""}
    return None


def is_newer(ver, current):
    try:
        return updater.vtuple(ver) > updater.vtuple(current)
    except Exception:  # noqa: BLE001
        return False


def download(url, max_size=updater.MAX_SIZE, timeout=60):
    if not str(url).startswith("https://github.com/"):
        raise GhError("Ungültige Download-Adresse")
    with _open(url, timeout) as r:
        data = r.read(max_size + 1)
    if len(data) > max_size:
        raise GhError("Paket zu groß")
    return data
