# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
paperless.py – Paperless-ngx (Dokumente mit Texterkennung) an Hauskern anbinden.

Paperless selbst läuft eigenständig (Docker, siehe paperless-einrichten.sh). Hauskern
  • zeigt eine Kachel: wie viele Dokumente, was neu ist, Suchfeld
  • meldet neue Dokumente per Push
  • legt die NAS-Bereiche „Eingang“ (zum Ablegen) und „Dokumente-Archiv“ (nachts gesichert) an
Nur lesend über die REST-Schnittstelle mit einem API-Token. Nur Standardbibliothek.
"""
import json
import urllib.error
import urllib.parse
import urllib.request

DEFAULT = {"enabled": False, "url": "http://127.0.0.1:8000", "token": "", "last_id": 0, "push": True}


class PaperlessError(Exception):
    pass


def cfg_of(app_cfg):
    c = app_cfg.setdefault("paperless", {})
    for k, v in DEFAULT.items():
        c.setdefault(k, v)
    return c


def _get(url, token, path, params=None, timeout=10):
    u = url.rstrip("/") + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(u, headers={"Authorization": f"Token {token}", "Accept": "application/json; version=5"})
    try:
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise PaperlessError("Token ungültig – in Paperless unter Profil einen neuen erzeugen") from None
        raise PaperlessError(f"Paperless meldet HTTP {e.code}") from None
    except (urllib.error.URLError, OSError) as e:
        raise PaperlessError(f"Paperless nicht erreichbar ({getattr(e, 'reason', e)})") from None
    except ValueError:
        raise PaperlessError("Unerwartete Antwort – ist das wirklich Paperless?") from None


def status(url, token):
    """Kurzübersicht: Anzahl, Posteingang, die neuesten Dokumente."""
    stats = {}
    try:
        stats = _get(url, token, "/api/statistics/")
    except PaperlessError:
        pass  # ältere Versionen
    docs = _get(url, token, "/api/documents/", {"ordering": "-added", "page_size": 8,
                                                "fields": "id,title,added,created,correspondent"})
    neu = [{"id": d.get("id"), "title": d.get("title") or "(ohne Titel)", "added": d.get("added", "")}
           for d in docs.get("results") or []]
    return {"total": stats.get("documents_total", docs.get("count")), "inbox": stats.get("documents_inbox"),
            "neu": neu, "max_id": max([d["id"] or 0 for d in neu] + [0])}


def new_since(st, last_id):
    return [d for d in st.get("neu") or [] if (d.get("id") or 0) > (last_id or 0)]


def ensure_areas(nas):
    """NAS-Bereiche für Paperless anlegen (falls es sie noch nicht gibt)."""
    made = []
    c = nas.cfg
    names = {f["name"].lower() for f in c.get("folders", [])}
    def add(name, icon):
        try:
            return nas.add_folder(name, icon)[0]
        except Exception:  # noqa: BLE001 – Freigaben werden beim nächsten Speichern nachgezogen
            return any(f["name"] == name for f in c.get("folders", []))
    if "eingang" not in names:
        ok = add("Eingang", "📥")
        if ok:
            f = next(x for x in c["folders"] if x["name"] == "Eingang")
            f.update(info="Hier abgelegte Dokumente holt Paperless ab", backup=False)
            made.append("Eingang")
    if "dokumente-archiv" not in names:
        ok = add("Dokumente-Archiv", "🧾")
        if ok:
            f = next(x for x in c["folders"] if x["name"] == "Dokumente-Archiv")
            f.update(info="Von Paperless verwaltet – bitte nichts von Hand ändern", readonly=True, backup=True)
            made.append("Dokumente-Archiv")
    if made:
        nas.app.save()
        try:
            if nas.platform() == "server":
                nas.apply_shares()
        except Exception:  # noqa: BLE001
            pass
    return made
