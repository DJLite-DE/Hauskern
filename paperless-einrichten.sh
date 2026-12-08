#!/bin/bash
# =============================================================================
#  Paperless-ngx auf dem Hauskern-Heimserver einrichten (Dokumente mit Texterkennung)
#  Aufruf:  sudo bash /opt/hauskern/paperless-einrichten.sh
#  Prüft erst alles, ändert nichts an vorhandenen Dateien und ist gefahrlos wiederholbar.
#
#  Danach:
#   • Weboberfläche:  http://<server>:8000   (Anmeldung: Benutzer und Passwort, die das Skript am Ende zeigt)
#   • Dokumente rein: in die Freigabe „Eingang“ legen (\\hauskern\Eingang) oder per iPhone-App „Swift Paperless“
#   • Deine Ordner unter Sortiert/Dokumente werden NICHT angefasst.
# =============================================================================
set -euo pipefail

ZIEL=/opt/paperless                                # Programm + Datenbank + Suchindex (System-SSD)
DATEN=/srv/hauskern/daten                          # 6-TB-Datenplatte
ABLAGE="$DATEN/NAS/Dokumente-Archiv"               # Originale + durchsuchbare PDFs (wird nachts gesichert)
EINGANG="$DATEN/NAS/Eingang"                       # hier abgelegte Dateien holt Paperless ab (und VERSCHIEBT sie!)
EXPORT="$DATEN/NAS/Sicherungen/Paperless-Export"   # nächtlicher Export für die Sicherung
PORT=8000

gruen() { printf '\e[32m%s\e[0m\n' "$*"; }
gelb()  { printf '\e[33m%s\e[0m\n' "$*"; }
rot()   { printf '\e[31m%s\e[0m\n' "$*"; }
stop()  { rot "✗ $*"; rot "Es wurde nichts weiter verändert."; exit 1; }

echo
echo "=== Paperless-ngx einrichten – Prüfung ==="
[ "$(id -u)" = 0 ] || stop "Bitte mit sudo starten:  sudo bash $0"
. /etc/os-release
[ "${ID:-}" = debian ] || stop "Das Skript ist für Debian gedacht (gefunden: ${PRETTY_NAME:-?})."
mountpoint -q "$DATEN" || stop "Die Datenplatte ist nicht unter $DATEN eingebunden."
[ -d "$DATEN/NAS" ] || stop "Der NAS-Ordner fehlt ($DATEN/NAS) – erst in Hauskern unter „Speicher & NAS“ einrichten."
frei=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
[ "$frei" -ge 8 ] || stop "Auf der System-SSD sind nur ${frei} GB frei (mindestens 8 GB nötig)."
ram=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
if [ "$ram" -lt 1500 ]; then
  gelb "⚠ Nur ${ram} MB Arbeitsspeicher frei – Paperless braucht ca. 1–2 GB. Es geht trotzdem, kann aber langsam werden."
fi
if curl -fs -o /dev/null "http://127.0.0.1:$PORT/" 2>/dev/null && [ ! -f "$ZIEL/docker-compose.yml" ]; then
  stop "Auf Port $PORT läuft schon etwas anderes."
fi
gruen "✓ Debian $VERSION_CODENAME, Datenplatte eingebunden, ${frei} GB frei, ${ram} MB RAM frei"

echo
echo "=== 1/4 Docker ==="
if docker compose version >/dev/null 2>&1; then
  gruen "✓ Docker ist schon da"
else
  apt-get update -q
  apt-get install -y -q ca-certificates curl
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $VERSION_CODENAME stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -q || stop "Docker-Paketquelle nicht erreichbar."
  apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-compose-plugin || stop "Docker ließ sich nicht installieren."
  systemctl enable --now docker
  gruen "✓ Docker installiert"
fi

echo
echo "=== 2/4 Ordner ==="
mkdir -p "$ZIEL/daten" "$ZIEL/datenbank" "$ZIEL/redis" "$ABLAGE" "$EINGANG" "$EXPORT"
# Hauskern-Benutzer (Besitzer der NAS-Ordner) – damit Windows/iPhone in den Eingang schreiben können
BESITZER=$(stat -c %u "$DATEN/NAS")
GRUPPE=$(stat -c %g "$DATEN/NAS")
chown "$BESITZER:$GRUPPE" "$ABLAGE" "$EINGANG" "$EXPORT" 2>/dev/null || true
gruen "✓ $ZIEL (System-SSD), Ablage, Eingang und Export auf der Datenplatte"

echo
echo "=== 3/4 Paperless-Dateien ==="
cd "$ZIEL"
if [ ! -f .env ]; then
  secret=$(LC_ALL=C tr -dc A-Za-z0-9 </dev/urandom 2>/dev/null | head -c 50) || true
  dbpw=$(LC_ALL=C tr -dc A-Za-z0-9 </dev/urandom 2>/dev/null | head -c 28) || true
  adminpw=$(LC_ALL=C tr -dc A-Za-z0-9 </dev/urandom 2>/dev/null | head -c 14) || true
  [ ${#secret} -ge 40 ] && [ ${#dbpw} -ge 20 ] && [ ${#adminpw} -ge 12 ] || stop "Konnte keine Passwörter erzeugen."
  cat > .env <<EOF
# Von paperless-einrichten.sh geschrieben (Hauskern)
PAPERLESS_SECRET_KEY=$secret
POSTGRES_PASSWORD=$dbpw
PAPERLESS_ADMIN_USER=admin
PAPERLESS_ADMIN_PASSWORD=$adminpw
PAPERLESS_UID=$BESITZER
PAPERLESS_GID=$GRUPPE
EOF
  chmod 600 .env
fi
. ./.env
cat > docker-compose.yml <<EOF
# Von paperless-einrichten.sh geschrieben (Hauskern) – bei erneutem Aufruf wird diese Datei neu geschrieben
services:
  broker:
    image: docker.io/library/redis:7
    restart: unless-stopped
    volumes:
      - $ZIEL/redis:/data
  db:
    image: docker.io/library/postgres:16
    restart: unless-stopped
    volumes:
      - $ZIEL/datenbank:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: paperless
      POSTGRES_USER: paperless
      POSTGRES_PASSWORD: \${POSTGRES_PASSWORD}
  webserver:
    image: ghcr.io/paperless-ngx/paperless-ngx:latest
    restart: unless-stopped
    depends_on: [db, broker]
    ports:
      - "$PORT:8000"
    volumes:
      - $ZIEL/daten:/usr/src/paperless/data
      - {type: bind, source: "$ABLAGE", target: /usr/src/paperless/media, bind: {create_host_path: false}}
      - {type: bind, source: "$EINGANG", target: /usr/src/paperless/consume, bind: {create_host_path: false}}
      - {type: bind, source: "$EXPORT", target: /usr/src/paperless/export, bind: {create_host_path: false}}
    environment:
      PAPERLESS_REDIS: redis://broker:6379
      PAPERLESS_DBHOST: db
      PAPERLESS_DBPASS: \${POSTGRES_PASSWORD}
      PAPERLESS_SECRET_KEY: \${PAPERLESS_SECRET_KEY}
      PAPERLESS_ADMIN_USER: \${PAPERLESS_ADMIN_USER}
      PAPERLESS_ADMIN_PASSWORD: \${PAPERLESS_ADMIN_PASSWORD}
      USERMAP_UID: \${PAPERLESS_UID}
      USERMAP_GID: \${PAPERLESS_GID}
      PAPERLESS_TIME_ZONE: Europe/Berlin
      PAPERLESS_OCR_LANGUAGE: deu+eng
      PAPERLESS_OCR_LANGUAGES: deu
      PAPERLESS_CONSUMER_POLLING: 60
      PAPERLESS_CONSUMER_RECURSIVE: "true"
      PAPERLESS_CONSUMER_SUBDIRS_AS_TAGS: "true"
      PAPERLESS_FILENAME_FORMAT: "{{ created_year }}/{{ correspondent }}/{{ title }}"
      PAPERLESS_TASK_WORKERS: 1
      PAPERLESS_THREADS_PER_WORKER: 2
EOF
docker compose config >/dev/null || stop "Die Paperless-Konfiguration ist fehlerhaft."
gruen "✓ Konfiguration geprüft"

echo
echo "=== 4/4 Starten (der erste Download dauert ein paar Minuten) ==="
docker compose pull -q
docker compose up -d
# Nächtlicher Export (für die NAS-Sicherung): 02:45 Uhr
cat > /etc/cron.d/hauskern-paperless <<EOF
45 2 * * * root cd $ZIEL && docker compose exec -T webserver document_exporter ../export --delete >/dev/null 2>&1
EOF
for i in $(seq 1 90); do
  if curl -fs -o /dev/null "http://127.0.0.1:$PORT/accounts/login/" 2>/dev/null; then
    echo
    gruen "✅ Paperless läuft:  http://$(hostname -I | awk '{print $1}'):$PORT"
    echo "   Anmelden:  Benutzer admin  ·  Passwort ${PAPERLESS_ADMIN_PASSWORD}   (bitte notieren und danach in Paperless ändern)"
    echo "   Eingang:   in die Freigabe „Eingang“ legen – siehe Hauskern → Speicher & NAS"
    echo "   Für Hauskern: in Paperless oben rechts → Profil → API-Token erzeugen und in Hauskern unter"
    echo "                 ⚙ → 🧾 Paperless eintragen."
    exit 0
  fi
  sleep 5
done
rot "Paperless antwortet noch nicht. Status:"
docker compose ps
exit 1
