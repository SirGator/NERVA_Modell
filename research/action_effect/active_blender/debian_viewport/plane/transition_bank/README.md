# Alle Kameraschritte im 5×5-Feld

**Alle 100 Kombinationen von Kameraposition und Pfeiltaste wurden in zwei realen Blender-Sitzungen gemessen.** Dazu kommen je 25 Wartefenster. Beide Rundgänge erfüllten die physischen Kriterien. Die Hypothese vollständig identischer Impulszeiten bei gleichem Ort und gleicher Eingabe scheiterte an einem Übergang. Der Unterschied betrug eine Mikrosekunde.

[Vorabplan](PLAN.md) · [Komplettes Impulsarchiv](results/observations.json.gz) · [250 Beobachtungen](results/steps.csv) · [125 gepaarte Vergleiche](results/comparisons.csv) · [25 Stellungen](results/poses.csv) · [Zeitabweichungen](results/timing.csv) · [Auswertung](results/summary.json)

## Zwei tatsächlich durchlaufene Wege

Die [Blender-Anwendung](../README.md) lief in zwei separaten, netzlosen Debian-Live-Gästen mit schreibgeschützten Medien. Jeder Gast startete in der Mitte und kehrte ohne Rücksetzung dorthin zurück. Die Rundgänge besuchten alle gerichteten Nachbarübergänge und Randanschläge. Beim ersten Besuch jeder Kamerastellung wurde vor der nächsten Taste ein Bildpaar ohne Eingabe erfasst. Die zweite Wegkonstruktion kehrte die Priorität der vier Tasten um. In 94 von 125 gepaarten Fällen unterschied sich der unmittelbar vorherige Schritt einschließlich Warten. Die dauerhaft laufende VM war weder Quelle noch Ziel.

| Physischer Fall | Anzahl | Externe Bildprüfung bestanden | Kalibrierte Impulse vorhanden | RGB verändert |
| --- | ---: | ---: | ---: | ---: |
| Positionsänderung | 160 | 160 | 160 | 160 |
| Randanschlag | 40 | 40 | 0 | 1 |
| Warten | 50 | 50 | 0 | 0 |

Jede der 200 Tasten erhielt die Bestätigung von Druck, Freigabe und zugehörigem Blender-Ereignis. Es gab keinen Ausfall oder Ersatzlauf. Die Bewegungen lieferten 36 bis 72 kalibrierte phasische Impulse. Auch der ältere Differenzpfad meldete alle Bewegungen mit 27 bis 54 Impulsen und blieb sonst stumm. Die Kameraansicht und die übrige Oberfläche wurden gemeinsam aufgenommen. Die Farbschwerpunkte dienten ausschließlich der nachfolgenden externen Bewegungskontrolle auf beiden Achsen.

## Wie stabil sind die Beobachtungen?

Auf den 25 Kamerastellungen entstanden 45 verschiedene Vollbildprüfsummen und 149 verschiedene geordnete Bildpaare. Der eine Randanschlag mit geändertem RGB-Bild betraf einen Pixel mit einer Kanalstufe. Bei 48 von 202 erneuten Beobachtungen einer Stellung unterschieden sich gegenüber der ersten Aufnahme im jeweiligen Gast bis zu 63 Pixel mit höchstens einer Kanalstufe.

| Darstellung | Orte mit einem einzigen Code über beide Gäste | Anzahl verschiedener Codes |
| --- | ---: | ---: |
| Vollständiges RGB | 16/25 | 45 |
| 8×8, aktive Adressen | 25/25 | 25 |
| 8×8, Adressen einschließlich aller Zeitpunkte | 25/25 | 25 |
| 32×20, aktive Adressen | 25/25 | 25 |
| 32×20, Adressen einschließlich aller Zeitpunkte | 21/25 | 29 |

Beim Schritt von (−1, 0) nach (−2, 0) lagen die zwei kalibrierten Impulse der Adresse 218 bei 1.154 und 2.354 µs im ersten Gast und bei 1.155 und 2.355 µs im zweiten. Beide Übergänge hatten 36 Impulse und 20.753 veränderte Pixel. Beim früheren Differenzpfad verschob sich derselbe erste Impuls. Bei den übrigen 124 Vergleichen waren beide Differenzantworten vollständig identisch.

Die [nachträgliche Zeitdiagnose](timing.py) ordnet für jede Adresse die Zeitpunkte nach ihrer Rangfolge. Sie bewahrt mehrfache Impulse derselben Adresse. Beim feineren tonischen Raster wichen bei vier Stellungen auf der mittleren Zeile einzelne Zeitpunkte um jeweils eine Mikrosekunde ab. Alle beobachteten Varianten bewahrten die Anzahl der Impulse jeder Adresse. Die Diagnose nimmt keine Korrektur vor.

Die 8×8-Tonik gestattet innerhalb dieser beiden Aufzeichnungen eine eindeutige Fortsetzung nach Ort. Die phasische Antwort sollte für spätere kontrollierte Versuche **getrennt nach Rundgang** geprüft werden. Der beobachtete Unterschied lässt offen, wie empfindlich ein nachgelagertes Modell auf diese Timingvariation reagiert. Beim Austausch von Übergängen wird eine neue Folge aus physisch beobachteten Einzelschritten zusammengestellt. In Blender tatsächlich durchlaufen wurden nur die beiden vorab festgelegten Folgen. Diese Messung prüft keine freie neuronale Wahl. Sie belegt auch keine allgemeine Unabhängigkeit von der Vorgeschichte.

## Datenformat

Das öffentliche Archiv enthält keine Rohbilder. `sessions` umfasst `forward` und `reverse` mit jeweils 100 Tasten unter `rows` und 25 Schritten unter `waits`. Nach `step` zusammengeführt ergeben sie die physische Chronologie. `before_pose` und `after_pose` sind externe Paare (x, y). `before` und `after` sind SHA256-Werte der unveränderten RGB-Bytes. `coarse[hash]` und `stimuli[hash]` enthalten die 8×8- und 32×20-Impulslisten. Die Einträge in `phasic` verbinden `pair` aus beiden Prüfsummen mit `pulse` für die kalibrierte Antwort und `old` für den früheren Pfad. Die geordneten Pakete enthalten Zeit in µs und signierte Rezeptoradresse. `pixels` enthält die optischen Messungen in der gemeinsamen Chronologie der beiden Folgen. In `comparisons.csv` bedeutet 1 beim jeweiligen Code Gleichheit beider Aufnahmen. `different_prior_key` kennzeichnet dagegen einen unterschiedlichen vorherigen Schritt.

## Wiederholung

Ab `NERVA_Modell/research` prüfen die ersten drei Befehle die veröffentlichten Daten, alle Quittungen und Tabellen. Die anschließende private Prüfung liest die vollständigen Bildschirmabzüge beider Aufnahmen erneut mit den festgelegten nativen Rezeptorprogrammen. Sie wurde beim Erstellen des Archivs ohne Abweichung ausgeführt.

```bash
m=action_effect.active_blender.debian_viewport.plane.transition_bank
python3 -B -m unittest "$m.test_bank"
python3 -B -m "$m.verify" verify
python3 -B -m "$m.timing" verify
root=../../Messungen/LR-0090-I-active-vision
python3 -B -m "$m.export" verify --private "$root/viewport-plane-bank" \
    --assets "$root/viewport-assets" --sensor "$SENSOR_BINARY"
```

Eine neue physische Aufnahme erfordert die [unveränderten Anwendungsmedien und Rezeptorbuilds](../README.md) sowie einen frischen privaten Ordner. Der letzte Befehl erzeugt ein eigenes Archiv außerhalb des Repositorys. Für eine separate Gesamtauswertung eine Kopie der Studie ohne deren bisherigen Ergebnisordner verwenden, `--archive` weglassen und die beiden Auswertungen mit `write` starten.

```bash
lab="$root/viewport-plane-bank-repeat"
python3 -B -m "$m.capture" --private "$lab" --assets "$root/viewport-assets"
python3 -B -m "$m.export" record --private "$lab" --assets "$root/viewport-assets" \
    --sensor "$SENSOR_BINARY" --archive "$lab/observations.json.gz"
```
