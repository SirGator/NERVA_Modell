# LR-0090-G · Vorabplan für lokale Koinzidenz und kontextabhängigen Abruf

Die Cortex-Laufzeitdiagnose erreichte bei physischen
Teilorten strikte Zuordnungen anhand zeitlicher
Spikeverläufe. Der [bisherige Anschluss](../subsite_context/README.md)
konnte dieselben Unterschiede im dichten D-Graphen
selten für einzelne Ausgaben und in keinem Paar
für beide erlernten Folgen nutzen. Die neue Studie
prüft eine architektonisch vorgegebene, lokal arbeitende
Koinzidenzschicht mit physischer Cue-Grenze.

## Gewebe und lokale Regeln

96 erregende Eingangsports übertragen die ersten
4 ms der Cortexspikes mit fester zufälliger
Portzuordnung. Darauf folgen 120 Relaiszellen mit
je 16 zufällig aus den 96 Ports ausgewählten
Kontakten. Ein Kontakt allein bleibt unter der
Relais-Schwelle. Kurze Membranzeitkonstanten von
120 oder 360 µs bevorzugen zeitlich nahe Ankünfte.
Verglichen werden 900 µs einheitliche Laufzeit
und 16 gleichmäßig verteilte Laufzeiten von
300 bis 1.500 µs. Die Laufzeitzuordnung folgt
der zufälligen Kontaktposition, bleibt über alle
Reize fest und verwendet keine Zuordnungsdaten.
Der Mittelwert bleibt pro Zelle exakt 900 µs.

Die Relaiszellen haben jeweils physische Kontakte
zu 32 erregenden Ausgangszellen. Nur dieses
Teilnetz verwendet lokale Pair-STDP. Die native
Eingangskonkurrenz erhält je Ausgangszelle eine
gesamte gewichtete Kontaktmasse von 0,95.
Alle Kontakte können anfangs dieselbe Stärke haben.
Acht zusätzliche Cue-Zellen wirken auf alle
32 Ausgänge mit festen Kontakten der Gesamtmasse
0,60. Die Ausgabeschwelle ist 1,0. Die Cue
fällt zeitlich mit ankommenden Relaisfolgen
zusammen. Relaisrefraktärzeit 6 ms begrenzt
bei diesem Ausschnitt die Antwort je Zelle auf
einen Spike pro Probe. Bei isolierter Cue oder
isoliertem Kontext bleibt die jeweils zählbare
Anregung unterhalb der Ausgabeschwelle. Die
Kopplung von Kontext und richtigem Ausgang
entsteht nur aus lokalen Gewichtsschritten.

Alle Arme umfassen 256 Zellen und exakt 6.016
aktive Kontakte. Die Studie vergleicht eigene
gleich budgetierte Arme. Der frühere dichte
D-Graph hatte 16.384 Kontakte und dient dem
historischen Bezug. Die Parameter werden als
Zeithypothesen geprüft. Lern- und Prüfungserfolg
ändern keine Gewebeparameter.

## Reize, Auswahl und Bestätigung

Aus [LR-0090-F](../cortex_timing/results/confirm/observations.json.gz)
stammen die zwei ersten Szenen der vier
Reizbelegungen 90341–90344. Verwendet werden
die initialen Cortexgewichte, ohne und mit
Laufzeitversatz der Suborte. Pro Netz- und Reizpaar
bleiben die physische Portzuordnung, Cue,
Reihenfolge der Darbietung und Ausgabepopulationen
über alle Arme gleich. Die 32 Ausgänge werden
für die extern dargebotenen sensorischen Folgen
zufällig in zwei 16er-Gruppen unterteilt. Der
Graphgenerator erfährt diese Zuordnung nicht.

Die erste Serie mit Cortexstarts 90331–90332
prüft alle vier Varianten, jede mit lernendem
und eingefrorenem D. Der Originalspikausschnitt
endet 250 µs vor der Cue bei 33 ms. Jede Folge wird
16-mal pro Kontext physisch dargeboten, 1,60 ms
nach der Cue. Danach folgen 576 ms Ruhe. Auf
geforkten Zuständen verwendet die Auslese nur
neue visuelle Probevarianten und die Cue. Bei
der Auslese sind alle Gewichte fest. Eine
Kontrolle spielt die exakt gleiche Cortexspur
für beide erwarteten Folgen zurück. Je Kontext
werden außerdem Kontext allein, Cue allein und
Leerreize separat geprüft.

Aus der ersten Serie bestimmt allein die Anzahl
beidseitig richtiger Konjunktionen bei Cortexspuren
mit Subortverzögerungen die Wahl der Relaisregel.
Bei Gleichstand zählt die Zahl beidseitig
richtiger Antworten, danach die feste Reihenfolge
120 vor 360 µs und einheitlich vor gestaffelt.
In der Bestätigung werden alle vier Regeln auf
den vier separaten Cortexstarts 90333–90336 für
gepaarte Faktorenkontraste geprüft. Der primäre
Erfolg zählt ausschließlich die vorher gewählte
Regel. Die neuen Starts verwenden unabhängige
Relais-Graphen und Portzuordnungen. Die vier
visuellen Belegungen stammen aus derselben
Archivserie.

Beide Folgen müssen innerhalb desselben Paars
richtig sein, jeweils mindestens vier aktive
Zellen und ein Vorsprung von zwei vor der
anderen Population im ursprünglichen relativen
D-Antwortfenster. Für die strengere Konjunktion
ist zusätzlich Enthaltung in allen isolierten
und leeren Proben erforderlich. Die vorab
gesetzte primäre Schwelle liegt bei 8/16
Konjunktionen, bei mindestens vier mehr
als D-Frozen und positiver unterer Grenze
des gepaarten 95-%-Intervalls. Für die
Zuordnung zum Laufzeitmechanismus ist der
direkte flach-gestaffelte Vergleich bei
identischem Relais-Zeitmaß separat entscheidend.
Mit derselben Regel werden Baseline-Cortex
und Cortex mit Subortlaufzeiten verglichen.
Die Messung ist ein sensorisches Replay und
führt keine motorische Aktion im Debian-Gast aus.
