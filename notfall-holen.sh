#!/bin/bash
# =============================================================================
#  Hauskern – Notfall: Daten von der „Kopie außer Haus“ zurückholen
#  Für den Fall, dass zu Hause alles weg ist (Server UND Platten).
#  Läuft auf JEDEM Linux-Rechner mit Debian/Ubuntu/Raspberry Pi OS – z. B. direkt am Kopie-Gerät selbst
#  (dann sind die Daten am schnellsten da) oder auf einem neuen Heimserver.
#
#  Aufruf am Kopie-Gerät:      sudo bash notfall-holen.sh /srv/kopie/restic  /ziel/ordner
#  Aufruf übers Netz:          bash notfall-holen.sh sftp:hauskern-kopie@ADRESSE:/srv/kopie/restic  /ziel/ordner
#  Du brauchst das Kopie-Passwort vom Notfall-Zettel.
# =============================================================================
set -euo pipefail
REPO="${1:-}"; ZIEL="${2:-}"
gruen() { printf '\e[32m%s\e[0m\n' "$*"; }
rot()   { printf '\e[31m%s\e[0m\n' "$*"; }
[ -n "$REPO" ] && [ -n "$ZIEL" ] || { echo "Aufruf: bash $0 <Kopie-Ort> <Zielordner>   (Beispiele oben im Skript)"; exit 1; }
command -v restic >/dev/null || { echo "==> restic installieren"; sudo apt-get install -y restic >/dev/null; }
read -r -s -p "Kopie-Passwort (vom Notfall-Zettel): " PW; echo
export RESTIC_PASSWORD="$PW" RESTIC_REPOSITORY="$REPO"
echo "==> Vorhandene Stände:"
restic snapshots --compact || { rot "Kein Zugriff – stimmt das Passwort und der Ort?"; exit 1; }
echo
read -r -p "Welchen Stand zurückholen? (Enter = den neuesten, sonst die ID aus der Liste): " ID
ID="${ID:-latest}"
mkdir -p "$ZIEL"
FREI=$(df -Pk "$ZIEL" | awk 'NR==2{print $4*1024}')
echo "==> Hole Stand $ID nach $ZIEL (frei: $((FREI/1000000000)) GB) – das kann Stunden dauern …"
restic restore "$ID" --target "$ZIEL"
gruen "✅ Fertig. Die Daten liegen jetzt in $ZIEL"
echo "   Darin findest du die NAS-Bereiche (Fotos, Familie …) und den Ordner mit den Hauskern-Sicherungen."
echo "   Hauskern selbst: neu installieren (install.sh) und unter ⚙ → 💾 Sicherung die neueste"
echo "   Hauskern-Sicherung*.zip aus diesem Ordner wiederherstellen."
