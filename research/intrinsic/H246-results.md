# H246 · Gleiche Anzahlen, andere Nachbarschaften

[Plan](H246.md) · [Berechnung](https://github.com/SirGator/NERVA_Modell/blob/ecef86d6ab8d4ef54e4d50993890664f04ad4fe4/research/intrinsic/field_order.py) · [Tests](test_field_order.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/4013256f6d6fae5449d2822f0accd1481042ced5/research/validation/CheckFieldOrder.lean)

**Selbst die exakte Anzahl jedes einzelnen 8 × 8 Musters
ist für diese beiden Anweisungen gleich.** Der Vergleich
von zwei Feldern im Abstand von 128 Pixeln erhält dagegen
einen deutlichen Bildunterschied. Das lässt sich an beiden
Terminalinhalten aus [H237](H237-results.md) nachweisen.

| Aufgabe | Tatsächlicher Wortlaut in Aufgabe.txt | Erwartet bei Liste |
|---|---|---|
| 38 | Type the **first** letter of the **last** folder name. | v |
| 40 | Type the **last** letter of the **first** folder name. | p |

## Gleiche Wörter in anderer Reihenfolge

In den beiden Paaren ändern sich jeweils 5 238 Graupixel
und 12 627 der 1 009 489 überlappenden binären Felder am
selben Ort. Pro Bild ergibt sich eine andere räumliche
Anordnung genau derselben Muster. Nach eigener Ausgabe der
Liste sind es 22 218 verschiedene Muster, nach der Pfadausgabe
20 097. Bei der Gegenprobe mit zwei „first“ in Aufgabe 34
und nur einem in 40 ändern sich dagegen jeweils 1 353
Einzelhäufigkeiten.

Wir zählen sämtliche Feldpaare einer Bildzeile in einem
festen Abstand. Bei gerichteten Paaren behalten wir die
Reihenfolge der Werte von links nach rechts. Bei ungerichteten
Paaren ordnen wir die beiden Werte nach Größe. Die Tabelle
zeigt für 38 gegen 40 die Zahl verschiedener Paararten, deren
Häufigkeit sich ändert. Eine Paarart kann auch nur in einem
der beiden Bilder vorhanden sein.

| Abstand in Pixeln | Gerichtet | Ungerichtet | Nur in 38, gerichtet | Nur in 40, gerichtet |
|---:|---:|---:|---:|---:|
| 1, 2, 4, 8, 16, 32 | je 0 | je 0 | je 0 | je 0 |
| 64 | 4 | 4 | 1 | 0 |
| 128 | 5 041 | 4 714 | 1 985 | 1 785 |

Die Differenzen stimmen über beide Terminalinhalte für jede
einzelne Paarart samt Vorzeichen und Betrag überein. Bereits
ungerichtete Paare trennen die Fragen bei Abstand 128. Daraus
lässt sich keine erlernte Leserichtung ableiten. Die geprüften
Abstände sind eine Auswahl. Der erste trennende Abstand unter
allen ganzen Zahlen wurde hier nicht gesucht.

## Was schon im Netz unterscheidbar war

In [H237](H237-results.md) liefen beide Durchgänge je Paar
bis einschließlich Schritt 8 sensorisch, motorisch und in
allen gemessenen Netzantworten identisch. Bei der ersten
Ansicht der Frage in Schritt 9 unterscheiden sich die
Kernsignaturen bereits im ersten von 32 Zeitabschnitten
und die Motorimpulse im selben Schritt.

- Nach der Liste erzeugten beide Fragen die acht eigenen
  Tasten hjgveygf. In keinem dieser acht Schritte änderte
  sich zwischen den Fragen die Weiterleitung oder Hemmung.
- Nach dem Pfad begann die erste Antwort mit h und die
  zweite mit c. Ab dieser Wahl unterscheidet sich die eigene
  Vorgeschichte. Die Liste war hier nicht zu sehen.

Keine der Antworten war richtig. Die Gleichheit der
Häufigkeiten setzt jedem Ausleseverfahren eine Grenze,
das nur diese Anzahlen kennt. Im gesamten Netzwerk sind
Unterschiede messbar. Die Zahl der Neuronen allein erklärt
das Ergebnis nicht.

## Kontrolle der Lage

Eine Verschiebung der Aufgabenzeile um 22 Pixel nach
rechts ändert in der ersten Frage 27 439 Felder am selben
Ort und 31 Einzelhäufigkeiten. Bereits bei x = 4 beginnt
Schrift. Dadurch kommen in den neuen linken 22 Feldspalten
30 nichtleere Teilfelder hinzu. Der Vergleich der beiden
Fragen bleibt dennoch für alle Abstände exakt erhalten.

Das entspricht dem Lean-Satz `bildrandwechsel`. Im Bereich
der verschobenen Feldzeilen 73 bis 134 stimmen nach Entfernen
des rechten Streifens die verbleibenden 1 251 Feldspalten mit
den neuen Spalten ab 22 exakt überein. Unterschiede zwischen
den Fragen innerhalb dieses Bereichs liegen nur in den
Spalten 197 bis 683. Damit stimmen die ersten und letzten
128 Feldspalten der beiden verbleibenden Bereiche überein.
Der entfernte Streifen ist für beide Fragen gleich, der
hinzugefügte ebenfalls. Die zwei Streifen dürfen sich
voneinander unterscheiden. Außerhalb dieser Zeilen bleibt
das Feld unverändert.

## Reproduktion

Der Nachlauf verwendet die geprüften H237-Sensoren an den
Positionen 77 und 111 sowie 213 und 247, für die Gegenprobe
auch 9 und 145. Das Labor hat weder einen erneuten Gastlauf
noch eine Antwortwahl aus Paaren ausgeführt.
[H247](H247.md) prüft den Nutzen der Merkmale für einen
bereits vorhandenen Lernmechanismus.

```sh
python -B -m unittest intrinsic.test_field_order
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.field_order "$INTR"
```

SHA-256 der lokalen Auswertung
`0583bc679cdf3ade8201acc116586dfb0db5a948372dba98c8ed6b83f69e7292`.
