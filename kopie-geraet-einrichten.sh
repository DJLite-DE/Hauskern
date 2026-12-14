#!/bin/bash
# =============================================================================
#  Hauskern – Gerät für die „Kopie außer Haus“ einrichten
#  Läuft AUF DEM KLEINEN GERÄT (Mini-PC oder Raspberry Pi mit Debian / Raspberry Pi OS), das später z. B.
#  bei der Familie steht. Am besten zu Hause einrichten – dann geht die erste große Kopie übers Heimnetz.
#
#  Vorher bereitlegen:
#   1. In DEINER FRITZ!Box: Internet → Freigaben → VPN (WireGuard) → „Verbindung hinzufügen“ →
#      „Einzelnes Gerät verbinden“, Name z. B. „Hauskern-Kopie“ → die Einstellungen als Datei herunterladen
#      (wg_config.conf) und auf dieses Gerät kopieren.
#   2. Den öffentlichen Schlüssel aus Hauskern: ⚙ → 🛟 Kopie außer Haus → „Schlüssel fürs Gerät“ (eine Zeile,
#      beginnt mit ssh-ed25519 …) – als Datei hauskern.pub auf dieses Gerät kopieren.
#   3. Die Sicherungsplatte am Gerät anschließen. ACHTUNG: sie wird auf Wunsch FORMATIERT (alles darauf geht verloren).
#
#  Aufruf:   sudo bash kopie-geraet-einrichten.sh  wg_config.conf  hauskern.pub
#  Gefahrlos wiederholbar (formatiert nur nach ausdrücklicher Bestätigung).
# =============================================================================
set -euo pipefail
WG="${1:-}"; PUB="${2:-}"
NUTZER=hauskern-kopie
ZIEL=/srv/kopie
gruen() { printf '\e[32m%s\e[0m\n' "$*"; }
gelb()  { printf '\e[33m%s\e[0m\n' "$*"; }
rot()   { printf '\e[31m%s\e[0m\n' "$*"; }
stop()  { rot "✗ $*"; exit 1; }

[ "$(id -u)" = 0 ] || stop "Bitte mit sudo starten:  sudo bash $0 wg_config.conf hauskern.pub"
[ -f "$WG" ] || stop "WireGuard-Datei fehlt (aus der FRITZ!Box, siehe oben)."
[ -f "$PUB" ] || stop "Schlüsseldatei aus Hauskern fehlt (hauskern.pub)."
grep -q '^ssh-ed25519 ' "$PUB" || stop "$PUB sieht nicht wie der Schlüssel aus Hauskern aus."
grep -qi '^\[Interface\]' "$WG" || stop "$WG ist keine WireGuard-Einstellung."

echo "=== 1/4 Pakete ==="
apt-get update -q
apt-get install -y -q wireguard-tools openssh-server parted e2fsprogs >/dev/null
gruen "✓ WireGuard und SSH installiert"

echo
echo "=== 2/4 Platte ==="
if mountpoint -q "$ZIEL"; then
  gruen "✓ $ZIEL ist schon eingebunden – Platte bleibt, wie sie ist"
else
  lsblk -d -o NAME,SIZE,MODEL,TRAN | grep -v "^loop" || true
  ROOTDEV=$(lsblk -no PKNAME "$(findmnt -no SOURCE /)" 2>/dev/null || true)
  echo
  read -r -p "Welche Platte ist die Sicherungsplatte? (Name aus der Liste, z. B. sda): " DEV
  [ -b "/dev/$DEV" ] || stop "/dev/$DEV gibt es nicht."
  [ "$DEV" != "$ROOTDEV" ] || stop "Das ist die Systemplatte – bitte die externe Platte wählen."
  gelb "ACHTUNG: /dev/$DEV wird komplett gelöscht und neu eingerichtet."
  read -r -p "Zum Bestätigen LÖSCHEN eintippen: " OK
  [ "$OK" = "LÖSCHEN" ] || stop "Abgebrochen – nichts verändert."
  parted -s "/dev/$DEV" mklabel gpt mkpart kopie ext4 1MiB 100%
  sleep 2
  PART=$(lsblk -ln -o NAME "/dev/$DEV" | sed -n '2p')
  mkfs.ext4 -q -L hauskern-kopie "/dev/$PART"
  UUID=$(blkid -s UUID -o value "/dev/$PART")
  mkdir -p "$ZIEL"
  grep -q "$UUID" /etc/fstab || echo "UUID=$UUID $ZIEL ext4 defaults,nofail 0 2" >> /etc/fstab
  systemctl daemon-reload
  mount "$ZIEL"
  gruen "✓ Platte eingerichtet und unter $ZIEL eingebunden"
fi

echo
echo "=== 3/4 Zugang nur für die Kopie ==="
id "$NUTZER" >/dev/null 2>&1 || useradd --create-home --shell /usr/sbin/nologin "$NUTZER"
mkdir -p "$ZIEL/restic" "/home/$NUTZER/.ssh"
# Der Schlüssel darf NUR Dateien per SFTP ablegen – keine Befehle, keine Weiterleitungen
echo "restrict,command=\"internal-sftp\" $(cat "$PUB")" > "/home/$NUTZER/.ssh/authorized_keys"
chown -R "$NUTZER": "/home/$NUTZER/.ssh" "$ZIEL/restic"
chmod 700 "/home/$NUTZER/.ssh"; chmod 600 "/home/$NUTZER/.ssh/authorized_keys"
cat > /etc/ssh/sshd_config.d/hauskern-kopie.conf <<EOF
# Von Hauskern geschrieben: Anmeldung nur mit Schlüssel
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
EOF
systemctl restart ssh 2>/dev/null || systemctl restart sshd
gruen "✓ Nur Hauskern darf hier Dateien ablegen (per Schlüssel, ohne Passwort-Anmeldung)"

echo
echo "=== 4/4 WireGuard zu deiner FRITZ!Box ==="
install -m 600 "$WG" /etc/wireguard/hauskern.conf
# Nur das Heimnetz durch den Tunnel – das Internet der Familie bleibt, wie es ist
if grep -q '^AllowedIPs *= *0\.0\.0\.0/0' /etc/wireguard/hauskern.conf; then
  NET=$(sed -n 's/^Address *= *\([0-9]*\.[0-9]*\.[0-9]*\)\.[0-9]*.*/\1.0\/24/p' /etc/wireguard/hauskern.conf | head -1)
  [ -n "$NET" ] && sed -i "s|^AllowedIPs *=.*|AllowedIPs = $NET|" /etc/wireguard/hauskern.conf
fi
sed -i '/^DNS *=/d' /etc/wireguard/hauskern.conf
grep -q '^PersistentKeepalive' /etc/wireguard/hauskern.conf || sed -i '/^\[Peer\]/a PersistentKeepalive = 25' /etc/wireguard/hauskern.conf
systemctl enable --now wg-quick@hauskern >/dev/null 2>&1 || systemctl restart wg-quick@hauskern
sleep 3
IP=$(sed -n 's/^Address *= *\([0-9.]*\).*/\1/p' /etc/wireguard/hauskern.conf | head -1)
if wg show hauskern latest-handshakes 2>/dev/null | awk '{exit !($2>0)}'; then
  gruen "✓ Tunnel zur FRITZ!Box steht"
else
  gelb "⚠ Noch kein Kontakt zur FRITZ!Box – zu Hause ist das normal, wenn das Gerät im selben Netz hängt."
fi
echo
gruen "✅ Fertig. In Hauskern unter ⚙ → 🛟 Kopie außer Haus eintragen:"
echo "   Adresse des Geräts:  ${IP:-<IP aus der WireGuard-Datei>}   (zu Hause geht auch die normale IP: $(hostname -I | awk '{print $1}'))"
echo "   Benutzer:            $NUTZER"
echo "   Ordner:              $ZIEL/restic"
