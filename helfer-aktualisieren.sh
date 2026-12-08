#!/bin/bash
# =============================================================================
#  Hauskern – NAS-Helfer und Zusatzpakete auf den neuesten Stand bringen
#  (Updates über die Hauskern-Oberfläche erneuern nur Hauskern selbst. Der kleine NAS-Helfer läuft mit
#   Admin-Rechten und wird aus Sicherheitsgründen NICHT automatisch ersetzt.)
#
#  Einmal nach dem Update auf dem Heimserver ausführen:
#     bash /opt/hauskern/helfer-aktualisieren.sh
# =============================================================================
set -e
APPDIR=/opt/hauskern
if [ "$(id -u)" = "0" ]; then echo "Bitte als normaler Benutzer starten (ohne sudo davor) – das Skript fragt selbst nach."; exit 1; fi
[ -f "$APPDIR/nas_helfer.py" ] || { echo "Hauskern nicht unter $APPDIR gefunden."; exit 1; }
echo "==> NAS-Helfer erneuern"
sudo install -m 755 "$APPDIR/nas_helfer.py" /usr/local/lib/hauskern/nas_helfer.py
echo "==> Werkzeuge für Vorschaubilder (PDF, iPhone-Fotos)"
sudo apt-get install -y poppler-utils libheif-examples >/dev/null 2>&1 || echo "   (nicht installierbar – das Regal zeigt dann Symbole)"
echo "==> Freigaben neu einlesen"
if [ -f /etc/samba/smb.conf ]; then
  sudo python3 - <<'PY'
import sys
sys.path.insert(0, "/usr/local/lib/hauskern")
import nas_helfer as n
p = "/etc/samba/smb.conf"
s = open(p, encoding="utf-8").read()
t = n.hide_homes(s)
if t != s:
    open(p + ".tmp", "w", encoding="utf-8").write(t)
    import os
    os.replace(p + ".tmp", p)
    print("   Leerer Benutzer-Ordner (\\\\hauskern\\nas) ausgeblendet")
PY
  sudo systemctl restart smbd 2>/dev/null || true
fi
echo "✅ Fertig."
