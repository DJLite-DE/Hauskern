#!/usr/bin/env python3
# Hauskern – lokale Smart-Home-Zentrale · Copyright (C) 2026 Die Hauskern-Autoren
# SPDX-License-Identifier: GPL-3.0-or-later – freie Software OHNE JEDE GEWÄHR, siehe LICENSE.txt
"""
nas_helfer.py – der kleine NAS-Helfer mit Admin-Rechten (läuft als root, NICHT als Teil von Hauskern).

install.sh kopiert ihn nach /usr/local/lib/hauskern/ und richtet ein:
  • hauskern-nas.path/.service  – startet den Helfer, sobald Hauskern in /var/lib/hauskern/auftrag einen
                                  Auftrag (*.auftrag) hinlegt
  • hauskern-nas-boot.service   – stellt nach jedem Neustart den Schlafmodus der Platten wieder ein

Er kann genau diese Dinge – und prüft jedes Mal, dass nie die Systemplatte betroffen ist:
  smart      Gesundheit aller Platten jetzt neu lesen
  mount      eine Partition (per UUID) fest unter /srv/hauskern/daten oder /srv/hauskern/sicherung einbinden
  unmount    wieder lösen (nichts wird gelöscht)
  format     eine ganze Platte LEEREN und mit ext4 neu einrichten – nur mit Bestätigung „LÖSCHEN“
  samba      die Freigaben im Heimnetz (Windows/Mac/iPhone „Dateien“) schreiben und Passwort setzen
  spindown   nach wie vielen Minuten Ruhe eine Festplatte schlafen geht
"""
import glob
import grp
import json
import os
import pwd
import re
import stat
import subprocess
import sys
import time

JOBS = "/var/lib/hauskern/auftrag"
STATE = "/var/lib/hauskern/nas-root.json"
CONF = "/etc/hauskern/nas.json"
FSTAB = "/etc/fstab"
SMB_MAIN = "/etc/samba/smb.conf"
SMB_OWN = "/etc/samba/hauskern.conf"
MOUNT_RE = re.compile(r"^/srv/hauskern/(daten|sicherung)$")
TAG = "# hauskern-nas"
SYS_MOUNTS = ("/", "/boot", "/boot/efi", "/usr", "/var", "/home", "[SWAP]")


class Fail(Exception):
    pass


def run(cmd, check=True, inp=None, timeout=120):
    r = subprocess.run(cmd, capture_output=True, text=True, input=inp, timeout=timeout)
    if check and r.returncode != 0:
        raise Fail(f"{' '.join(cmd[:2])}: {(r.stderr or r.stdout).strip()[:300]}")
    return r


def load(p, default):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(p, data):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, p)


def job_read(p):
    """Auftrag lesen. Der Ordner gehört dem Hauskern-Benutzer – Verknüpfungen werden darum nie verfolgt."""
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > 1_000_000:
            raise ValueError("kein gültiger Auftrag")
        job = json.loads(f.read().decode("utf-8"))
    if not isinstance(job, dict):
        raise ValueError("kein gültiger Auftrag")
    return job


def result_write(out, res, uid=None, gid=None):
    """Ergebnis ablegen: immer in eine frisch angelegte Datei, nie durch eine untergeschobene Verknüpfung."""
    tmp = out + ".tmp"
    try:
        os.unlink(tmp)
    except FileNotFoundError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(res, f)
        if uid is not None:
            os.fchown(f.fileno(), uid, gid)
    os.replace(tmp, out)


def own_dir(p, uid, gid):
    """Ordner dem Hauskern-Benutzer geben – nur einen echten Ordner, keine Verknüpfung."""
    try:
        fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        raise Fail(f"{p} ist kein normaler Ordner")
    try:
        os.fchown(fd, uid, gid)
    finally:
        os.close(fd)


def owner():
    """Der Benutzer, unter dem Hauskern läuft (steht in /etc/hauskern/nas.json, sonst Besitzer des Auftragsordners)."""
    name = load(CONF, {}).get("user")
    try:
        pw = pwd.getpwnam(name) if name else pwd.getpwuid(os.stat(JOBS).st_uid)
    except (KeyError, OSError):
        raise Fail("Hauskern-Benutzer unbekannt")
    return pw.pw_name, pw.pw_uid, pw.pw_gid


def lsblk():
    r = run(["lsblk", "-J", "-b", "-o", "NAME,PATH,TYPE,FSTYPE,UUID,MOUNTPOINT,PKNAME,TRAN"])
    return json.loads(r.stdout).get("blockdevices") or []


def flat(nodes, parent=None, out=None):
    out = [] if out is None else out
    for n in nodes:
        n["_disk"] = parent or (n["path"] if n.get("type") == "disk" else None)
        out.append(n)
        flat(n.get("children") or [], n["_disk"] or n["path"], out)
    return out


def system_disks():
    sysd = set()
    for n in flat(lsblk()):
        if (n.get("mountpoint") or "") in SYS_MOUNTS and n.get("_disk"):
            sysd.add(n["_disk"])
    return sysd


def by_uuid(u):
    if not re.fullmatch(r"[A-Za-z0-9-]{4,64}", u or ""):
        raise Fail("Ungültige Kennung")
    for n in flat(lsblk()):
        if n.get("uuid") == u:
            return n
    raise Fail("Diese Partition gibt es nicht (mehr) – ist die Platte angeschlossen?")


# ---------------------------------------------------------------- Aufgaben
def op_smart(job):
    s = "/usr/local/lib/hauskern/ssd-check.sh"
    if os.path.exists(s):
        run(["sh", s], check=False, timeout=300)
        return "Gesundheit neu gelesen", {}
    raise Fail("SSD-Prüfung fehlt – bitte install.sh neu ausführen")


def fstab_lines():
    try:
        with open(FSTAB, encoding="utf-8") as f:
            return f.read().splitlines()
    except OSError:
        return []


def fstab_write(lines):
    tmp = FSTAB + ".hauskern-tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip("\n") + "\n")
    os.chmod(tmp, 0o644)
    os.replace(tmp, FSTAB)


def mount_opts(fs, uid, gid):
    if fs in ("ntfs", "ntfs3"):
        return "ntfs3", f"uid={uid},gid={gid},umask=002,windows_names,nofail,x-systemd.device-timeout=15s"
    if fs == "exfat":
        return "exfat", f"uid={uid},gid={gid},umask=002,nofail,x-systemd.device-timeout=15s"
    if fs == "vfat":
        return "vfat", f"uid={uid},gid={gid},umask=002,nofail,x-systemd.device-timeout=15s"
    if fs in ("ext4", "xfs", "btrfs"):
        return fs, "defaults,noatime,nofail,x-systemd.device-timeout=15s"
    raise Fail(f"Dateisystem „{fs or 'unbekannt'}“ wird nicht unterstützt")


def op_mount(job):
    u, target = job.get("uuid", ""), job.get("target", "")
    if not MOUNT_RE.match(target):
        raise Fail("Ungültiges Ziel")
    n = by_uuid(u)
    if n["_disk"] in system_disks():
        raise Fail("Das ist die Systemplatte – die wird nicht eingebunden")
    fs = (n.get("fstype") or "").lower()
    name, uid, gid = owner()
    typ, opts = mount_opts(fs, uid, gid)
    # schon woanders eingebunden (z. B. automatisch unter /media)? → dort lösen
    cur = n.get("mountpoint") or ""
    if cur and cur != target:
        run(["umount", cur])
    other = [ln for ln in fstab_lines() if not (ln.endswith(TAG) and (f"UUID={u} " in ln or f" {target} " in ln))]
    os.makedirs(target, exist_ok=True)
    line = f"UUID={u} {target} {typ} {opts} 0 0 {TAG}"
    if not os.path.ismount(target):
        r = run(["mount", "-t", typ, "-o", opts.replace(",nofail", "").replace(",x-systemd.device-timeout=15s", ""),
                 n["path"], target], check=False)
        if r.returncode != 0 and typ == "ntfs3" and os.path.exists("/usr/bin/ntfs-3g"):
            typ = "ntfs-3g"
            opts = f"uid={uid},gid={gid},umask=002,windows_names,big_writes,nofail,x-systemd.device-timeout=15s"
            line = f"UUID={u} {target} {typ} {opts} 0 0 {TAG}"
            r = run(["mount", "-t", typ, "-o", "uid=%d,gid=%d,umask=002,windows_names" % (uid, gid), n["path"], target],
                    check=False)
        if r.returncode != 0:
            msg = (r.stderr or "").strip()
            if "dirty" in msg.lower() or "unclean" in msg.lower() or "hibernat" in msg.lower():
                raise Fail("Die Platte wurde unter Windows nicht sauber getrennt. Bitte einmal an den Windows-PC "
                           "hängen, „Hardware sicher entfernen“ wählen (oder Schnellstart aus) – dann klappt es.")
            raise Fail(f"Einbinden hat nicht geklappt: {msg[:200]}")
    fstab_write(other + [line])
    run(["systemctl", "daemon-reload"], check=False)
    # nur die eigenen Ordner bekommt Hauskern – bestehende Daten bleiben, wie sie sind
    for sub in ("NAS", "Hauskern-Sicherung"):
        p = os.path.join(target, sub)
        if typ in ("ext4", "xfs", "btrfs"):
            os.makedirs(p, exist_ok=True)
            own_dir(p, uid, gid)
    if typ in ("ext4", "xfs", "btrfs") and set(os.listdir(target)) <= {"lost+found", "NAS", "Hauskern-Sicherung"}:
        own_dir(target, uid, gid)  # frisch eingerichtete Platte → gehört Hauskern
    st = load(STATE, {"mounts": {}})
    st["mounts"][u] = {"target": target, "role": job.get("role", ""), "disk": n["_disk"],
                       "spindown": int(job.get("spindown", 20))}
    save(STATE, st)
    apply_spindown(n["_disk"], int(job.get("spindown", 20)))
    return "Eingebunden", {"target": target, "fs": typ}


def op_unmount(job):
    u, target = job.get("uuid", ""), job.get("target", "")
    if target and not MOUNT_RE.match(target):
        raise Fail("Ungültiges Ziel")
    if target and os.path.ismount(target):
        r = run(["umount", target], check=False)
        if r.returncode != 0:
            raise Fail("Die Platte ist gerade in Benutzung (z. B. geöffnete Datei am PC). Kurz warten und nochmal.")
    fstab_write([ln for ln in fstab_lines() if not (ln.endswith(TAG) and (f"UUID={u} " in ln or
                                                                          (target and f" {target} " in ln)))])
    st = load(STATE, {"mounts": {}})
    st["mounts"].pop(u, None)
    save(STATE, st)
    run(["systemctl", "daemon-reload"], check=False)
    return "Gelöst", {}


def op_format(job):
    dev, label = job.get("dev", ""), re.sub(r"[^A-Za-z0-9_-]", "", job.get("label", "Hauskern"))[:16] or "Hauskern"
    if job.get("confirm") != "LÖSCHEN":
        raise Fail("Bestätigung fehlt")
    if not re.fullmatch(r"/dev/(sd[a-z]+|nvme\d+n\d+|vd[a-z]+)", dev):
        raise Fail("Ungültige Platte")
    if dev in system_disks():
        raise Fail("Die Systemplatte wird nicht angefasst")
    st = load(STATE, {"mounts": {}})
    if any(m.get("disk") == dev for m in st["mounts"].values()):
        raise Fail("Die Platte ist im NAS eingebunden – erst entfernen")
    for n in flat(lsblk()):
        if n.get("_disk") == dev and n.get("mountpoint"):
            run(["umount", n["mountpoint"]])
    run(["wipefs", "-a", dev])
    run(["parted", "-s", dev, "mklabel", "gpt", "mkpart", label, "ext4", "0%", "100%"])
    run(["partprobe", dev], check=False)
    run(["udevadm", "settle"], check=False)
    time.sleep(2)
    part = dev + ("p1" if dev[-1].isdigit() else "1")
    run(["mkfs.ext4", "-F", "-q", "-L", label, "-m", "0", part], timeout=1800)
    run(["udevadm", "settle"], check=False)
    u = run(["blkid", "-s", "UUID", "-o", "value", part]).stdout.strip()
    return "Platte ist leer und neu eingerichtet", {"uuid": u, "part": part}


SHARE_RE = re.compile(r"^[A-Za-z0-9ÄÖÜäöüß _.-]{1,40}$")


def hide_homes(main):
    """Debian liefert eine [homes]-Freigabe mit. Windows zeigte dadurch unter \\\\hauskern einen Ordner
    mit dem Benutzernamen („nas“), der sich nicht öffnen ließ (der NAS-Benutzer hat kein Home).
    Hauskern schaltet [homes] ab – nur in diesem Abschnitt, sonst wird nichts verändert."""
    m = re.search(r"(?mi)^\[homes\][^\n]*\n", main)
    if not m:
        return main
    nxt = re.search(r"(?m)^\[", main[m.end():])
    end = m.end() + (nxt.start() if nxt else len(main[m.end():]))
    body = main[m.end():end]
    if re.search(r"(?mi)^\s*available\s*=\s*no", body):
        return main
    body = re.sub(r"(?mi)^\s*available\s*=.*\n", "", body)
    return main[:m.end()] + "   # von Hauskern: leere Benutzerordner nicht anzeigen\n   available = no\n" + body + main[end:]


def text_write(p, text):
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(p + ".tmp", p)


def op_samba(job):
    if not os.path.exists("/usr/sbin/smbd"):
        raise Fail("Samba fehlt – bitte install.sh neu ausführen (oder: sudo apt install samba)")
    name, uid, gid = owner()
    user = re.sub(r"[^a-z0-9_-]", "", (job.get("user") or "nas").lower())[:20] or "nas"
    wg = re.sub(r"[^A-Za-z0-9_-]", "", job.get("workgroup") or "WORKGROUP")[:15] or "WORKGROUP"
    try:
        if pwd.getpwnam(user).pw_uid == 0:
            raise Fail("Dieser Benutzername geht nicht")
    except KeyError:
        pass
    blocks = [f"# Von Hauskern geschrieben – Änderungen hier werden überschrieben.\n"]
    for s in job.get("shares") or []:
        if not SHARE_RE.match(s.get("name", "")):
            raise Fail(f"Ungültiger Name: {s.get('name')}")
        path = os.path.realpath(s.get("path", ""))
        if not path.startswith("/srv/hauskern/"):
            raise Fail("Freigabe außerhalb des NAS")
        hide = "".join(f"/{h}/" for h in s.get("hide") or [] if re.fullmatch(r"[A-Za-z0-9 _.-]+", h))
        blocks.append(f"[{s['name']}]\n   path = {path}\n   read only = {'yes' if s.get('readonly') else 'no'}\n"
                      f"   valid users = {user}\n   force user = {name}\n   force group = {grp.getgrgid(gid).gr_name}\n"
                      f"   create mask = 0664\n   directory mask = 0775\n   browseable = yes\n"
                      f"   veto files = /._*/.DS_Store/.hauskern-nas/.papierkorb/{hide.strip('/') + '/' if hide else ''}\n"
                      f"   delete veto files = yes\n   fruit:time machine = no\n   vfs objects = catia fruit streams_xattr\n")
    try:
        with open(SMB_OWN, encoding="utf-8") as f:
            alt_own = f.read()
    except OSError:
        alt_own = None
    with open(SMB_MAIN, encoding="utf-8") as f:
        main = alt_main = f.read()
    text_write(SMB_OWN, "\n".join(blocks))
    if SMB_OWN not in main:
        main = main.rstrip("\n") + f"\n\n{TAG}\ninclude = {SMB_OWN}\n"
    main = re.sub(r"(?m)^(\s*workgroup\s*=).*$", rf"\1 {wg}", main, count=1)
    main = hide_homes(main)
    text_write(SMB_MAIN, main)
    if run(["testparm", "-s"], check=False).returncode != 0:  # → alles wieder wie vorher
        text_write(SMB_MAIN, alt_main)
        if alt_own is None:
            os.remove(SMB_OWN)
        else:
            text_write(SMB_OWN, alt_own)
        raise Fail("Samba-Einstellungen fehlerhaft – nichts geändert")
    try:
        pwd.getpwnam(user)
    except KeyError:
        run(["useradd", "--system", "--no-create-home", "--shell", "/usr/sbin/nologin", "-g",
             grp.getgrgid(gid).gr_name, user])
    pw = job.get("password") or ""
    if pw:
        run(["smbpasswd", "-s", "-a", user], inp=f"{pw}\n{pw}\n")
        run(["smbpasswd", "-e", user], check=False)
    run(["systemctl", "enable", "--now", "smbd"], check=False)
    # Neustart statt Neuladen: neue/geänderte Freigaben waren unter Windows sonst erst nach
    # „systemctl restart smbd“ erreichbar (bestehende Verbindungen behalten die alte Freigabeliste)
    run(["systemctl", "restart", "smbd"], check=False)
    for svc in ("wsdd2", "wsdd", "avahi-daemon"):  # damit Windows/Mac den Heimserver von selbst finden
        run(["systemctl", "enable", "--now", svc], check=False)
    return f"{len(job.get('shares') or [])} Freigaben aktiv", {"user": user}


def spindown_value(m):
    m = int(m)
    if m <= 0:
        return 0
    if m <= 20:
        return max(1, m * 12)                      # 5-Sekunden-Schritte
    return min(251, 240 + max(1, round(m / 30)))   # 30-Minuten-Schritte


def apply_spindown(disk, minutes):
    if not disk or not os.path.exists("/usr/sbin/hdparm"):
        return False
    r = run(["hdparm", "-S", str(spindown_value(minutes)), disk], check=False, timeout=20)
    return r.returncode == 0


def op_spindown(job):
    u = job.get("uuid", "")
    m = max(0, min(240, int(job.get("minutes", 20))))
    n = by_uuid(u)
    st = load(STATE, {"mounts": {}})
    if u in st["mounts"]:
        st["mounts"][u]["spindown"] = m
        save(STATE, st)
    ok = apply_spindown(n["_disk"], m)
    return ("Schlafmodus eingestellt" if ok else "Das USB-Gehäuse nimmt den Schlafbefehl nicht an – viele Gehäuse "
            "schlafen dann von selbst"), {}


OPS = {"smart": op_smart, "mount": op_mount, "unmount": op_unmount, "format": op_format, "samba": op_samba,
       "spindown": op_spindown}


def boot():
    st = load(STATE, {"mounts": {}})
    for m in st["mounts"].values():
        apply_spindown(m.get("disk"), m.get("spindown", 20))


def main():
    if os.geteuid() != 0:
        sys.exit("Der NAS-Helfer braucht Admin-Rechte (läuft als Systemdienst).")
    if "--boot" in sys.argv:
        return boot()
    for p in sorted(glob.glob(os.path.join(JOBS, "*.auftrag"))):
        work = p[:-8] + ".laeuft"
        try:
            os.replace(p, work)
            job = job_read(work)
        except (OSError, ValueError):
            try:
                os.remove(work)
            except OSError:
                pass
            continue
        jid = re.sub(r"[^A-Za-z0-9-]", "", str(job.get("id", "")))[:40] or os.path.basename(p)[:-8]
        try:
            fn = OPS.get(job.get("op"))
            if not fn:
                raise Fail("Unbekannter Auftrag")
            msg, data = fn(job)
            res = {"ok": True, "msg": msg, "data": data}
        except Fail as e:
            res = {"ok": False, "msg": str(e)}
        except Exception as e:  # noqa: BLE001
            res = {"ok": False, "msg": f"{type(e).__name__}: {e}"}
        try:
            os.remove(work)
        except OSError:
            pass
        out = os.path.join(JOBS, jid + ".ergebnis")
        try:
            _, uid, gid = owner()
        except Fail:
            uid = gid = None
        try:
            result_write(out, res, uid, gid)
        except OSError as e:
            print(f"Ergebnis nicht geschrieben: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
