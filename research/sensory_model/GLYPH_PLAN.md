# Überträgt sich die Bildmessung auf neue Buchstaben?

Die neun bisher verwendeten Zeichen wurden bereits für die Suche
nach Schaltungen und Schwellen betrachtet. Hier bleiben die
[Debian-Bilder](retinal_field.md) in der Kalibrierung. Die folgenden
Kontrollen legen wir vor dem Rastern der neuen Bilder fest.

## Kalibrierung

Auf den 35 Starts 31100 bis 31134 rotieren alle Gruppen von vier
geübten Zeichen aus i, m, c, x, h, r und y. Die Fragen bleiben w und g.
Wir messen alle fünf [Elektrodenanordnungen](spatial.py) mit einer
gemeinsamen unteren Motorschwelle 0,225 und einer oberen Schwelle
0,370. Die [Nachrechnung](retinal_thresholds.py) bestimmt auf den
gespeicherten Reizstärken für jede Anordnung die untere Schwelle
von 0,175 bis 0,325 in Schritten von 0,005. Die obere liegt immer
0,145 höher. Bei Gleichstand zählt die kleinere Schwelle.

Das Gütemaß gibt richtigen Bewegungen auf geübte Zeichen und
vollständigem Schweigen auf ungeübte Zeichen je die Hälfte des
Gewichts. Ein Gleichstand bei aktiven Motorzellen zählt als Fehler.
Die Auswertung erfolgt zuerst je Start, dann als Mittel über die
35 Gruppen. Für den Hauptvergleich wählen wir die beste der vier
räumlichen Anordnungen. Bei Gleichstand auf zwölf Nachkommastellen
gilt die Reihenfolge Einzelkarte, zwei breite, zwei schmale,
gemischte Karten. Die bisherige lokale Messung erhält dieselbe
Kalibrierung. Auf den neuen Bildern laufen sämtliche Netze mit
ihren festgelegten Schwellen vom ersten Lernschritt an.

## Unabhängige Bilder

Wir erzeugen Graustufenänderungen auf drei identischen Farbkanälen.
Die Schriftdateien liegen lokal vor. Die Versuchsreihe verwendet
keine Aufnahme eines laufenden Desktops. Über alle Netze bleiben
die tatsächlichen Raster identisch. Wir speichern nur die
Bildänderungen und technische Angaben zu ihrer Erzeugung.

| Verwendung | Schrift | Größe in Pixeln |
|---|---|---:|
| Übung | DejaVu Sans Mono | 17 |
| Übung | DejaVu Sans Mono | 19 |
| Übung | Liberation Mono | 17 |
| Prüfung einer neuen Größe | DejaVu Sans Mono | 23 |
| Prüfung einer neuen Familie | Hack | 19 |
| Prüfung eines fetten Schnitts | DejaVu Sans Mono Bold | 19 |

- Für die Starts 31200 bis 31234 verwenden wir a, d, k, l, o, t, v.
- Für die Starts 31240 bis 31274 verwenden wir b, e, n, p, q, s, z.
- In beiden Gruppen dienen u und f als Fragebilder. Für jede Gruppe
  werden alle 35 Möglichkeiten, vier von sieben Zeichen zu üben,
  je einmal in der angegebenen Reihenfolge geprüft.
- Jeder Start enthält beide Bedeutungen der Fragebilder. Er hat
  96 Übungen pro Bedeutung. Jede Übung zeigt ein einzelnes Zeichen.
  Die Bewegung hängt von Frage und Position ab. Die Prüfung umfasst
  alle geordneten Paare verschiedener Zeichen einschließlich
  leerer Positionen und beide Fragen. Drei neue Ansichten ergeben
  336 Entscheidungen pro Bedeutung. Dazu kommt eine Leerprobe.
- Die Messung erfolgt zunächst am ruhigen Feld. Die späteren
  Versuche mit Nachbarzellen und Störpixeln bleiben getrennt.
  Zwei identische Messungen verschiedener Vorlagen bleiben als
  Kollisionen im Test. Wir berichten Wiederholungen zwischen
  Übungsbildern und Prüfvorlagen gesondert.

## Bewertung

Wir berichten den Unterschied des Gütemaßes in Prozentpunkten
zwischen der vorab ausgewählten räumlichen Messung und der lokalen
Messung, getrennt für beide Gruppen. Ein praktisch relevanter
Vorteil verlangt mehr als fünf Prozentpunkte in **jeder** Gruppe.
Ein deutlicher Vorteil in einer Gruppe gleicht den Ausfall in der
anderen nicht aus. Außerdem prüfen wir, ob sich die beiden
Teilgrößen gegenläufig ändern, und vergleichen die Anteile
vollständiger Fälle und korrekter innerer Weiterleitungen.
Die übrigen drei räumlichen Anordnungen dienen der Fehleranalyse.

Die 35 Gruppen teilen sich die gleichen Buchstaben und Bilder.
Ihre Unterschiede beschreiben diese feste Auswahl. Sie lassen
keinen Rückschluss auf die Erfolgsrate bei beliebigen Schriften zu.
