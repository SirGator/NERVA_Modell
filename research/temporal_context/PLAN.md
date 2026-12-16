# LR-0090-F · Vorabplan für nativen Kontextabruf mit visuellen Zeitfolgen

Die kurze Reizbrücke E/F→D konnte die Unterschiede in
frühen Cortexspikes gelegentlich zum Abruf nutzen.
Hier prüfen wir, ob spätere Spikezeiten, die zeitliche
Lage der Cue und lokale Integration einen stabileren
Abruf ergeben. Bewertet werden die publizierten
[Rohantworten aus LR-0090-E](../representation_capacity/results/confirm/observations.json.gz).
Ausgewertet werden je Rasterbelegung die ersten zwei
Kontexte der räumlich bevorzugten Formen. Wir nutzen
Cortex-Arm E plastisch, F plastisch sowie den
bytegleichen eingefrorenen E/F-Arm. Die Rohantworten
auf Referenzbilder treiben die Exposition. Die
Abrufprüfung verwendet die separat erzeugten
Bildvarianten im Archiv.

## Paarung und kontrollierte Änderungen

Der D-Graph rekonstruiert aus demselben Generator
wie `link_learning.rs` je Netzstart 256 homogene
Zellen, 64 eingehende Kontakte pro Zelle und 1,5 ms
Verzögerung. Er kennt keine Ausgabeklassen und keine
Klassifikatorwerte. Pro Netz- und Reizpaar bleiben die
96 festen Zufallsports, dieselbe physische Cue und
dieselben physisch dargebotenen Zielgruppen konstant.
Die Auswertung erfolgt außerhalb des Graphen.

Die drei lokalen Einstellungen verändern getrennt
jeweils eine Zeitgröße.

| Einstellung | Membran-Zeitkonstante | Pair-STDP-Fenster |
| --- | ---: | ---: |
| `native` | 4 ms | 2,2 ms |
| `integration` | 12 ms | 2,2 ms |
| `association` | 4 ms | 6 ms |

Die STDP-Zeitkonstanten (3 ms) und alle übrigen
Parameter bleiben gleich. Ein größeres Fenster
verändert sowohl die zulässigen Paarabstände als auch
die native weiche Gewichtung nahe der früheren Grenze.
Dieselbe Einstellung gilt für alle Zellen eines Arms.
Alle drei Einstellungen werden gepaart mit aktivem
und eingefrorenem D ausgeführt. Ein Freeze umfasst
sämtliche synaptische Lernschritte.

Jede visuelle Antwort wird einmal als erstes 4-ms-Fenster
und einmal als 24-ms-Fenster über die vier visuellen
Frames wiedergegeben. Der feste Taktabschluss bei 24 ms
schließt spätere Spikes aus dem Nachlauf aus. Cue und
Ziel liegen bei 33.000 und 34.600 µs. Das Ende des
gewählten Fensters liegt entweder 250 oder 1.250 µs
vor der Cue. Die Pulse selbst behalten dabei Anzahl,
Adresse und relative Zeiten innerhalb des Ausschnitts.
Spätere Pulse verändern bei der Fenstervariation zugleich
die tatsächliche Dosis. Der native Simulator erhält
jeweils körperliche Eingangspulse mit gleicher Stärke.
Phase, Fenster und Zelltyp werden für Referenz- und
Probevariante gleich behandelt.

Jeder lernende und jeder eingefrorene Arm erlebt
zwölf Episoden pro Kontext in identischer Reihenfolge.
Nach einem leeren Intervall von zwölf 48-ms-Episoden
(576 ms Ruhe) läuft die Abrufprüfung auf isolierten
Kopien mit festgehaltenen Gewichten. Zusätzliche
Proben wiederholen genau denselben Kontext für
beide Ausgabeerwartungen, präsentieren den Kontext
allein, die gemeinsame Cue allein oder einen Leerreiz.
Das Paarergebnis verlangt beide richtigen Ausgaben.
Die Ausgabe zählt wie in LR-0090-D ab vier
rekrutierten Zellen mit mindestens zwei Zellen
Vorsprung vor der rivalisierenden Gruppe im
entsprechend verschobenen festen Abruffenster.

## Auswahl und zurückgehaltene Fälle

Die 12 Kombinationen werden mit den beiden schon im
frühen Anschluss untersuchten Quellstarts 90221–90222
und den vier Rasterbelegungen 90231–90234 untersucht.
Für die Auswahl zählt zuerst die in den F-plastischen
Antworten vollständige Konjunktion. Dazu müssen beide
Kontext-Cue-Kombinationen richtig gewählt werden
und alle isolierten oder leeren Proben uneindeutig
bleiben. Bei Gleichstand zählt die höhere Zahl
beidseitig richtiger Sitzungen. Bei weiterem Gleichstand
ist die feste Reihenfolge `native`, `integration`,
`association`, dann 4 vor 24 ms, 250 vor 1.250 µs
maßgeblich. Alle Auswahlresultate werden berichtet.

Erst nach der Speicherung der Auswahl werden dieselbe
Einstellung und die Referenz `native / 4 ms / 250 µs`
mit Quellstarts 90223–90224 und denselben Rasterfamilien
erneut geprüft. Die neuen Starts verwenden andere
D-Graphen und unabhängige Zufallsports.
Vier von acht richtigen Doppelabrufen, mindestens zwei
zusätzliche gegenüber D-Frozen und ein positives unteres
gepaartes 95-%-Intervall bilden das Transferkriterium
innerhalb dieses kleinen Tests. Die strengere
Konjunktion hat eine getrennte Schwelle von 4/8.
Beide Kriterien beziehen sich primär auf F-plastische
Rohantworten. Die übrigen Quellen und Kontextkopien
sind diagnostische Kontrollen.

Die Transferstrecke ist experimentelles Spike-Replay.
Die Ergebnisse messen die Nutzung von Kontext für zwei
physisch trainierte Folgereaktionen im D-Graphen.
Gewebeintegration auf einem gemeinsamen Graphen,
andere visuelle Aufnahmen, andere Verhaltensaufgaben
und geschlossenes Lernen in Debian bleiben getrennt
zu prüfen.
