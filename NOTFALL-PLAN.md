# 🆘 Hauskern – Notfall-Plan

Ausdrucken, zum Notfall-Zettel legen. Den Zettel mit den Passwörtern erzeugt Hauskern selbst:
**Handy → ⚙ → 🆘 Notfall-Zettel** (danach ausdrucken und an einem sicheren Ort aufheben, nicht neben den Server).

Es gibt drei Sicherheitsnetze – je nachdem, was kaputt ist:

| Was ist passiert? | Was hilft | Wo liegen die Daten |
|---|---|---|
| Hauskern spinnt / falsche Einstellung | **Hauskern-Sicherung** (jede Nacht) | Heimserver, `~/.config/Hauskern/sicherungen` (+ NAS-Spiegel) |
| Eine Platte ist kaputt | **NAS-Spiegel** (jede Nacht 03:30) | die zweite Platte im Server |
| Server samt Platten weg (Brand, Diebstahl, Wasser) | **Kopie außer Haus** | das Kopie-Gerät an einem anderen Ort (verschlüsselt) |

## 1. Hauskern startet nicht mehr oder ist verstellt
1. Am Handy: ⚙ → 💾 Sicherung → einen Stand von vor dem Problem wählen → **Wiederherstellen**.
2. Geht das Handy gar nicht mehr: am Server `sudo systemctl restart hauskern`. Hilft das nicht → Punkt 2.

## 2. Der Heimserver selbst ist kaputt (Platten sind noch ok)
1. Neuen Mini-PC mit Debian einrichten, Hauskern-Ordner draufkopieren, `bash install.sh` ausführen.
2. Die NAS-Platten anschließen – Hauskern erkennt sie wieder (⚙ → NAS).
3. ⚙ → 💾 Sicherung → die neueste `Hauskern-Sicherung…zip` (liegt auch auf der Spiegel-Platte) wiederherstellen.

## 3. Eine NAS-Platte ist kaputt
1. Hauskern meldet das per Push (Dienste-Wächter / Platten-Prüfung).
2. Neue Platte kaufen, einbauen, in Hauskern unter ⚙ → NAS als Ersatz wählen – der Spiegel füllt sie wieder auf.

## 4. Alles zu Hause ist weg
Dafür ist die **Kopie außer Haus** da. Du brauchst: das Kopie-Gerät (oder Zugang dazu) und das **Kopie-Passwort** vom Notfall-Zettel.
1. Am einfachsten direkt am Kopie-Gerät: Bildschirm + Tastatur anschließen, anmelden, dann
   `sudo bash notfall-holen.sh /srv/kopie/restic /mnt/neue-platte`
   (das Skript liegt auch auf GitHub im Hauskern-Ordner).
2. Danach wie bei Punkt 2 einen neuen Server aufsetzen und die zurückgeholten Daten auf die NAS-Platte kopieren.
3. Hauskern-Einstellungen: die neueste `Hauskern-Sicherung…zip` aus den zurückgeholten Daten wiederherstellen.

**Ohne Kopie-Passwort kann niemand die Kopie lesen – auch du nicht.** Deshalb: Zettel drucken und gut aufheben.

## Monatlicher Selbsttest (macht Hauskern allein)
- Hauskern prüft einmal im Monat die Kopie außer Haus und holt testweise eine Datei zurück.
- Ergebnis: ⚙ → 🛟 Kopie außer Haus („Rücksicherungs-Test …“). Klappt etwas nicht, kommt ein Push.
