# Vier konkurrierende Motoranschlüsse in der gemessenen Blender-Umgebung

**Die lokale Hemmung änderte die Wahl, das Explorationskriterium scheiterte in beiden Aufnahmen bei allen sechs Starts.** Mit intaktem Pfad nutzte jeder Start alle vier Tasten. Im Mittel erreichte das Gewebe 7,83 von 25 Positionen, bei unterbrochenem Pfad 9,67 und bei gleichverteilten Tasten 18. Bei der intakten Variante führten 150 von 384 Gelegenheiten zu Warten. In allen 150 Fällen lagen die beiden frühesten Quoren weniger als 50 µs auseinander.

## Was hier erprobt wurde

Die [physische Übergangstabelle](https://github.com/SirGator/NERVA_Modell/blob/6102639c05b02d06e6de7e8d2e89e173383baaf2/research/action_effect/active_blender/debian_viewport/plane/transition_bank/README.md) stammt aus zwei abgeschlossenen Debian-Sitzungen in Blender. In dieser Studie wählte der native Host frei. Die Umgebung spielte zu seiner Wahl die gemessene Wirkung vor. Es gab dabei keine weiteren Eingriffe in laufende Gäste. Für jede Stellung liegen alle vier Tasten und eine Warteprobe vor.

Die neuronalen Arme erlebten zuerst zweimal die acht physisch belegten Bewegungen des [früheren Live-Versuchs](../live_choice/README.md). Danach startete die Kamera jeweils in der Mitte. Die 64 freien Gelegenheiten eines Laufs teilten einen fortgesetzten neuronalen Zustand. Der Host erhielt vor jeder Wahl ausschließlich die signierten tonischen 8×8-Impulse. Nach der Wahl folgten die ausgeführte Taste und die kalibrierten Differenzimpulse des zugehörigen Bildpaares. Warten erhielt keine Motorkopie. Alle Koordinaten, die Auswahl der gemessenen Kante und die Erfassung des Fortschritts blieben beim externen Beobachter.

Die vier neuronalen Arme nutzten jeweils 13.135 Zellen und 1.222.040 Kontakte mit den gleichen vier Anschlüssen und dem gleichen früheren Wirkungspfad. Der [native Versuch](https://github.com/SirGator/NERVA_Modell/tree/872848d4cad1e78fc43fef24c581ce8a3416c8da/research/action_effect/affordance_native_opponent) verändert die Konkurrenz über lokale Dreierkoinzidenzen in 2×2-Rezeptorfeldern. Ein bestätigter Motorimpuls mit zeitlich passender sensorischer Änderung verstärkt die aktiven hemmenden Kontakte dieses Anschlusses um 0,0018 bis zur Obergrenze 0,0054. Bestehende Gewichte klingen je freiem Schritt vor dem Zuwachs mit Faktor 0,92 ab. Während der Einübung bleibt dieser zusätzliche Pfad ohne Zuwachs. Der bisherige Mechanismus kann währenddessen lernen.

* `intact` verwendet die tatsächlichen Koinzidenzen.
* `cut` trennt den neuen Hemmweg für den gesamten Lauf. Die gestaffelte Erregung der Ausgänge bleibt erhalten.
* `motor_only` verwendet im neuen Pfad bei jedem Reiz dieselben 112 aktiven Zellen. Die Zahl entspricht dem vorher gemessenen Median. Der bisherige Bildpfad bleibt aktiv.
* `frozen` friert die synaptischen Änderungen des gesamten Modells ein.
* `uniform` zieht unabhängig vom Zustand eine der vier Tasten mit gleicher Wahrscheinlichkeit. Dieser externe Vergleich hat keine Warteoption und kennt die Wirkung nicht.

[Versuchsplan und technische Ausschlüsse](PLAN.md) dokumentieren die sechs Starts 95801 bis 95806 und die ursprünglichen Kriterien. Pro Aufnahme mussten mindestens vier der sechs Starts gleichzeitig mehr Positionen und mehr neue gerichtete Wege als **jede** Kontrolle sowie mindestens so viele Bewegungen wie die Gleichverteilung erreichen. In [gates.csv](results/gates.csv) verfehlte jeder Start bereits jede der drei Einzelbedingungen.

## Ergebnisse pro Aufnahme

Die beiden Läufe über die Tabellen `forward` und `reverse` lieferten dieselben untenstehenden Zahlen. Eine Zeile umfasst sechs Sitzungen zu je 64 Gelegenheiten **einer** Aufnahme. Positionen einschließlich Startpunkt und neue Wege sind Mittelwerte je Sitzung. Die übrigen Spalten sind Zählungen über 384 Gelegenheiten. Neue Wege zählen jede gerichtete Bewegung höchstens einmal je Sitzung und schließen die acht eingeübten Wege aus. Eine direkte Wiederholung ist derselbe wirkungslose Tastendruck unmittelbar nach einem solchen. Rückkehr bezeichnet eine Bewegung unmittelbar zurück zur Ausgangsposition des vorigen Schritts.

| Arm | Positionen | Neue Wege | Bewegungen | Randanschläge | Warten | Direkte Wiederholungen | Rückkehr |
|---|---:|---:|---:|---:|---:|---:|---:|
| Intakt | 7,83 | 9,83 | 146 | 88 | 150 | 0 | 39 |
| Unterbrochen | 9,67 | 9,17 | 221 | 163 | 0 | 0 | 77 |
| Bildunabhängig | 9,17 | 11,00 | 127 | 94 | 163 | 0 | 25 |
| Eingefroren | 3,00 | 1,00 | 12 | 372 | 0 | 366 | 0 |
| Gleichverteilt | 18,00 | 29,17 | 314 | 70 | 0 | 21 | 80 |

Gegenüber dem unterbrochenen Pfad entfielen sowohl 75 Randanschläge als auch 75 Bewegungen. Die Zahl wiederholter Tasten insgesamt sank von 109 auf 8. Das intakte Modell besuchte in den vier aufeinanderfolgenden Abschnitten von 16 Schritten zusammen über die sechs Starts 30, 3, 1 und 7 zusätzliche Positionen. Allein eine höhere Tastenvielfalt belegt hier keine breitere Nutzung des Raumes. Auch gegenüber der bildunabhängigen Hemmung ergibt sich kein Vorteil bei der räumlichen Erschließung. Der Abstand zur eingefrorenen Kontrolle lässt sich dem neuen Pfad allein nicht zuschreiben, weil auch die bisherigen Mechanismen dort keine Gewichte verändern.

[Die gepaarten Differenzen](results/paired.csv) vergleichen je Aufnahme die gleichen sechs Starts. Gegenüber dem unterbrochenen Pfad betrug die mittlere Differenz bei den Positionen −1,83 (Perzentile −6,67 bis +2,67), bei neuen Wegen +0,67 (−5,17 bis +6,67) und bei Bewegungen −12,50 (−17,83 bis −6,83). Die angegebenen 2,5- und 97,5-Prozent-Quantile beruhen deskriptiv auf allen 6⁶ Bootstrap-Ziehungen der gepaarten Starts bei fester Bildtabelle. Die Bildfolge und ihre Abschnitte liefern keine unabhängigen Wiederholungen.

## Warum der Host wartete

Der Host verlangt mindestens 50 µs Vorsprung des frühesten Quorums. [Die Zusatzdiagnose](results/waiting.csv) unterscheidet ausbleibende Antworten von zeitlich zu engen Entscheidungen.

| Arm | Ohne Quorum | Abstand unter 50 µs | 10 µs | 20 µs | 30 µs | 40 µs |
|---|---:|---:|---:|---:|---:|---:|
| Intakt | 0 | 150 | 53 | 68 | 20 | 9 |
| Unterbrochen | 0 | 0 | 0 | 0 | 0 | 0 |
| Bildunabhängig | 0 | 163 | 17 | 112 | 26 | 8 |
| Eingefroren | 0 | 0 | 0 | 0 | 0 | 0 |

Exakte Gleichstände traten nie auf. Bei sämtlichen 313 knappen Entscheidungen fiel mindestens eines der beiden frühesten Quoren zeitlich auf eine der neun Erregungsstufen seines eigenen Anschlusses. Relativ zur Vorbereitung kommen diese Impulse nach 4.000 µs plus 100 µs und dann in Abständen von 90 µs.

Die [36 gepaarten Eingriffe](results/probes.csv) je Aufnahme verwendeten verworfene Kopien unmittelbar vor den Schritten 1, 2, 8, 16, 32 und 64. Vorbereitung, Prognose, Bereitschaft, Zahl der Koinzidenzen und vorangegangene motorische und sensorische Spuren blieben in jedem Paar erhalten. Die intakte Kopie stimmte stets mit dem anschließenden echten Modellschritt überein. Das Trennen der neuen Hemmung auf der zweiten Kopie änderte in 28 von 36 Paaren die Quorumzeiten und in 23 die Wahl. In fünf Fällen wechselte die Taste. In 18 Fällen gab es ohne den Hemmweg eine eindeutige Taste und mit dem Hemmweg Warten. Diese 18 Fälle verteilen sich in der Reihenfolge der sechs Prüfzeitpunkte auf 0, 6, 4, 3, 3 und 2.

Im zweiten freien Schritt zeigten alle sechs Starts denselben zeitlichen Übergang. Bei Start 95801 kam Rechts ohne den Hemmweg nach 19.001 µs, Unten nach 19.081 µs. Mit Hemmung rückte Rechts auf die erste zusätzliche Stufe bei 19.101 µs. Unten blieb bei 19.081 µs. Aus 80 µs Vorsprung für Rechts wurden 20 µs Vorsprung für Unten und damit Warten. Die Kopien isolieren die Wirkung der Hemmung bei vorhandener Rampe. Ein eigener Eingriff an der Rampe wäre nötig, um deren Beitrag unabhängig zu bestimmen.

## Prüfgrenzen und Fehlerkontrolle

Der erste technische Build ließ die Wirkungsbestätigungen der Einübung über die Taktgrenze bestehen. Die 15 vollständig erfassten Sitzungen und vier Wiederholungen dieses abgebrochenen Versuchs sind ausgeschlossen. Im korrigierten Host muss die Motorkopie aus dem aktuellen Zeitfenster stammen. Bei 95801 erhielt im ersten freien Schritt ausschließlich der tatsächlich bestätigte rechte Anschluss Gewicht. [credit_audit.py](credit_audit.py) rekonstruierte unabhängig die räumlichen Detektoren und die Entwicklung ihrer Einzelgewichte aus den Impulsen. In allen 3.072 neuronalen Entscheidungen stimmten Aktivierungszahl, Zahl der geänderten Kontakte und Gewichtssummen je Anschluss innerhalb einer absoluten Toleranz von 0,000002 überein. Die 546 Bestätigungen mit möglichem Zuwachs verteilen sich auf die beiden lernenden Varianten mit aktivem Pfad und beide Aufnahmen.

Bei einer Verknüpfung archivierter Bewegungen kann die RGB-Prüfsumme des letzten Bildes von derjenigen des nächsten gemessenen Ausgangsbildes abweichen. Das kam im intakten Arm 42-mal beziehungsweise 44-mal vor. In jedem Fall musste der vollständige tonische Impulszug gleich sein. Die phasische Wirkung stammt immer aus einem tatsächlich zusammen aufgenommenen Bildpaar. Keine der 30 gepaarten Trajektorien wählte den Übergang von (−1, 0) nach (−2, 0), der in den beiden Aufnahmen zwei Impulszeiten um eine Mikrosekunde verschiebt. [Die Übereinstimmung der beiden Tabellen](results/order_comparison.csv) prüft damit weder Empfindlichkeit gegenüber diesem Zeitunterschied noch Transfer auf eine neue Szene.

## Reproduktion

Die folgenden Befehle laufen in `NERVA_Modell/research` mit der vorhandenen Python-Umgebung einschließlich NumPy. Die Analyse prüft alle Messungen, Eingaben, Entscheidungen, Rückmeldungen, Verzweigungen und CSV-Dateien anhand der Archive. Dazu sind keine privaten Bildschirmaufnahmen und keine laufenden Gäste erforderlich.

```bash
module=action_effect.active_blender.debian_viewport.plane.recency_replay
python3 -B -m unittest "$module.test_replay"
python3 -B -m "$module.credit_audit"
python3 -B -m "$module.analysis" verify
```

Der [native Quellstand](https://github.com/SirGator/NERVA_Modell/tree/872848d4cad1e78fc43fef24c581ce8a3416c8da) liegt auf einem eigenen Entwicklungszweig. Die Messung verwendete daneben [NERVA 6080dca](https://github.com/SirGator/NERVA/tree/6080dca17177925178b4e64656757a212420207e). Für die native Wiederholung sei `NATIVE_RESEARCH` auf das Verzeichnis `research` dieses separaten Quellstands gesetzt. Der Verifikationslauf verlangt dieselbe Programmprüfsumme einschließlich Buildumgebung und schreibt ausschließlich in einen neuen Arbeitsordner. Die Analyse- und Messskripte werden weiterhin aus dem Verzeichnis dieses Berichts aufgerufen.

```bash
work=$(mktemp -d)
cargo build --offline --locked --release \
  --manifest-path "$NATIVE_RESEARCH/action_effect/affordance_native_opponent/Cargo.toml" \
  --target-dir "$work/target"
binary="$work/target/release/nerva-affordance-opponent"
signature=0e543e0aa51b33ad4fc73c004cf7218316ca954e7c736af67601761c01ff906c
python3 -B -m "$module.study" verify --binary "$binary" --sha256 "$signature" \
  --work "$work/verification" --jobs 4
```

[Das vollständige Archiv](results/observations.json.gz) umfasst 60 Sitzungen mit 768 Einübungen und 3.840 freien Gelegenheiten, darunter 768 externe Zufallswahlen. Eine vollständige zweite Ausführung in frisch gestarteten Hosts ergab einschließlich aller Quoren, Gewichtsänderungen und Kopien ein bytegleiches komprimiertes Archiv. Die SHA256-Prüfsumme lautet `308ce2f7591ddf5dc3932b7593444d3272f2a20ec42b32b8c768a97b791f247a`. [Einzelschritte](results/steps.csv.gz), [Sitzungen](results/sessions.csv) und [Viertel](results/quarters.csv) erlauben die getrennte Prüfung der Chronologie. Leere neuronale Felder im Zufallsarm kennzeichnen fehlende Messgrößen. Für einen abweichenden lokalen Build ermöglicht `study record` eine separate Messung mit eigener verifizierter Prüfsumme, neuem `--work` und zusätzlichem `--archive` außerhalb des Berichts.
