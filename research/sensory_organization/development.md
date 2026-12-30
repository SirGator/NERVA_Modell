# Wie gut lernt ein ungeteiltes Netz zwei Zeichenpaare?

Die erste Versuchsreihe dient der Einstellung des Lernversuchs. Sie
verwendet acht Starts (29002 bis 29009), je zwölf Einstellungen und
vier Zuordnungen. Start 29001 bleibt für technische Prüfungen reserviert.
Keiner dieser Starts zählt später zum Architekturvergleich.

## Was als Lernen zählt

Pro Start verteilen wir vier motorische Gruppen zufällig auf die vier
Zeichen. Innerhalb von A (`i` und `m`) und B (`c` und `x`)
vertauschen wir die Zuordnung unabhängig voneinander. Jedes der
vier Netze beginnt mit derselben Schaltung und sieht die gleichen
Bilder in gleicher Reihenfolge. Nur die motorischen Folgen in der
Übung unterscheiden sich.

Eine Wahl gilt als richtig, wenn die angeforderte Gruppe die meisten
Zellen mit mindestens einem Spike hat. Gleichstände und Stille zählen
als Fehler. Ein **Wechsel** verlangt beim selben Bild richtige Wahlen
unter **beiden** Zuordnungen seines Paars bei fester Zuordnung des
anderen Paars. Eine rein bildabhängige Antwort kann dabei keinen
Punkt erzielen. Diese Prüfung misst die erlernte Bindung des visuellen
Musters an eine Handlung. Sie beweist kein allgemeines Regelverständnis.

Ein Durchgang pro Paar umfasst sechs Bilder in neu gemischter Folge,
je zwei Zeichen in `base`, `zoom` und `font`. Die meisten Einstellungen
verwenden sechs Durchgänge je Paar. Wir prüfen vor der ersten Übung,
nach A und nach B auf eigenen Kopien. Für die neuen Ansichten
`zoom2`, `joint`, `bold` gibt es je Paar und Start zwölf Wechsel
und 24 einzelne Wahlen. Durch die vier Zuordnungen und Bildvarianten
entstehen weiterhin nur acht unabhängige Starts. Alle Prozentwerte
sind deskriptiv.

## Ergebnisse auf neuen Ansichten

Die ersten drei Spalten messen Wechsel. Die letzten drei zählen
einzelne Wahlen beider Paare nach Abschluss von B.

| Einstellung | A nach A | A nach B | B nach B | Treffer | Stille | Gleichstand |
|---|---:|---:|---:|---:|---:|---:|
| initial | 0,0 | 0,0 | 0,0 | 0,0 | 100,0 | 0,0 |
| all | 47,9 | 12,5 | 5,2 | 18,0 | 0,0 | 66,1 |
| short | 0,0 | 0,0 | 1,0 | 8,9 | 72,9 | 7,0 |
| compact | 4,2 | 5,2 | 3,1 | 18,5 | 63,8 | 6,0 |
| fast | 37,5 | 20,8 | 9,4 | 32,6 | 13,8 | 26,6 |
| slow | 29,2 | 17,7 | 9,4 | 28,9 | 20,6 | 26,8 |
| low | 70,8 | 50,0 | 6,2 | 40,6 | 0,0 | 19,0 |
| sparse | 25,0 | 15,6 | 12,5 | 29,9 | 24,2 | 23,7 |
| extended | 16,7 | 11,5 | 6,2 | 25,8 | 34,4 | 20,1 |
| sensitive | 18,8 | 18,8 | 11,5 | 28,9 | 15,1 | 31,0 |
| delayed | 12,5 | 12,5 | 12,5 | 27,3 | 12,5 | 30,7 |
| fixed_inner | 31,2 | 17,7 | 10,4 | 28,9 | 14,1 | 27,6 |

Vor dem Lernen gelingt kein Wechsel. Mit `low` gelingen nach A auf
Übungsbildern 92 von 96, auf neuen Ansichten 68 von 96 Wechseln.
Nach B sind es auf neuen Ansichten 48 von 96 für A und 6 von 96
für B. Keine Einstellung löst in einer neuen Ansicht alle vier
Zeichen unter allen vier Zuordnungen. Die Ergebnisse reichen für
einen Vergleich der Stabilität beider Fähigkeiten noch nicht aus.

Hier kommt A immer zuerst. Zugang zur motorischen Gruppe,
Eigenaktivität während der Übung und die unterschiedliche
Trennbarkeit der Bilder sind mögliche Gründe für die Schieflage.
Als Nächstes sollen eine gemeinsame Voranregung der motorischen
Zellen in der Übung und eine Umkehr der Zeichenfolge diese
Erklärungen trennen.

## Nachrechnen

[Schaltung](../examples/sensory_organization/main.rs) ·
[Einstellungen](calibrate.py) · [Lernfolgen](trials.py) ·
[Auswertung](scores.py) · [Alle 384 Einzelversuche](results/development.json.gz)

Der erste Lauf mit vier parallelen Prozessen benötigte 41,39 Sekunden
Wandzeit und 162,89 CPU-Sekunden der Kindprozesse. Deren maximaler
Einzelwert für den Speicher betrug 36.784 KiB. Für eine exakte
Wiederholung gehört die Rust-Schaltung zum Stand `a8a1e06`.
Die Laufzeit und der Hash einer lokal gebauten Binärdatei können
abweichen. Ab `NERVA_Modell/research` liest der erste Befehl das
Archiv und der zweite rechnet die Serie mit freiem Zielpfad neu.

~~~sh
python3 -B -m sensory_organization.calibrate sensory_organization/results/development.json.gz
python3 -B -m sensory_organization.calibrate /tmp/nerva-dev.json.gz \
  --binary target/release/examples/sensory_organization \
  --folder /tmp/nerva-dev --jobs 4
python3 -B -m unittest discover -s sensory_organization -t .
~~~
