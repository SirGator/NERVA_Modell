# Welche Bildeigenschaften und Pausen helfen der Assoziation?

Bisher fehlte auf jedem Lernbild immer die erste oder die zweite
Querlinie einer hellen Hälfte. Damit enthält das Bild einen zusätzlichen
Hinweis auf seine Orientierung, der bei einer anderen Lücke entfallen
kann. Außerdem können neuronale Zustände vom zuletzt präsentierten
Zeichen bis zur nächsten Stichprobe nachwirken. Wir trennen diese
beiden möglichen Einflüsse vor Änderungen an der lokalen Lernregel.

## Lernreize

Wir kreuzen vier Bildfolgen mit einer Zusatzpause von 0, 50 oder
200 ms Schwarzbild zwischen zwei Lernpaaren. Nach dem letzten Zeichen
folgt direkt der unveränderte Testablauf. Es gibt keinen Reset.
Die visuelle Phase jedes Lernpaars bleibt 48 ms lang, die anschließende
Zeichenphase 50 ms. Pro Klasse kommen vier Lernbilder in derselben
Folge viermal vor. Die Position im Viererzyklus bezeichnen wir mit
i von 0 bis 3. Die Helligkeiten sind abwechselnd 210 und 255.

| Bildfolge | Darstellung der hellen Hälfte |
|---|---|
| line | Ursprüngliche Lücke an Linie 0 für die ersten beiden und Linie 1 für die letzten beiden Bilder |
| scatter | Je ein Pixel pro Längsstreifen j von 0 bis 3 fehlt bei (i + 2j) modulo 8 |
| full | Alle 32 Pixel leuchten |
| dim | Alle 32 Pixel leuchten mit 184 oder 223, sodass die Summe der Helligkeiten ungefähr derjenigen bei 28 Pixeln entspricht |

Die Pause verändert die Simulationszeit und den Hintergrundverlauf.
Die Zahl der Zeichenimpulse und der beobachteten Paare bleibt gleich.
Gleiche Pixelhelligkeitssummen garantieren keine gleichen Spikezahlen.
Alle Bilder beim Test stammen unverändert aus dem
[Vier-Zeichen-Versuch](four-protocol.md). Sie enthalten Querlinienlücken
an neuen Stellen und andere Helligkeiten.

## Kontrolle und Auswahl

Wir übernehmen die 32 Kontakte pro Empfänger mit Gewicht 0,046875 und
Radius 1. Für diesen Eingriff verwenden wir durchgehend den tatsächlichen
Zustand am Ende jedes 50-ms-Testbilds nach 50 ms Schwarzbild.
Wir prüfen alle vier Verschiebungen der Portbelegung einschließlich
der drei Kontrollen. Für jedes Bild zählen die strikt führende
Ausgangszelle und mindestens ein neuer Spike dieser Zelle.

Auf den zehn bisherigen Entwicklungsgraphen 15071 bis 15080 entscheiden
die meisten vollständigen Vierertreffer abzüglich der vollständigen
Fehler, danach mehr richtige Einzelentscheidungen, die kürzere Pause
und die Tabellenreihenfolge. Die bisherige Reihenfolge line ohne
Zusatzpause geht unverändert aus dem [Stärkeversuch](strength) ein.
Auf den 20 neuen Graphen 15161 bis 15180 mit umgekehrter Reizfolge
prüfen wir den Gewinner, die Referenz und die beiden Einzeländerungen,
soweit sie verschieden sind.

Für eine Verbesserung gegenüber der Referenz fordern wir 96 zusätzliche
Punkte bei 960 Bildern, bessere Punktzahl auf mindestens 15 der 20
Graphen und insgesamt mehr richtige Einzelentscheidungen. Die absolute
Qualitätsschwelle bleibt bei mindestens 70 % vollständigen Vierertreffern
und 25 Prozentpunkten Abstand zu allen Kontrollen. Lernzeit, Kontakte,
Fehlerverteilung, Prozesszeit und Speicher werden mitberichtet.
