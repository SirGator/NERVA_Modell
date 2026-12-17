# Aktive Kameraperspektive in der Blender-Anwendung

**Blender lief in zwei separaten Debian-Gästen.** Die Anwendung bestätigte **20/20** Tastendrücke und erreichte in beiden Sitzungen dieselben fünf Kamerapositionen. Die mittlere Bildbewegung des näheren Körpers betrug pro seitlichem Schritt rund **50 px**, die des ferneren rund **27 px**. Die beiden Spuren reproduzierten sich einschließlich der vollständigen Bildprüfsummen und Befehlsquittungen exakt. Nach jedem Tastendruck wurde die aktuell in Blender gezeichnete Kameraansicht zusammen mit der restlichen Oberfläche neu abgegriffen. [Vorabplan](PLAN.md) · [Messdaten und Spikes](results/viewport.json.gz)

Das Kriterium der exakten Wiederkehr zu bereits besuchten Rasterbildern **blieb unerfüllt**. An einem quittierten Randanschlag änderte sich in jedem Gast ein einzelner Pixelkanal um eine Stufe. Bei Rückkehr zu bestimmten Kamerapositionen wichen bis zu zehn Pixel mit höchstens einer Kanalstufe ab. Alle acht vorgesehenen Bewegungen pro Gast ergaben großflächige Änderungen. Die zwei Wartepaare pro Gast blieben bytegleich zum unmittelbar vorangegangenen Bild. Die Bildschirmdaten umfassen die Blender-Bedienoberfläche mit dem Kamerabild.

| Versuch auf den Blender-Bildschirmen | Richtung bei 16 Bewegungen | Stumm bei 8 stationären Schritten |
| --- | ---: | ---: |
| Intakte lokale Bewegungsschaltung | 16 | 8 |
| Permutierte Spalten des Folgebilds | 0 | 0 |
| Frühe oder späte Zuleitung getrennt, je Eingriff | 0 | 8 |
| Zweite Zuleitung zeitlich verschoben | 0 | 8 |

Die gleichen acht physischen Bewegungen wiederholen sich in beiden Gästen. Die Rezeptor- und Bewegungsprogramme wurden unverändert auf die vollständigen Bildschirmabzüge angewandt. Die früheren Prüfungen nutzten gerenderte Einzelbilder. Die Bewegungsschaltung hat feste Verbindungsmuster. Der Pilot verwendet vorgegebene Tasten und untersucht den tatsächlichen visuellen Eingang für eine spätere freie Motorwahl. [Bewegungsschaltung und frühere Kontrollen](https://github.com/SirGator/NERVA_Modell/blob/a6329d6ed529c9a3bb043ab861df6fe0f39bdba1/research/action_effect/active_blender/local_motion/native/README.md)

Im anschließenden Versuch wählte das native Gewebe seine Kameraschritte direkt in derselben Anwendung. Die lernenden Netze erzielten **13/32** Kamerabewegungen, eingefrorene Netze **4/32** und die gleichverteilte Kontrolle **24/32**. Beide Lernläufe besuchten je drei Positionen, beide Zufallsläufe je vier. Alle 64 freien nativen Entscheidungen wurden in die Anwendung übertragen und die tatsächlich angezeigten Folgen wieder dem Gewebe zugeführt. [Freie native Kamerawahl in Blender](native_choice/README.md)

Zwei weitere physische Szenen prüften die Übertragung des Bewegungssignals. Die Schaltung erkannte **32/32** Bewegungen und blieb bei **48/48** stationären Beobachtungen stumm. Im Replay dieser beiden Szenen und der Ausgangsszene vermied eine zusätzliche lokale Motorplastizität unmittelbare Wiederholungen wirkungsloser Tasten in **18/18** Lernverläufen. Der Motorweg erhielt die tatsächlichen Sensorimpulse und bestätigten Tasten. Die Zufallskontrollen nutzten mehr Übergänge. [Physischer Szenenwechsel](transfer/README.md) · [Gepaarte native Motorprüfung](outcome_replay/README.md)

In acht folgenden Blender-Gästen prüften wir dieselbe lokale Anpassung während der laufenden Anwendung. Über je 64 freie Gelegenheiten bewegte die intakte Regel die Kamera **44**-mal, mit getrenntem Hemmweg **36**-mal, eingefroren **4**-mal und bei Zufallswahl **56**-mal. Direkte Wiederholungen wirkungsloser Tasten sanken von **16** auf **0** gegenüber dem getrennten Weg. Beide intakten Verläufe pendelten anschließend an derselben Grenze und besuchten je drei Positionen. [Tatsächliche freie Kamerawahl mit lokaler Anpassung](outcome_live/README.md)

Eine weitere Blender-Umgebung erlaubt über vier Pfeiltasten Seitwärts- und Höhenbewegungen der Kamera. Der technische Gast erreichte mit festgelegten Tasten alle **25** Positionen. Beide sichtbaren Körper folgten bei allen **40** Bewegungen der jeweils erwarteten Projektionsachse. Der native Differenzpfad reagierte bei allen 40 Bewegungen und blieb bei vier Randanschlägen und vier Wartefenstern stumm. Die größere Umgebung bietet 80 gerichtete Nachbarübergänge für freie Auswahlversuche. [Physischer Test der zwei Kameraachsen](plane/README.md)

## Wiederholung

Das Startprofil des separaten Gasts verwendet den KVM-Hostprozessor für die von Blender benötigten CPU-Merkmale. Das zuvor verwendete virtuelle Standardprozessormodell brach mit fehlendem SSE4.2 ab. Ein zweiter Starttest öffnete den Einrichtungshinweis über der Szene. Die geprüfte Konfiguration lädt eigens vorbereitete Benutzereinstellungen aus dem schreibgeschützten privaten Startaufbau und verwendet die softwaregerenderte Blender-Ansicht. Der dauerhafte Debian-Gast dient dabei weder als Bildquelle noch als Eingabeziel.

Ab `NERVA_Modell/research` einmalig mit dem vorhandenen verifizierten Archiv von Blender 4.5.3 und einem frischen privaten Ordner. Der Blender-Pfad und das entpackte Programmverzeichnis müssen auf dieselbe Distribution verweisen.

```bash
task=action_effect/active_blender/debian_viewport
mkdir -p "$ASSETS"
BLENDER_USER_CONFIG="$ASSETS" "$BLENDER" --background --factory-startup --python-exit-code 1 \
  --python "$task/prepare.py" -- "$ASSETS/camera.blend"
mkfs.ext4 -L NERVA-BLENDER -d "$BLENDER_DIST" "$ASSETS/blender.ext4" 1600M
python3 -B -m action_effect.active_blender.debian_viewport.capture --assets "$ASSETS" --private "$LAP_A"
python3 -B -m action_effect.active_blender.debian_viewport.capture --assets "$ASSETS" --private "$LAP_B"
```

Die archivierten Tasten, Kamerastellungen und nativen Antworten lassen sich ohne Gast prüfen. Die optionale vollständige Prüfung liest die privaten Originalaufnahmen und verwendet den vorherigen 32×20-Rezeptorbuild und nativen Bewegungsdetektor. Neue physische Läufe benötigen hardware- und versionsabhängige Prüfsummen. Eine selbst erzeugte ext4-Datei bekommt eine eigene UUID. Private Originalaufnahmen bleiben außerhalb des Repositorys.

```bash
study=action_effect.active_blender.debian_viewport.verify
python3 -B -m "$study" verify
python3 -B -m "$study" verify --motion "$MOTION_BINARY"
python3 -B -m "$study" verify --private "$LAP_A" "$LAP_B" --sensor "$SENSOR_BINARY" --motion "$MOTION_BINARY"
```
