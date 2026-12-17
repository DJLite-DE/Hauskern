#!/bin/sh
# Hauskern – Plattenzustand auslesen (läuft als root über systemd-Timer).
#   ssd-check.sh          volle Prüfung (alle 6 Stunden): SMART-Werte nach /var/lib/hauskern/smart-<platte>.json
#   Wechsel zwischen aktiv/schläft landen in powerlog-<platte>.txt (für „Wann war die Platte wach?“)
#   ssd-check.sh state    nur Schlafzustand (alle 2 Minuten): /var/lib/hauskern/power-<platte>.txt – weckt NICHTS auf
# Schlafende Festplatten werden nicht geweckt, solange schon Werte da sind. Fehlen noch Werte, wird einmal geweckt.
# Platten im USB-Gehäuse brauchen oft „-d sat“ oder „-d scsi“ – das wird der Reihe nach probiert und gemerkt.
DIR=/var/lib/hauskern
MODE="$1"
mkdir -p "$DIR"
state_of() {  # active / standby / unknown
  command -v hdparm >/dev/null 2>&1 || { echo unknown; return; }
  s=$(hdparm -C "/dev/$1" 2>/dev/null | awk '/drive state/{print $NF}')
  case "$s" in
    standby|sleeping) echo standby ;;
    active/idle|active|idle) echo active ;;
    *) echo unknown ;;
  esac
}
valid() { grep -q '"smart_status"\|"ata_smart_attributes"\|"nvme_smart' "$1" 2>/dev/null; }
for d in $(lsblk -dno NAME,TYPE 2>/dev/null | awk '$2=="disk"{print $1}'); do
  case "$d" in loop*|zram*|ram*|sr*) continue ;; esac
  ST=$(state_of "$d")
  # Zustandswechsel (aktiv <-> schläft) mitschreiben: powerlog-<platte>.txt, zuletzt ~300 Zeilen "Zeit Zustand"
  if [ "$ST" != "unknown" ]; then
    LAST=$(awk 'NF{l=$2} END{print l}' "$DIR/powerlog-$d.txt" 2>/dev/null)
    if [ "$LAST" != "$ST" ]; then
      echo "$(date +%s) $ST" >> "$DIR/powerlog-$d.txt"
      chmod 644 "$DIR/powerlog-$d.txt"
      [ "$(wc -l < "$DIR/powerlog-$d.txt")" -gt 300 ] && tail -n 200 "$DIR/powerlog-$d.txt" > "$DIR/powerlog-$d.tmp" && mv -f "$DIR/powerlog-$d.tmp" "$DIR/powerlog-$d.txt" && chmod 644 "$DIR/powerlog-$d.txt"
    fi
  fi
  echo "$ST $(date +%s)" > "$DIR/power-$d.txt.tmp" && mv -f "$DIR/power-$d.txt.tmp" "$DIR/power-$d.txt"
  chmod 644 "$DIR/power-$d.txt"
  [ "$MODE" = "state" ] && continue
  command -v smartctl >/dev/null 2>&1 || continue
  OUT="$DIR/smart-$d.json"
  if [ "$ST" = "standby" ] && valid "$OUT"; then
    touch "$OUT"; continue          # schläft und wir haben Werte → nicht wecken
  fi
  TYPES=""
  [ -f "$DIR/smarttype-$d" ] && TYPES="$(cat "$DIR/smarttype-$d")"
  TYPES="$TYPES auto sat scsi"
  DONE=""
  for T in $TYPES; do
    case " $DONE " in *" $T "*) continue ;; esac
    DONE="$DONE $T"
    if [ "$T" = "auto" ]; then smartctl -j -a "/dev/$d" > "$OUT.tmp" 2>/dev/null
    else smartctl -j -a -d "$T" "/dev/$d" > "$OUT.tmp" 2>/dev/null; fi
    if valid "$OUT.tmp"; then
      echo "$T" > "$DIR/smarttype-$d"
      mv -f "$OUT.tmp" "$OUT"; chmod 644 "$OUT"
      break
    fi
  done
  rm -f "$OUT.tmp"
done
exit 0
