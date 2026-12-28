# Neue Kontakte mit ergänzender Aktivität

**716 von 960 Bildern** werden mit vier verschiedenen Zuordnungen
jedes Mal richtig benannt. Bei gleichzeitiger Auswahl der stärksten
Kandidaten waren es 578. Die neue Regel verbessert die Punktzahl auf
18 von 20 neuen Graphen. Der Versuch benutzt 512 Verarbeitungszellen,
vier feste Ein- und vier feste Ausgabeneuronen und synthetische
8×8-Bilder. Alle Bilder bleiben im Speicher der Simulation.

## Was an einem Empfänger geschieht

Aus 64 Bild-Zeichen-Paaren erhält der Empfänger sein lokales Signal r.
Für jedes Paar ist es die Änderung der frischen Spike-Spur vom Bild
zum angebotenen Zeichen. Bei jedem möglichen Kontakt gehen nur seine
eigene Aktivität x beim Bild und dieses lokale Signal ein. Der
[erste Kontakt](local.md) wird wie bisher nach der stärksten positiven,
vorzeichenabhängigen Kovarianz gewählt. Dann schätzt die Zelle, welchen
Anteil der Änderung die ausgewählte Quelle u bereits erklären könnte.

    r ← r − (1/16) Cov(u,r) (u − Mittel(u)) / (Var(u) + 0,01)

Mit diesem Rest konkurrieren die übrigen Quellen. Das wird je Zelle
bis zur Obergrenze von 32 Kontakten wiederholt. Ein negativer Zusammenhang
kann einen hemmenden Kontakt begünstigen. Das Vorzeichen jeder Quelle
steht bereits fest. Die Regel schreibt weder die beteiligten Quellzellen
noch die Zahl hemmender Kontakte vor. Beim Test wirken die tatsächlichen
Synapsen. Die vorläufige lineare Schätzung erzeugt keinen Strom.
[Mathematischer Zusammenhang](https://github.com/SirGator/NERVA_Math/blob/9759804/src/NERVA/Development/LocalResidual.lean).

Die Kontakte werden auf einmal eingebaut. Wie in der Referenz bleibt
die [Anpassung bestehender Kontakte](retention.md) aktiv. Die
[anschließende Übung](refinement.md) umfasst 256 weitere Paare.
Das Zeichen stimuliert beim Lernen die zugeordnete Eingabezelle.
Dies ist beaufsichtigte Assoziation durch Paarung. Der Lernregel sind
Bildklasse, Erfolgswert und richtige Ausgabeneuronen unbekannt.

## Auswahl und Prüfung

Das [Protokoll](refinement-residual-protocol.md) sieht eine Auswahl
unter 14 Einstellungen auf zehn Entwicklungsgraphen vor. Dort lösen
beim Abzug an allen acht Portzellen mit 1/16 insgesamt 394 von 480
Bildern alle vier Zuordnungen, mit 1/32 sind es 390 und mit 1 nur 45.
Im letzten Fall gibt es 12,11 neue hemmende Kontakte je Ausgang
und bei 1.187 von 1.920 Benennungen bleibt das Ziel still. Eine stärkere
Korrektur kann die nötige Erregung beeinträchtigen.

Für die Prüfung nutzen wir die Graphen 15521 bis 15540 und drehen die
Reihenfolge der Bilder um. Jedes Bild hat eine im Training unbekannte
Kombination aus Helligkeit und maskierten Pixeln. Eine Ausgabe zählt,
wenn der passende Ausgang einen neuen Spike abgibt und seine
Spike-Spur eindeutig gewinnt. Punkte sind vollständig gelöste Bilder
abzüglich der Bilder, die unter keiner der vier Zuordnungen gelingen.

| Variante | Punkte | Vollständig / 960 | Einzeln / 3.840 | Stumme Ziele | Zusätzliche aktive Ausgänge |
|---|---:|---:|---:|---:|---:|
| Ergänzende Auswahl | 715 | 716 | 3.531 | 248 | 101 |
| Bisherige Auswahl | 576 | 578 | 3.352 | 243 | 366 |
| Abzug zeitlich verschoben | 565 | 579 | 3.251 | 281 | 453 |
| Zufällige Quellen gleicher Polarität | −208 | 35 | 1.312 | 2.500 | 83 |
| Ohne neue Kontakte | −960 | 0 | 0 | 3.840 | 0 |
| Unabhängige Benennung | −935 | 0 | 26 | 3.814 | 86 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 653 | 654 | 3.446 | 219 | 266 |

Die Punktdifferenzen erreichen die vorgegebenen Schwellen gegenüber
der Referenz (+139, 18 Graphen), der Verschiebung (+150, 19) und
der Sperre der neuen hemmenden Kontakte (+62, 14). Auch das
Qualitätskriterium von mindestens 672 vollständigen Bildern und
mindestens 240 Vorsprung zu den drei einfachen Alternativen ist erfüllt.
Die Zuordnungen und Bilder eines Graphen sind voneinander abhängig.

## Wo die Verbesserung liegt

Durchschnittlich 204,31 der 256 neuen Kontakte stimmen mit der
Referenz überein. Je Ausgang steigen die Zahl neuer hemmender Kontakte
von 2,26 auf 4,04 und die Summe ihrer Beträge von 0,0749 auf 0,1601.
Beim dunkleren Testreiz steigt die Zahl vollständig gelöster Bilder
von 277 auf 329 von 480, beim helleren von 301 auf 387. Vor allem
feuern weniger konkurrierende Ausgänge.

Die zeitlich verschobene Kontrolle berechnet dieselbe Art Schätzung
und wendet sie zyklisch um ein Beispiel versetzt an. Spätere
Schätzungen hängen von der veränderten Kontaktwahl ab. Die Sperre
betrifft alle neuen Kontakte der jeweiligen Polarität, auch an den
Eingängen. Ob die genaue Wahl der hemmenden Quellen über ihre
Anzahl und Stärke hinaus entscheidend ist, erfordert ein gesondertes
Experiment. Die [frühere Ersetzung von Quellen](refinement-sources.md)
bezog sich auf die bisherige Auswahl.

## Reproduktion

[Ausgabespuren, Kontaktreihenfolgen, Endgewichte und Prozessmessungen](refinement_residual).
Bei λ = 0 muss jede Wahl der bisherigen Liste entsprechen. Der Prüfer
kontrolliert auch den ersten Kontakt, die Gewichtsbudgets und die
Identität der Netze vor den Sperren. Laufzeiten aller Prozesse zusammen
506,73 s für die Auswahl und 434,24 s für die Prüfung, maximal 18.368
bzw. 43.304 KiB RSS je Prozess. Der Versuch hält ein Lernfenster aus
64 Paaren vor. Diese Messung prüft keine Skalierung auf große Netze.

~~~sh
python3 -B research/token_ports/refinement_residual.py
python3 -B research/token_ports/refinement_residual.py --run /tmp/new-residual --jobs 4
~~~
