# H254 · Der veränderte Abruf verwendet denselben Lernstand

[Festlegung](H254.md) · [Quellstand](https://github.com/SirGator/NERVA_Modell/blob/7151223216e9c8082a04638536f44bcddad912de/research/intrinsic/shift_build.py) · [Beweis zur Reichweite](https://github.com/SirGator/NERVA_Math/blob/fb596cdfb5303f27ac114f473079fe54a90aea94/research/validation/CheckDisplacementBound.lean)

**Der neue Beobachter lädt unverändert den Zustand von H248.**
Die millionenzellige Simulation, die Motorentscheidung und die
16 bestätigten Kontakte wurden übernommen. Die Auslese lässt
nun je Gruppe einen eigenen horizontalen Versatz bis 64 Pixel
zu. Im Protokoll stehen für jedes passende Vorbild sämtliche
gefundenen Versätze jeder Gruppe, auch wenn ein weiteres Vorbild
gleichzeitig einen konkurrierenden Kontakt aktiviert.

Die Teilung der 3 676 Stellen ergibt 3 240, 409 und 27 Stellen.
Der erste Satz betrifft den Auftrag. Der zweite umfasst zusammen
die letzte geübte Stelle des ersten Ordners und die Eingabezeile,
der dritte die erste Stelle des letzten Ordners. Diese Deutung
stammt aus der Bildprüfung. In der Auslese werden die Gruppen
allein aus der Verteilung der wechselnden Rezeptoren berechnet.

## Was aus der Geometrie folgt

Die erforderliche Reichweite einer Vorlage ist bei fester Teilung
das Maximum der kleinsten passenden Versätze ihrer Gruppen,
jeweils als Betrag. Eine gemeinsame Lage zweier Gruppen bleibt
beim Zusammenbinden genau dann möglich, wenn sich ihre Mengen
passender Versätze schneiden. Ein größeres tatsächliches
Verrücken schließt eine nähere Kopie nicht aus. Das Lean-Beispiel
einer endlichen periodischen Zeile veranschaulicht diese Grenze.
Die Aussagen betreffen den Vergleich vor der Motorintegration.

[H255](H255.md) verändert die horizontale Lage der Frage,
[H257](H257.md) die Stelle des Namensendes. [H256](H256.md)
und [H258](H258.md) vergleichen alte und neue Auslese auf
den jeweils gemeinsamen Vorgeschichten. Die Parameterwahl
erfolgte nach den Ergebnissen aus H253. Der Abruf ist eine
technische Erweiterung des Bildvergleichs. In diesen Prüfungen
lernt das Netz selbst keine neuen Regeln für die Verschiebung.

## Nachvollziehbarkeit

27 native Tests bestanden. Im ersten Durchlauf enthielt der
Randtest selbst einen passenden Bildpunkt im Abstand eins
und erwartete fälschlich keinen Treffer. Die Prüfung dieses
Falls verlangt nun exakt −1. Die Fälle außerhalb des Radius,
die beiden Grenzen ±64 und der unzulässige Zeilenumbruch
werden getrennt geprüft. Das Programm für die Prüfungen
wurde erst nach den bestandenen Tests erstellt.

Ab research mit den privaten Vorgängern und leerem Zielordner.

```sh
mkdir "$INTR/H254"
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.shift_build "$INTR/H254"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Ursprünglicher und geladener Lernstand | `292185638be8b0273769f1b32fbf3e1c5dcc36d0343178a9a324f8d28d79a530` |
| Beobachter | `ac7f6a4b5efe551dd45e405127090c6699384eef0d941f3f3c9bce1022cdc985` |
| Versuch | `276b2c205c2bde83d61262a5f5a0042cd2cc09cca0caea00a0ab40df8dde1f59` |
