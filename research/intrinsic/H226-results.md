# H226 · Getrennte Spuren je Ort erhalten die Muster im neuen Text

[Plan](H226.md) · [Nachrechnung](located_trace.py) · [Tests](test_located_trace.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/ec431e03980325ea19bc371fa6641eea6484e78a/research/validation/CheckLocatedTrace.lean)

**Bei allen 16 Aufgabenwechseln stimmten sämtliche 1 009 489
Feldwerte mit der tatsächlich zurückgesetzten Ansicht überein.**
Auch die daraus berechneten Vorhersagen und Ruhesignale waren
gleich. Damit entfiel der zufällige Treffer aus [H225](H225-results.md).
In jeder Bedingung blieben drei von acht passenden ersten
Tastenvorhersagen.

## Was sich durch den Ort ändert

Wir untersuchten dieselben Aufnahmen aus [H223](H223-results.md).
Die beiden Abweichungen aus H225 waren bereits bekannt. Jetzt
hat jedes überlappende 8 × 8-Feld eine eigene Spur. Ändert sich
ein Feld mit einer eigenen Tastenkopie, bleibt sein ursprünglicher
Wert gespeichert. Das gilt auch bei mehreren verschiedenen
Folgewerten. Eine Rückkehr zum Ausgangswert oder eine Änderung
ohne Kopie hebt die Markierung auf.

Wie in H225 bestätigen zwei aufeinanderfolgende ruhige Übergänge
ohne Kopie die Spur, wenn die Ruhe jeweils vorhergesagt war.
Bei einem unerwarteten Bildwechsel ohne Kopie lesen wir den
früheren Wert nur an bestätigten Feldern, die sich beim Wechsel
selbst nicht ändern. Erst anschließend zählt jedes verschiedene
Muster einmal über alle Orte.

| Erster Befehl | Fälle je Bedingung | Bestätigte Felder je Fall | Frühere Werte bei sichtbarer Ausgabe | Frühere Werte nach Reset |
|---|---:|---:|---:|---:|
| `ls` | 4 | 13 696 | 13 696 | 0 |
| `pwd` | 4 | 5 255 | 5 255 | 0 |

Vor dem Wechsel waren in jeder Bedingung über acht Fälle
75 804 Felder markiert und alle bestätigt. Nach dem externen
Zurücksetzen hatten sich diese Felder bereits geändert. Dort
übernahm die Auslese die aktuellen Werte. In beiden Bedingungen
stimmten auch die zusammengefassten Mustermengen, die Beiträge
zu allen 29 Tastenvorhersagen und die Antworten beider Ruhezellen
mit der Reset-Referenz überein.

## Wo die vier gleichen Muster vorkamen

Bei den Aufträgen 23 und 25 erschienen vier Muster zunächst
im Terminal und später auch im Aufgabentext. Die Tabelle gibt
die linke obere Ecke jedes Feldes als (x, y) ab null an. Die
Kennungen sind hexadezimal.

| Kennung | Terminal vor 23 | Text 23 | Terminal vor 25 | Text 25 |
|---|---|---|---|---|
| `0101010101ffffff` | (380, 299) | (9, 89), (9, 102) | (380, 299) | (9, 89), (9, 102) |
| `0303030303ffffff` | (379, 299) | (8, 89), (8, 102) | (379, 299) | (8, 89), (8, 102) |
| `0707070707ffffff` | (378, 299) | (7, 89), (7, 102) | (378, 299) | (7, 89), (7, 102) |
| `60e0e0e0e0e0e0e0` | (225, 280) | (332, 116) | (225, 291) | (398, 116) |

In H225 blieb die Kennung selbst dann aktiv, wenn der neue
Fundort im Text den alten im Terminal ersetzte. Die bestätigte
Spur entfernte deshalb auch den Beitrag aus dem Text. Die
ortsfeste Auslese bewahrte alle vier Kennungen. Jede hemmte
die Vorhersage von p und erregte die reguläre Ruhezelle.

Bei Auftrag 23 stieg die Zahl der Hemmungen für p von neun
auf 13. Sie lag in beiden Fällen über der Toleranz von acht.
Bei 25 stieg sie von sechs auf zehn. Dadurch entfiel die
Vorhersage von p. Die sichtbare Aufgabe verlangte weiterhin p.

## Grenzen

Lean zeigt unter der Annahme lokaler Überlagerung, dass ein
Feldfehler nach Bestätigung nur dort auftreten kann, wo sich
beide Änderungen auf dasselbe Feld auswirken. Bereits zwei
verschiedene Pixel können im selben 8 × 8-Feld liegen. Ein
Gegenbeispiel im Beweis zeigt, warum räumlich getrennte Pixel
allein keine korrekte Rekonstruktion garantieren.

Geprüft wurden binäre Feldwerte und die Auslese gelernter
Kontakte. Das Netz hat das Terminal dabei weder selbst geleert
noch eine neue Motorentscheidung getroffen. Eine Farbaufnahme
lässt sich aus der Übereinstimmung der Feldwerte allein nicht
rekonstruieren.

## Wiederholung

Ab `research/` mit den privaten H220- und H223-Archiven und
der H225-Auswertung in einer auf 8 GiB begrenzten Gruppe ohne
Swap. Für die Ergebnisdatei einen freien Pfad verwenden.

```sh
python -B -m unittest intrinsic.test_located_trace
python -B -m intrinsic.located_trace "$INTR" "$INTR/setup-H226/results.json"
```

SHA-256 der Auswertung
`6a06664d0ed0aee739cf14e536eed6ca4b7c8cbb27c3e81ee4067ca63fa56b08`.
