# Können zwei Bildfelder voneinander profitieren?

Die [offene Suche](dual_pilot.py) hat auf sieben der 35
Zeichengruppen der Debian-Aufnahmen verschiedene Wege zu den
Motorzellen verglichen. Wir wählen die Variante, bei der zuerst
die lokale Messung die niedrigere und die gemischte Messung
die höhere Schwelle eines Nachbarpaars erreicht. Die untere
Schwelle bleibt bei 0,260, die obere bei 0,405. Damit entspricht
sie der [eingestellten gemischten Messung](retinal_calibrated.md).

## Unveränderte Auswahl, getrennte Bewegungszellen

Alle Bedingungen nutzen zwei Felder mit jeweils 128
Eingängen und denselben gelernten Kontakten zur zeitlichen
Auswahl und zur Vorhersage. Für jede der vier Bewegungen
gibt es acht Motorzellen mit ansteigenden Schwellen.
Eine Zelle erhält ihre 128 lernenden Kontakte vollständig
von einem der beiden Felder. Jedes Feld erreicht so
16 Motorzellen. Es bleiben 4.096 lernende Kontakte zur
Motorik. Alle Varianten besitzen 1.187 Zellen, 24.768
Kontakte und identische Übungspläne.

| Bedingung | Erstes Feld an der Auswahl | Zellen 1, 3, 5 und 7 | Zellen 2, 4, 6 und 8 |
|---|---|---|---|
| Doppelte Messung | Gemischt | Gemischt | Gemischt |
| Gewählte Aufteilung | Gemischt | Lokal | Gemischt |
| Umgekehrte Aufteilung | Gemischt | Gemischt | Lokal |

Die erste Bedingung muss die ursprüngliche einzelne Messung
genau reproduzieren. Die dritte prüft die Rolle der unterschiedlichen
Schwellen bei sonst identischen Eingangsbildern. Die zweite
Messung löst bei keiner Bedingung die zeitliche Auswahl aus.

## Welche Zeichen zählen?

- Von den Starts 31100 bis 31134 der Debian-Aufnahmen entfallen
  die sieben Starts 31100, 31106, 31111, 31117, 31123, 31129 und
  31134 der Suche. Wir prüfen die übrigen 28.
- Bei den neuen [Buchstaben](GLYPH_PLAN.md) zählen die beiden
  vollständigen Reihen von jeweils 35 Gruppen. Die Messwerte
  der Einzelfelder sind bereits bekannt. Ein Beispiel für eine
  problematische Vorlage ist das fette k in der ersten Gruppe.
  Die Ergebnisse der Aufteilung stehen noch aus.

Die Bewertung bleibt das arithmetische Mittel aus richtiger
Bewegung bei geübtem Ziel und Stille bei ungeübtem Ziel.
Für einen durchgängigen Vorteil muss die gewählte Aufteilung
dieses Mittel in **jeder** der drei Reihen um mindestens einen
Prozentpunkt steigern. Zusätzlich berichten wir beide Teilgrößen,
die Zahl vollständig gelöster Fälle, leere Positionen und die
innere Auswahl. Gute Ergebnisse auf den bekannten Bildern allein
reichen für die Übernahme als Voreinstellung nicht aus.

Alle Starts und Schwellen sind fest. Die drei Reihen teilen sich
innerhalb jeder Gruppe die Zeichen. Die Zahlen beschreiben diese
Auswahl. Eine erneute Optimierung an den Prüfergebnissen wäre
eine neue offene Suche.
