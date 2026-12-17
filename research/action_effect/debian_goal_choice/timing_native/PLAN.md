# LR-0090-I · Inverse Aktionswahl aus gleich dosierten Debian-Zeitreizen

## Vorabplan

Der Versuch verbindet die feste [native Zeitbank](../../debian_timing/PLAN.md)
mit der verzögerten lokalen Erwerbsregel des [nativen Zielhosts](../native/PLAN.md).
Die Originalarchive liefern gleich dosierte A- und B-Effekte aus real
quittierten Debian-Tastendrücken. Jede Eingangsfolge enthält drei Rezeptorimpulse. Ihre Anzahl je Adresse und Vorzeichen ist für A und B gleich.
Ihre exakten Zeiten unterscheiden sich. Warten liefert keine Impulse.
Die Verarbeitung erhält vollständige unveränderte `difference_8`-Raster.

Vier neue Netzstarts 93531–93534 erwerben je 32 Blöcke mit A, B und Warten
unter identischer gekoppelter Zufallsreihenfolge. Die physisch gemessenen
Erwerbsfolgen stammen aus `color/acquire/a` und `shape/acquire/a`.
Der unveränderte Test verwendet `pattern/transfer/baa` und
`light/transfer/ababa`. Diese sichtbaren Zustände stammen aus neuen
physischen Aufnahmen. Ihre differentiellen Rezeptorraster entsprechen den
beiden ursprünglichen Erwerbsrastern. Die Zahl der Netzstarts darf daher nicht
mit acht voneinander unabhängigen Pulsfamilien gleichgesetzt werden.

Die fest vorgegebene Verzögerungsbank kennt 64 gleichartige Kacheln mit
je 6 gleichpoligen Farbpaaren und 21 Lag-Slots von −160 bis +160 µs im
Abstand von 16 µs. Sie verwendet weiterhin 0,65 synaptische Gewichtseinheiten
pro Kontakt, 12 µs Integration und die richtungsbalancierten Laufzeiten
`320 + max(0, ±Lag)`. Eine aktive Koinzidenzzelle erreicht alle 16 Planmotorzellen
über je zwei parallele plastische Kontakte mit 200 und 400 µs Laufzeit. Die
beiden leicht versetzten Ankünfte erlauben bei einer einzelnen aktiven
Zeitmerkmalszelle supraschwellige Aktivierung mit der bisherigen
Gewichtsobergrenze von 0,75 pro Kontakt. Das gepaarte STDP übernimmt
Aufwertung 0,055, Abwertung 0,022, Zeitkonstanten von 5 ms und Paarfenster
von 8 ms vom ursprünglichen inversen Host. Die native Erregung des
quittierten Motorports bei 22 ms trifft über eine markenunabhängige
Aktionsspur 9,5 ms später an der jeweiligen Planmotorzelle ein.
Sensorisches Feedback beginnt bei 25 ms. Der vollständige Graph umfasst
8.480 Zellen und 274.192 Kontakte. Keine Zielzuordnung oder Motorgruppe
wird für die synaptischen Regeln verwendet.

| Arm | Sensorische Reizfolge | Intervention |
| --- | --- | --- |
| Chronologisch | A/B/Warten mit tatsächlich zugehörigen Pulsfolgen | Lokales Lernen und Zeitbank |
| Eingefroren | Gleiche Reizfolge | Gewichte eingefroren |
| Spur aus | Gleiche Reizfolge | Motor-zu-Plan-Kontakte auf null |
| Gemischt | A/B bei genau der Hälfte der Blöcke pro Szene vertauscht | Gleiche Häufigkeiten, Dosis und Motorreihenfolge |
| Vertauscht | A/B in allen Blöcken vertauscht | Test der inversen Beziehung bei gleichem Budget |
| Gleiche Laufzeiten | Gleiche Reizfolge | Alle Slots haben an beiden Zuleitungen 320 µs |

Alle Zielproben sind eingefrorene Forks ohne externen Motorinput. Eine
visuelle Zielprobe kann nur über Rezeptor-, Merkmals- und Planmotoraktivität
zur Wahl beitragen. Mindestens sechs verschiedene von acht Planmotorzellen
einer Gruppe müssen ausschließlich deren Quorum erfüllen. Warten muss
ohne Planmotoraktivität bleiben. Der externe Versuch betrachtet den Abruf
als vollständig, wenn beide Tastenziele die jeweils passende Wahl liefern,
das Quorum vor 31.500 µs liegt und die zugehörige Warteprobe stumm bleibt.
Der Zeitpunkt 31.500 µs entspricht der bei Erwerb auftretenden Aktionsspur,
die im Probe-Fork vollständig fehlt. Primär gelten mindestens 6/8 vollständige
gepaarte Abrufe nach chronologischem Erwerb und mindestens 6/8 in genau
umgekehrter Zuordnung nach vertauschtem Erwerb. Bei eingefrorenem Lernen,
deaktivierter Spur, gemischter Zuordnung, gleichen Laufzeiten, vor Erwerb oder
für die unvertauschte Auswertung nach vertauschtem Erwerb ist je höchstens 1/8
vollständiges Tripel zulässig. Keine Lernänderung während einer Probe ist
zulässig. Quoren werden unabhängig aus den archivierten neuronalen Spikes
rekonstruiert.

Sekundär werden die schon vorab festgelegten Zeit- und Raumvarianten aus
dem Vorwärtsversuch als synthetische Sensorinterventionen geprüft. Dieser
Versuch verwendet archivierte physische Effekte, eine native rückwärtige
Zuordnung und keinen Online-Aktuator. Eine frische Debian-VM mit tatsächlicher
Ausführung der neuronalen Wahl wird gesondert geprüft.
