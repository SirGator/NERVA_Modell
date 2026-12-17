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

Eine Untersuchung aus den 32 tatsächlichen Zuständen der intakten Vier-Tasten-Sitzung änderte in diagnostischen Kopien ausschließlich die Reihenfolge der Motorvorbereitung. In jedem Zustand konnte sowohl die linke als auch die rechte Taste bei mindestens einer Reihenfolge gewinnen. Alle **2.304** nativen Zeitproben ließen sich exakt wiederholen. Die absoluten Zeitpunkte der Vorhersagen verschoben sich mit der Vorbereitung. Ihre Adressen und die Zeiten relativ zur Vorbereitung blieben in den intakten Zuständen gleich. [Nativer Vergleich aller 24 Zeitreihenfolgen](https://github.com/SirGator/NERVA_Modell/blob/4c74b80d521553a8f80c231f539035f65653acbf/research/action_effect/affordance_native_opponent/preparation_permutation/README.md)

In einem neuen physischen Netzstart konnte eine lokal gelernte Wiederholungshemmung alle vier Richtungen auswählen. Sie besuchte **6** Positionen und nutzte **8** neue gerichtete Wege. Mit unterbrochenem Hemmweg waren es **5** und **4**, eingefroren **3** und **1**, bei Zufall **14** und **20**. In allen zehn Wartefällen mit lernender Hemmung lagen zwei Quoren **10–30 µs** auseinander. [Kontextabhängige Hemmung in der echten Anwendung](recency_live/README.md)

Im vollständigen Replay der beiden physischen Übergangssammlungen verfehlte die gestaffelte Wiederholungshemmung das Erkundungskriterium in allen sechs Netzstarts. Pro Aufnahme entstanden in der intakten Bedingung **150** Wartefälle bei 384 Entscheidungen. In **18/36** gepaarten Proben veränderte allein die lernende Hemmung eine eindeutige Wahl zu Warten, während die Vorbereitung und die Wirkungsvorhersage gleich blieben. Die Auswertung rekonstruierte die lokalen Gewichtsänderungen unabhängig aus den bestätigten sensorischen Eingängen. [Vollständiger nativer Vergleich](recency_replay/README.md)

Eine getrennte frühe Freigabe hielt dem betroffenen Anschluss seinen späten Weg offen. In seiner Replay-Serie entstanden **0/384** knappe Entscheidungen pro Übergangstabelle. In **34/72** gepaarten Proben änderte die gelernte Hemmung die Wahl bei weiter verfügbarem spätem Weg. Der Vorteil gegenüber der Zufallskontrolle blieb aus. Im physischen Paar erreichte die intakte Regel bei je 16 Bewegungen **6 Positionen und 10 neue Wege**, gegenüber **5 Positionen und 4 neuen Wegen** mit unterbrochenem Hemmungsweg. Beide blieben ohne Wartefälle. [Vollständiger Vergleich](recency_release/README.md) · [Physischer Pilot](recency_release_live/README.md)

Von 416 verfügbaren neuen Ausgängen erreichten 350 ihr erstes Quorum spät. Bei diesen Ausgängen stammten 75,48 % der ankommenden Hemmung aus Merkmalen, die an allen 25 Kamerapositionen aktiv waren. Im gezielten Schnitt wurden 32 frühe Angebote wiederhergestellt, während unmittelbar gewählte neue Wege von neun auf sieben fielen. Damit werden die Spezifität der Hemmung und die zeitliche Auswahl zwischen freigegebenen Wegen getrennt prüfbar. [Rekonstruktion der lokalen Kontaktgewichte](recency_locality/README.md)

Zwei weitere physische Debian-Gäste erfassten das vollständige Feld mit gespiegelter Szene. Die Messung bestätigte 200 physische Tastenquittungen, 160 ortsverändernde Schritte und 90 stationäre Fenster. Alle 25 Positionen besaßen stabile zeitliche Eingangscodes, auch an der einzigen Kollision der bloßen 8×8-Adressmengen. Die beiden Umläufe derselben Szene ergaben dieselben sensorischen Impulsfolgen. [Gespiegelte Übergangssammlung](transition_transfer/README.md)

Eine lokale Häufigkeitsspur bei jedem hemmenden Kontakt erhöhte in beiden Szenen die Zahl früher Angebote für unversuchte Wege. Über sechs neue Netzstarts stieg die Zahl neuer Wege im Original von **73 auf 143**, in der Spiegelszene von **80 auf 117**. Die Zufallskontrolle erreichte jeweils **200**. Zugleich nahm die Hemmung bekannter Wege deutlich ab. Beide strengen Prüfungen blieben bei **0/6** Netzstarts. [Gleichbudgetiger nativer Vergleich und Reproduktion](recency_habituation/README.md)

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
