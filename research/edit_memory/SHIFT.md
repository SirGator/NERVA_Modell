# Wenn sich die Verlässlichkeit der Quelle ändert

Nach dem [Versuch mit einer Filterbank](FOLLOWUP.md) und vor
Erzeugung der folgenden Daten. Die Bank verlor ihren Vorteil auf
den beiden Folgen mit Übergang in der Mitte. Ist ein einmal
gewähltes Verhältnis zwischen Wechselrate und Störungen später
noch korrigierbar?

Die Idee einer zweiten Zeitskala folgt der Arbeit über
[Änderungen von Wechselraten](https://pmc.ncbi.nlm.nih.gov/articles/PMC2966286/).
Die Umverteilung von Gewicht ist verwandt mit
[Tracking the Best Expert](https://mlanthology.org/mlj/1998/herbster1998mlj-tracking/).
Hier soll die Verteilung der beiden Antworten beim Umlernen der
Verlässlichkeit **exakt erhalten** bleiben. Das ist eine eigene
kleine Übergangsregel für die vorhandenen zwanzig Hypothesen.

Vor jeder Meldung bleibt von jeder Masse der Anteil 1 − h an
seiner bisherigen Stelle. Der Anteil h geht gleichmäßig an alle
zwanzig Hypothesen für **dieselbe** Antwort. Anschließend erfolgt
der bisherige Schritt aus Zustandswechsel, Beobachtung und
Normierung. Hauptvariante h = 1/64. Vergleich mit h = 0, mit
vollständigem Verteilen auf beide Antworten zum selben Anteil
1/64, mit h = 1/16, mit h = 1 und mit sofortiger Übernahme.
Alle Bedingungen einschließlich der negativen Resultate werden
berichtet. Der Schaltung werden nur die Meldungen übergeben.

## Festgelegter Test

1 024 unabhängige binäre Speicher, bestätigter Zustand 0, dann
jeweils 256 Schritte. Jeweils dieselben Folgen für alle Ansätze.
Die wahre Antwort kippt mit Wahrscheinlichkeit p, die eingehende
Meldung ist unabhängig mit Wahrscheinlichkeit q vertauscht.
Vier Paare von Umgebungen (p, q).

| Fall | Erste Umgebung | Zweite Umgebung |
|---|---|---|
| Ähnliche Häufigkeit beobachteter Wechsel | 0,008 und 0,22 | 0,30 und 0,05 |
| Größere Unterschiede | 0,018 und 0,105 | 0,245 und 0,29 |
| Nur tatsächliche Wechselrate | 0,012 und 0,18 | 0,26 und 0,18 |
| Nur Fehlerrate | 0,075 und 0,025 | 0,075 und 0,33 |

Pro Fall wird die erste Umgebung mit einem fairen Münzwurf
bestimmt. Bei jedem weiteren Schritt wechselt die Umgebung mit
Wahrscheinlichkeit 1/48. Zusätzliche Kontrollen mit je einer
festen Umgebung über alle 256 Schritte. Startwert 9521, getrennte
Zufallsfolgen für alle zwölf Bedingungen. Keine Textauswahl in
diesem Versuch.

Hauptvergleich der Trefferquote nach Beobachtung über alle vier
veränderlichen Bedingungen zwischen h = 1/64 und h = 0.
95-Prozent-Intervall aus 2 000 gepaarten Ziehungen ganzer
Speicher mit Startwert 9522. Zweitgrößen sind die acht festen
Bedingungen, unmittelbare Treffer nach einem wirklichen Wechsel
der Antwort, Treffer bei unverändertem Ziel und in den ersten
acht Schritten nach einer Änderung der Umgebung. Unterschiede
zwischen Fehlerraten und Wechselraten werden dem Programm weder
als Signal noch über die Länge von Teilfolgen mitgeteilt.
