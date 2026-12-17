# Vier Kamerarichtungen in der laufenden Blender-Anwendung

Ein frischer isolierter Debian-Gast bestätigte **44 von 44 Tastendrücken**.
Die Kamera erreichte alle **25 Positionen** eines 5×5-Rasters. Bei allen
**40 Bewegungen** verschoben sich beide Bildmarkierungen mit dem
erwarteten Vorzeichen entlang der richtigen Achse. Die vier
Randanschläge und vier Wartefenster erfüllten die stationäre
Bildprüfung. Der unveränderte kalibrierte native Rezeptorpfad
lieferte bei allen 40 Bewegungen Differenzimpulse und blieb bei
allen acht stationären Gelegenheiten stumm. [Vorabplan](PLAN.md) ·
[Hardware- und Sensorsummen](results/summary.json)

Im anschließenden gepaarten Pilot mit freier Vier-Tasten-Wahl bewegte die intakte Motorplastizität die Kamera **22/32**-mal, der unterbrochene Hemmweg **19/32**-mal und die eingefrorene Kontrolle **2/32**-mal. Diese drei Netze besuchten je drei Positionen. Die Zufallskontrolle erreichte **26/32** Bewegungen und zehn Positionen. Beide horizontalen Motorwege hatten im intakten Lauf in allen 32 Entscheidungen ein Quorum. Die vertikalen Quoren gewannen jedes Mal. [Freie native Vier-Tasten-Wahl](live_choice/README.md)

Zwei weitere physische Sitzungen zeichnen das vollständige Feld mit je **100 bestätigten Tasten und 25 Wartefenstern** auf. Alle **160** Bewegungen erzeugten Differenzimpulse. Die **40** Randanschläge und **50** Wartefenster blieben stumm. Die 8×8-Impulse einer Position stimmten in beiden Gästen überein. Bei einem Vergleichspaar verschoben sich zwei kalibrierte Differenzimpulse um je 1 µs. Die beiden vollständigen Aufnahmen werden im Replay getrennt verwendet. [Vollständige physische Übergänge](transition_bank/README.md)

| Taste | Bewegungen mit passender Bildverschiebung | Absoluter Betrag Cyan | Absoluter Betrag Bernstein |
| --- | ---: | ---: | ---: |
| Links | 14/14 | 49,83–50,54 px | 26,88–27,80 px |
| Rechts | 14/14 | 49,83–50,52 px | 26,83–27,83 px |
| Hoch | 6/6 | 48,93–51,66 px | 27,57–28,55 px |
| Runter | 6/6 | 48,92–51,66 px | 27,69–28,50 px |

Die beiden Weltachsen wurden getrennt um jeweils 0,25 Szeneneinheiten
verschoben. Der Bildschirm zeigt dabei die in Blender gezeichnete
Kameraansicht mit fester Blickrichtung. Das Programmmedium und das
Debian-Medium waren schreibgeschützt. Jede Taste wurde über QEMU
gedrückt und losgelassen. Blender bestätigte den Kameraübergang
über den getrennten Messkanal. Ein externer Beobachter bestimmte
beide Markierungsschwerpunkte aus dem jeweils neu erfassten Bild.
[Kameraoperator](viewport.py) · [Erfassung](capture.py)

Die ersten Bilder an allen 25 Stellungen lieferten 25 verschiedene
tonische 32×20-Adressmengen. Über alle Gelegenheiten gab es 33
vollständige RGB-Prüfsummen und 43 verschiedene geordnete Bildpaare.
Bei Wiederansichten änderten sich gegenüber dem ersten Bild der
jeweiligen Stellung bis zu 63 Pixel um höchstens eine Kanalstufe.
Die vollständigen Bilder gingen einschließlich dieser Änderungen
durch die bestehende Transduktion. Im öffentlichen Archiv verweisen
die Bildprüfsummen auf tonische 32×20-Impulse sowie die bisherige
und die kalibrierte phasische Antwort für jedes geordnete Bildpaar.
Rohbilder bleiben im privaten Labor. [Öffentliche Messdaten](results/observations.json.gz)

Die vorab festgelegte Folge prüft die physische Eingabe und
Beobachtbarkeit der Kameraebene. Sie deckt ausgewählte Übergänge
in einer Szene ab. Ob ein lernendes Gewebe die erweiterten
Handlungsmöglichkeiten selbstständig erschließt, bleibt offen.

## Reproduktion

Aus `NERVA_Modell/research` lassen sich die archivierten
Tastenquittungen, Kamerastellungen und Messsummen prüfen. Mit den
privaten Rohaufnahmen und dem ursprünglichen 32×20-Build wird
zusätzlich jede native Impulsfolge und jede Bildmessung wiederholt.
Der `ASSETS`-Ordner ist der bereits geprüfte schreibgeschützte
[Blender-Startaufbau](../README.md).

```bash
m=action_effect.active_blender.debian_viewport.plane
python3 -B -m "$m.verify" verify
python3 -B -m "$m.verify" verify --private "$PRIVATE" --assets "$ASSETS" --sensor "$SENSOR_BINARY"
```

Für eine weitere physische Erfassung ein frisches privates
Verzeichnis außerhalb des Repositorys verwenden. Ein neuer Lauf
erhält eigene Quittungen, Zeitwerte und Bildprüfsummen.

```bash
umask 077
python3 -B -m "$m.capture" --private "$NEW_PRIVATE" --assets "$ASSETS"
```
