# H235 · Eine andere Toleranz löst die Fehlstarts nicht gemeinsam

[Plan](H235.md) · [Messung](prediction_margins.py) · [Tests](test_prediction_margins.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/c9904eb0ca7102d3278786b6f1a94a4d44e5d21a/research/validation/CheckPredictionMargins.lean)

**Mit einer einzigen Toleranz lassen sich höchstens zehn der
16 ersten Vorhersagen in [H234](H234-results.md) eindeutig
passend machen.** Der vorhandene Wert acht erreicht diese
Grenze bereits. Die zwölf richtigen ersten Tasten im Gast
schließen zwei Fälle ein, in denen beide Kandidaten feuerten.
Die Auswertung betrifft die räumliche Vorhersage vor der Motorik.

## Abstände am ersten Blick

Eine Zelle erhält Erregung über bestätigte Kontakte. Ihr Abstand
ist die Zahl der vertrauten Muster ohne diese Verbindung.
Die Zelle feuert bei positiver Erregung und einem Abstand
höchstens gleich der Toleranz. Die Tabelle zeigt das erlaubte
Intervall inklusive beider Grenzen für genau eine passende
Vorhersage unter allen 29 Kanälen. Beim Wechsel der ersten
Aufgabe blieben für jeden Text alle 29 Erregungswerte gleich.

| Zweiter Auftrag | Abstand l | Abstand p | Eindeutig richtig bei | Gastwahl |
|---|---:|---:|---|---|
| 26 | 0 | 21 | 0 bis 9 | l |
| 27 | 372 | 0 | 0 bis 9 | p |
| 28 | 336 | 21 | nie | e |
| 29 | 372 | 0 | 0 bis 9 | p |
| 30 | 4 | 25 | 4 bis 13 | l |
| 31 | 376 | 10 | 10 bis 13 | e |
| 32 | 4 | 4 | nie | l |
| 33 | 336 | 5 | 5 bis 10 | p |

Bei 28 würde eine hinreichend große Toleranz für `l` auch
`p` zulassen. Bei 32 bleiben beide gleichauf. Bei 31 würden
zwei zusätzliche Stufen die gewünschte Vorhersage ermöglichen.
Beim selben Wert zehn gingen aber die eindeutigen Antworten
zu 26, 27 und 29 verloren. Über beide Vorgeschichten zusammen
blieben sechs eindeutige Treffer. Für [H231](H231-results.md)
ergab die identische Rechnung bei acht Toleranzstufen drei
eindeutige Treffer unter acht Aufträgen. Auch dort schafft
keine gemeinsame Einstellung mehr.

## Wo die abweichenden Muster liegen

Wir rekonstruierten die 8 × 8 Felder aus den tatsächlichen
Sensorbildern bis Fenster 9 und prüften die Projektion gegen
das neuronale Protokoll. Alle Vorkommen der abweichenden
vertrauten Muster für `l` und `p` lagen in beiden Serien
vollständig im Aufgabenband. In 28 lagen die 336 fehlenden
Muster für `l` innerhalb der Spalten 726–752, 758–765 und
770–796 im Bereich des Zusatzes „again“. Bei 31 lagen die zehn
fehlenden Muster für `p` in den Spalten 6–15, 21–28, 44–53
und 505–512. Die Lage zeigt einen Beitrag von Textteilen
außerhalb des Zielworts. Sie verrät keine gelernte Wortbedeutung.

Lean belegt die Intervallbedingung. Die Rekonstruktion liefert
die tatsächlichen Abstände. Es fand keine Änderung des Netzes
und kein neuer Motorversuch statt. Aus einer veränderten
Vorhersage folgt keine sichere Verhaltensänderung.

Ab `research/` mit den privaten Vorstufen und 8 GiB ohne Swap.

```sh
python -B -m unittest intrinsic.test_prediction_margins
python -B -m intrinsic.prediction_margins "$INTR" "$INTR/setup-H235/results.json"
```

SHA-256 der lokalen Auswertung
`c103a3df9646b13fe41271e03653a7ac77ca415ab9d4539f34c4e41140916b1b`.
