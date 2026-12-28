# Generalisierung durch wechselnde Bildreize

In der [Übungsstudie](refinement-consolidation.md) treten besonders
bei dunkleren Bildern ausbleibende Antworten auf. Jetzt bleiben alle
Verbindungen und Mechanismen wie bei der sofortigen Bildung. Wir
verändern nur die danach präsentierten Bilder, bei gleicher Anzahl
von Beobachtungen und derselben Reihenfolge der Klassen und Symbole.

## Reize

Die 64 Paare für die erste Bildung bleiben identisch. Im Anschluss
folgen 32 Übungszyklen zu je 16 Paaren. Messung auf Kopien nach
16 und 32 Zyklen. Vier Lichtverteilungen und zwei Arten der Maskierung.

* Bisher 210 und 255.
* Niedrigere Mitte bei gleicher Spannweite mit 185 und 230.
* Enge Verteilung mit derselben niedrigeren Mitte, 205 und 210.
* Breite Verteilung mit dieser Mitte, 160 und 255.

Jedes Klassenbild hat 28 helle und 36 dunkle Pixel. Die zwei
Lichtstärken wechseln bei den vier Präsentationen je Klasse im Zyklus.
Die bisherige Maske lässt pro Streifen j von 0 bis 3 die Position
(Besuch + 2j) modulo 8 aus. Bei wechselnden Masken nehmen wir
(Besuch + Zyklus + r·j) modulo 8, mit r = 2 für acht Zyklen und
r = 6 für die nächsten acht. Besuch und Zyklus beginnen bei null.
Die Trainingsmasken verlieren immer vier verschiedene Positionen.
Der Test behält die beiden neuen Lichtstärken 190 und 235 und die
durchgehenden fehlenden Linien. Die Zahl der verfügbaren Beispiele
ist unter Variation größer. Die Zahl der präsentierten Reize ist gleich.

## Prüfung auf 15441 bis 15460

Hauptbedingung breite Verteilung und wechselnde Masken nach 32
Zyklen, Referenz bisherige Reize zur gleichen Zeit. Erneut zufällige
Quellwahl mit gleichen Vorzeichen, keine neuen Kontakte, unabhängige
Benennung und beide Sperren der neu entstandenen Kontakte. Für die
unabhängige Benennung müssen alle geübten Bild-Symbol-Kombinationen
gleich häufig sein. Die 16 verschiedenen Maskenzyklen kommen zweimal
vor. Die vier möglichen Verschiebungen werden über die Wiederholungen
identischer Bilder gleich verteilt. Als Hauptziel gelten wieder
672 von 960 Bildern in allen vier Benennungen, 240 mehr als die drei
Kontrollen, 96 Punkte zusätzlich zur Referenz, 14 gewonnene Graphen und
keine Einbuße richtiger Einzelantworten. Den isolierten Vorteil breiter
gegenüber enger Verteilung bei wechselnden Masken und den Vorteil
wechselnder gegenüber gleicher Maske bei breiter Verteilung beurteilen
wir jeweils ab 48 Punkten und 14 Siegen. Keine nachträgliche Auswahl
der günstigsten Helligkeit.
