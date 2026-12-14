# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
aussenkopie.py – „Kopie außer Haus“: verschlüsselte Sicherung auf ein eigenes Gerät an einem anderen Ort.

Gedacht für ein kleines Gerät (Mini-PC/Raspberry Pi + Platte) z. B. bei der Familie. Es wählt sich per WireGuard
bei deiner FRITZ!Box ein; der Heimserver schickt nachts per SFTP eine mit restic VERSCHLÜSSELTE Kopie
(nur Änderungen). Ohne das Passwort kann niemand die Daten lesen – auch nicht, wer das Gerät in der Hand hat.

  • nachts nach der NAS-Sicherung: restic backup der gewählten Bereiche
  • wöchentlich: alte Stände ausdünnen (7 Tage, 8 Wochen, 24 Monate bleiben)
  • monatlich: Prüfung + Rücksicherungs-Test einer Datei
Braucht auf dem Heimserver: restic und ssh (installiert helfer-aktualisieren.sh). Das Gerät richtet
kopie-geraet-einrichten.sh ein. Nichts davon kostet laufend Geld.
"""
import json
import os
import random
import shutil
import subprocess
import tempfile
import time

DEFAULT = {"enabled": False, "ziel": "", "benutzer": "hauskern-kopie", "pfad": "/srv/kopie/restic", "port": 22,
           "zeit": "04:30", "bereiche": ["fotos", "familie", "sicherungen", "dokumentearchiv"], "hauskern_sicherung": True,
           "passwort": "", "last": None, "last_prune": 0, "last_test": None}
KEEP = ["--keep-daily", "7", "--keep-weekly", "8", "--keep-monthly", "24"]


class KopieFehler(Exception):
    pass


def cfg_of(app_cfg):
    c = app_cfg.setdefault("aussenkopie", {})
    for k, v in DEFAULT.items():
        c.setdefault(k, list(v) if isinstance(v, list) else v)
    return c


def verfuegbar():
    return {"restic": bool(shutil.which("restic")), "ssh": bool(shutil.which("ssh"))}


def neues_passwort():
    abc = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"
    r = random.SystemRandom()
    return "-".join("".join(r.choice(abc) for _ in range(5)) for _ in range(6))


def repo_url(c):
    if str(c.get("ziel", "")).startswith("/"):          # lokaler Pfad (z. B. für Tests oder eine USB-Platte)
        return c["ziel"]
    return f"sftp:{c['benutzer']}@{c['ziel']}:{c['pfad']}"


def ssh_key_path(data_dir):
    return os.path.join(data_dir, "kopie_ssh", "id_ed25519")


def ensure_key(data_dir):
    """Eigener SSH-Schlüssel nur für die Kopie (öffentlicher Teil kommt aufs Gerät)."""
    p = ssh_key_path(data_dir)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
        try:
            r = subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "hauskern-kopie", "-f", p],
                               capture_output=True, text=True, timeout=30)
        except OSError:
            raise KopieFehler("ssh-keygen fehlt – bitte  sudo apt install openssh-client") from None
        if r.returncode != 0:
            raise KopieFehler("SSH-Schlüssel konnte nicht erzeugt werden: " + r.stderr.strip()[:200])
    with open(p + ".pub", encoding="utf-8") as f:
        return f.read().strip()


def _env(c, data_dir, password):
    env = dict(os.environ, RESTIC_PASSWORD=password, RESTIC_REPOSITORY=repo_url(c))
    env["RESTIC_CACHE_DIR"] = os.path.join(data_dir, "kopie_cache")
    return env


def _sftp_args(c, data_dir):
    if str(c.get("ziel", "")).startswith("/"):
        return []
    key = ssh_key_path(data_dir)
    kh = os.path.join(os.path.dirname(key), "known_hosts")
    cmd = (f"ssh {c['benutzer']}@{c['ziel']} -p {int(c.get('port') or 22)} -i {key} -o BatchMode=yes "
           f"-o StrictHostKeyChecking=accept-new -o UserKnownHostsFile={kh} -o ConnectTimeout=20 -s sftp")
    return ["-o", f"sftp.command={cmd}"]


def run(c, data_dir, password, args, timeout=6 * 3600, json_out=False):
    if not shutil.which("restic"):
        raise KopieFehler("restic fehlt – bitte einmal  bash /opt/hauskern/helfer-aktualisieren.sh  ausführen")
    cmd = ["restic"] + _sftp_args(c, data_dir) + args + (["--json"] if json_out else [])
    try:
        r = subprocess.run(cmd, env=_env(c, data_dir, password), capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise KopieFehler("Zeitüberschreitung") from None
    if r.returncode not in (0, 3):  # 3 = einzelne Dateien nicht lesbar (Rest ist gesichert)
        msg = (r.stderr or r.stdout).strip().splitlines()
        raise KopieFehler(_klartext(msg[-1] if msg else f"Fehler {r.returncode}"))
    return r


def _klartext(m):
    low = m.lower()
    if "connection refused" in low or "no route" in low or "timed out" in low or "could not resolve" in low:
        return "Gerät nicht erreichbar – ist es eingeschaltet und mit dem Internet verbunden?"
    if "permission denied" in low:
        return "Anmeldung am Gerät abgelehnt – ist der Schlüssel dort eingetragen?"
    if "wrong password" in low:
        return "Falsches Passwort für die Kopie"
    return m[:300]


def ensure_repo(c, data_dir, password):
    """Gibt es schon ein Archiv am Ziel? Sonst anlegen."""
    try:
        run(c, data_dir, password, ["cat", "config"], timeout=120)
        return False
    except KopieFehler as e:
        if "Falsches Passwort" in str(e):
            raise
    run(c, data_dir, password, ["init"], timeout=300)
    return True


def sichern(c, data_dir, password, pfade, tags=("hauskern",)):
    pfade = [p for p in pfade if p and os.path.exists(p)]
    if not pfade:
        raise KopieFehler("Nichts zu sichern – sind die Bereiche da?")
    ensure_repo(c, data_dir, password)
    args = ["backup", "--exclude-caches", "--exclude", ".papierkorb", "--exclude", ".hauskern-nas",
            "--exclude", "*.tmp"] + [a for t in tags for a in ("--tag", t)] + pfade
    r = run(c, data_dir, password, args, json_out=True)
    summary = {}
    for ln in r.stdout.splitlines():
        try:
            j = json.loads(ln)
        except ValueError:
            continue
        if j.get("message_type") == "summary":
            summary = j
    return {"neu": summary.get("files_new", 0), "geaendert": summary.get("files_changed", 0),
            "dateien": summary.get("total_files_processed", 0), "bytes": summary.get("total_bytes_processed", 0),
            "hochgeladen": summary.get("data_added", 0), "snapshot": summary.get("snapshot_id", "")[:8],
            "warnungen": 1 if r.returncode == 3 else 0}


def ausduennen(c, data_dir, password):
    run(c, data_dir, password, ["forget", "--prune"] + KEEP, timeout=6 * 3600)


def testen(c, data_dir, password):
    """Monatlich: Archiv prüfen (Stichprobe) und eine Datei zurückholen."""
    run(c, data_dir, password, ["check", "--read-data-subset=2%"], timeout=6 * 3600)
    r = run(c, data_dir, password, ["ls", "latest"], json_out=True, timeout=600)
    files = []
    for ln in r.stdout.splitlines():
        try:
            j = json.loads(ln)
        except ValueError:
            continue
        if j.get("type") == "file" and 0 < (j.get("size") or 0) < 20_000_000:
            files.append(j["path"])
    if not files:
        return {"ok": True, "datei": ""}
    pick = random.SystemRandom().choice(files)
    with tempfile.TemporaryDirectory() as td:
        run(c, data_dir, password, ["restore", "latest", "--target", td, "--include", pick], timeout=1800)
        got = os.path.join(td, pick.lstrip("/"))
        if not os.path.isfile(got):
            raise KopieFehler("Rücksicherungs-Test: Datei kam nicht zurück")
    return {"ok": True, "datei": os.path.basename(pick)}


def staende(c, data_dir, password):
    r = run(c, data_dir, password, ["snapshots"], json_out=True, timeout=300)
    try:
        lst = json.loads(r.stdout or "[]")
    except ValueError:
        lst = []
    return [{"zeit": s.get("time", "")[:16].replace("T", " "), "id": s.get("short_id", "")} for s in lst][-30:]


def faellig(c, now=None):
    if not c.get("enabled") or not c.get("ziel") or not c.get("passwort"):
        return False
    now = now or time.time()
    lt = time.localtime(now)
    try:
        hh, mm = (int(x) for x in str(c.get("zeit", "04:30")).split(":"))
    except ValueError:
        return False
    due = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))
    last = (c.get("last") or {}).get("ts", 0)
    return due <= now < due + 4 * 3600 and last < due
