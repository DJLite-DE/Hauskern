#!/bin/bash
# =============================================================================
#  Hauskern – USV (Notstrom) am Heimserver einrichten
#  Voraussetzung: USV per USB-Kabel am Heimserver (z. B. APC Back-UPS).
#  Aufruf:   bash /opt/hauskern/usv-einrichten.sh
#
#  Richtet NUT („Network UPS Tools“) ein:
#   • erkennt die USV über USB
#   • fährt den Server bei fast leerem Akku sauber herunter (statt dass der Strom einfach weg ist)
#   • Hauskern liest den Zustand mit und meldet Stromausfall / Strom wieder da per Push
#  Gefahrlos wiederholbar. Ändert nichts außerhalb von /etc/nut.
# =============================================================================
set -e
if [ "$(id -u)" = "0" ]; then echo "Bitte als normaler Benutzer starten (ohne sudo davor) – das Skript fragt selbst."; exit 1; fi
gruen() { printf '\e[32m%s\e[0m\n' "$*"; }
rot()   { printf '\e[31m%s\e[0m\n' "$*"; }

echo "==> NUT installieren"
sudo apt-get install -y nut >/dev/null || { rot "nut ließ sich nicht installieren"; exit 1; }

echo "==> USV suchen (USB)"
SCAN="$(sudo nut-scanner -U -q 2>/dev/null || true)"
if ! echo "$SCAN" | grep -q driver; then
  rot "Keine USV am USB gefunden. Ist das USB-Kabel zwischen USV und Server eingesteckt?"
  exit 1
fi
DRIVER="$(echo "$SCAN" | sed -n 's/^[[:space:]]*driver = "\(.*\)"/\1/p' | head -1)"
gruen "✓ USV gefunden (Treiber: ${DRIVER:-usbhid-ups})"

PW="$(LC_ALL=C tr -dc A-Za-z0-9 </dev/urandom | head -c 24)"
sudo tee /etc/nut/nut.conf >/dev/null <<EOF
# Von Hauskern (usv-einrichten.sh) geschrieben
MODE=standalone
EOF
sudo tee /etc/nut/ups.conf >/dev/null <<EOF
# Von Hauskern (usv-einrichten.sh) geschrieben
[ups]
  driver = ${DRIVER:-usbhid-ups}
  port = auto
  desc = "USV am Hauskern-Heimserver"
EOF
sudo tee /etc/nut/upsd.users >/dev/null <<EOF
# Von Hauskern (usv-einrichten.sh) geschrieben
[hauskern]
  password = $PW
  upsmon primary
EOF
sudo tee /etc/nut/upsmon.conf >/dev/null <<EOF
# Von Hauskern (usv-einrichten.sh) geschrieben
MONITOR ups@localhost 1 hauskern $PW primary
MINSUPPLIES 1
SHUTDOWNCMD "/sbin/shutdown -h +0"
POLLFREQ 5
POLLFREQALERT 5
FINALDELAY 5
EOF
sudo chmod 640 /etc/nut/upsd.users /etc/nut/upsmon.conf
sudo chown root:nut /etc/nut/upsd.users /etc/nut/upsmon.conf 2>/dev/null || true

echo "==> Dienste starten"
sudo systemctl enable --now nut-server nut-monitor >/dev/null 2>&1 || sudo systemctl restart nut-server nut-monitor
sleep 3
if upsc ups@localhost ups.status >/dev/null 2>&1; then
  gruen "✅ USV läuft: $(upsc ups@localhost ups.status 2>/dev/null) · Akku $(upsc ups@localhost battery.charge 2>/dev/null) %"
  echo "   Hauskern zeigt den Zustand jetzt in der Heimserver-Kachel und meldet Stromausfälle."
else
  rot "NUT läuft, die USV antwortet aber noch nicht. Kurz warten und  upsc ups@localhost  ausprobieren."
fi
