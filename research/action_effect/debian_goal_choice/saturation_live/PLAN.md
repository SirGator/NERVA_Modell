# LR-0090-I · Geschlossene Handlungswahl an der Sättigungsgrenze

## Frage und Geltungsbereich

Ein Gast zeigt 48 gleiche Zeichen in der Textzeile. Dieselbe Taste
wird quittiert und lässt das Bild unverändert. Die andere Taste
ändert es sichtbar. Wir prüfen, ob lokal veränderte motorische
Hemmung in beiden entgegengesetzten Situationen die Häufigkeit
sichtbarer Wirkungen erhöht. Dies ist ein äußerer Maßstab dieses
engen Versuchs. Keiner der Organismen erhält ein Zielzeichen,
einen Kontextnamen, ein Ergebnisbit, einen Fehler oder eine
Belohnung. Sichtbare Änderung ist kein allgemeiner Maßstab
zweckmäßigen Verhaltens.

Die [bekannten Bilder](../saturation/README.md) und die
[früher kalibrierte Schwelle](../saturation_detail/README.md)
sind vorgegeben. Neu sind die laufenden Gäste und Netzstarts.
Ein unabhängiger Transfer auf unbekannte Bilder ist hier nicht
geplant.

## Fester Ablauf

| Frischer Gast und Netzstart | Muster 1–16 | Muster 17–32 | Muster 33–48 |
| --- | --- | --- | --- |
| 94041 | a×48 | b×48 | a×48 |
| 94042 | b×48 | a×48 | b×48 |
| 94043 | a×48 | b×48 | a×48 |

Alle 48 Gelegenheiten pro Gast werden ab dem ersten Aufruf gewertet.
Der Zustand jedes nativen Modells läuft über beide Wechsel durch.
Der Plan zählt 80 Gelegenheiten mit a×48 und 64 mit b×48 je Arm.
Es gibt keine Wiederholung oder Ersetzung ungünstiger Starts.

Jeweils fünf fortgesetzte native Modelle und eine Zufallskontrolle
treten im selben Gast aus denselben Vorbildern an. Vier weitere
Prozesse messen den Einfluss identischer Erfahrungen.

- `local` erhält die lokale Regel und die eigene bestätigte Wirkung.
- `frozen` startet auf demselben Graphen mit abgeschalteter Plastizität.
- `copy_off` unterbricht die lokale motorische Kopie.
- `legacy` verwendet den bisherigen, hier unterschwelligen Rückweg.
- `late` prüft zeitlich verschobene Rückmeldung.
- `random` wählt physisch und unabhängig je Gelegenheit gleichverteilt
  aus A, B und Warten. Dieser Vergleich ist kein Aktivitätsmatching.

Die ersten fünf Modelle treffen jeweils eine eigene native Entscheidung
aus dem aktuellen tonischen Eingang. Jede der sechs Entscheidungen
wird in zuvor unabhängig permutierter Reihenfolge physisch umgesetzt.
Der jeweils bestätigte Motoranschluss und die frisch transduzierten
Wirkungsimpulse gehen nur in den zugehörigen nativen Zustand.
Die vier zusätzlichen Kontrollmodelle ohne eigene Ausführung nutzen
die gleichen Bedingungen wie die vier nativen Kontrollarme, erhalten
aber nach ihrer eigenen Entscheidung stets dieselbe Erfahrung wie
`local`. Diese Entscheidungen sind eine getrennte Diagnose. Gleiche
Erfahrung garantiert wegen der Eigendynamik keine identischen späteren
Motor-Spikes. Gleicher Start und gleiche Gelegenheit sind von
identischen neuronalen Vorschlägen zu unterscheiden.

Bei jedem neuen Abschnitt wird der Text mit genau 48 bestätigten
Tastendrücken hergestellt. Vor jeder Gelegenheit und vor jeder
physischen Ausführung muss das gemeinsame Vollbild stimmen. Jede
tatsächlich gesendete Taste wird unabhängig von ihrer Wirkung durch
einen Löschklick und das ursprüngliche Kontextzeichen rückgestellt.
Warten und eine reine Beobachtung ohne Aktuatoraufruf sind vor
jedem Abschnitt eigene Sensorprüfungen. Diese Versuchsaktionen
gelangen nicht als Erfahrungen in die Modelle.

Das native 8×8-Rezeptorfeld erhält das gesamte RGB-Bild. Die
tonische Eingabe vor der Entscheidung ist der Kontrast ×1 aus dem
erneuten Vorbild. Die phasische Eingabe verwendet die vorab
kalibrierte Differenz ×8. Die ursprüngliche Differenz wird parallel
aufgezeichnet. Das Kontrollmodell `legacy` erhält intern den stummen
Rückweg. Wirkungsinformationen werden erst nach dem tatsächlichen
Eingriff zugestellt.

## Entscheidung

Eine zählende sichtbare Wirkung verlangt einen tatsächlich bestätigten
Hardwareanschlag, das vorab passende geänderte Vollbild und die
Wiederherstellung des Vorbildes. Wirkungslos bedeutet eine quittierte
Taste mit unverändertem Bild. Warten bleibt ein eigener Ausgang.
Es gibt keine Auswertung nur unter tatsächlich ausgeführten Tasten.

1. In jedem der beiden Kontexte muss `local` über alle geplanten
   Gelegenheiten mindestens eine zusätzliche sichtbare Wirkung pro
   16 Gelegenheiten gegenüber **beiden** Vergleichen `frozen` und
   `random` erreichen. Das sind fünf zusätzliche Erfolge unter a×48
   und vier unter b×48.
2. In jedem Kontext muss die Zahl quittierter wirkungsloser Tasten
   gegenüber `frozen` sinken. Höchstens ein Viertel aller Gelegenheiten
   je Kontext darf bei `local` durch Warten verstreichen.
3. In mindestens zwei der drei Gäste muss die Gesamtzahl sichtbarer
   Wirkungen gegenüber beiden Vergleichen steigen. Dabei muss in
   diesen Gästen die zuvor wirksame Taste auch im wiedergekehrten
   ersten Kontext mindestens einmal erneut eine sichtbare Wirkung
   erzielen.
4. Technische Abweichungen, unterbrochene Läufe und fehlende
   Gelegenheiten bleiben in den geplanten Nennern. Eine unvollständige
   oder technisch fehlerhafte Primärreihe besteht das Kriterium nicht.

Wir berichten alle Arme nach Kontext, Abschnitt und Gast. Die 144
Gelegenheiten sind keine unabhängigen Wiederholungen. Die synchron
mitbeobachtenden Kontrollen und die folgenden Terminalproben sind
diagnostisch und verändern das Hauptkriterium nicht.

## Prüfung auf gleichem Endzustand

Nach der Lernphase erhält jeder native Prozess auf verworfenen Kopien
je ein Vorbild beider Kontexte in Muster und anschließend in Licht.
Vor dem Test im Lichthintergrund wird dieselbe zusätzliche Kachel
wie im archivierten Versuch betätigt. Die fünf unabhängigen nativen
Entscheidungen werden erneut physisch ausgeführt, ohne Rückmeldung
an den fortgesetzten Zustand. Alle vier Anfragen gehen pro Modell
von demselben Endzustand aus. Ein einzelner Entschluss erlaubt keine
zuverlässige Schätzung einer kontextabhängigen Strategie.
