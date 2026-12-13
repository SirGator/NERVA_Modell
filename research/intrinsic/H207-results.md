# H207 · Ein lokaler Treffer durch zwei Rücksetzungen des Terminals

[Fragestellung](H207.md) · [Vollständige Suche](outcome_witness.py) · [Lean zum Beispiel](https://github.com/SirGator/NERVA_Math/blob/c3269a218c0af3765343a3765f4cdb305fbdbb59/research/validation/CheckOutcomeWitness.lean)

**Der Antrieb von 14 aus [H206](H206-results.md) ist erreichbar.
Dazu müssen im vereinigten Vorrat beide verschiedenen Bilder
enthalten sein, in denen das Labor die Zeile vorzeitig geleert hat.
Die lokale Zelle kann also auf das Bild nach der Vorführung von
`pwd` ansprechen, ohne dass NERVA diesen Befehl je selbst erzeugt hat.**

Kein einzelner Lernverlauf enthielt alle dafür nötigen Erfahrungen.
Wir ordneten ausschließlich in der Auswertung die neun unterschiedlichen
Muster aus 17 eigenen Enter-Beobachtungen neu. Das Zielbild Y aus
der Vorführung ging nur in die anschließende Messung ein. Wir
begannen mit leeren Kontakten und prüften die Antwort ohne erneute
Kopie. Keine der hier kombinierten Folgen wurde im Gast ausgeführt.

## Kürzeste Folgen

| Länge | Alle Folgen mit Wiederholung | Treffer Grundregel | Treffer vorläufige Leitung | Beide |
|---|---:|---:|---:|---:|
| 0 bis 4 | 7 381 | 0 | 0 | 0 |
| 5 | 59 049 | 104 | 248 | 78 |

Alle 274 verschiedenen Folgen mit mindestens einem Treffer wurden
Schritt für Schritt mit den ursprünglichen Kontaktmodellen geprüft.
Bei jedem Treffer betrug der Antrieb für Y genau 14, für das
Bild X nach `ls` dagegen −297. Von den neun eigenen Mustern sprach
die betreffende Zelle anschließend nur auf das Muster 49 an.
Es stammt von Enter auf einer leeren Zeile. Die 104 Treffer der
Grundregel endeten alle mit diesem Muster. Bei der vorläufigen
Leitung endeten 78 damit, 76 mit 169 und 94 mit 237. Die Häufigkeit
unter allen Umordnungen sagt nichts darüber, wie wahrscheinlich
das Netz eine solche Situation selbst herbeiführen würde.

## Beispiel, das beiden Regeln genügt

Die Nummern bezeichnen die nullbasierten Eingabefenster von H199.
Die Originaltasten lagen jeweils im Fenster davor. Die beiden
Spalten rechts zeigen den Antrieb für Y nach dem jeweiligen Schritt.

| Fenster | Was bei der eigenen Enter-Kopie ankam | Aktive Merkmale | Grundregel | Vorläufig |
|---|---|---:|---:|---:|
| 32 | view, Wirkung von `zyazgzhm` | 242 | −130 | −130 |
| 169 | reset, Labor leert das Terminal | 295 | −5 714 | −5 714 |
| 237 | reset, Labor leert das Terminal | 294 | −5 538 | −5 394 |
| 48 | view, Wirkung von `zbniuf ` | 240 | −3 250 | −5 170 |
| 49 | view, Enter bei leerer Zeile | 208 | 14 | 14 |

Beide Endzustände leiten an 217 Stellen. Mit Y stimmen 213 überein,
vier sind überzählig und neun fehlen. Das ergibt
`222 − 16 · 13 = 14`. Lean prüft die Rechnung aller fünf Schritte
und die Gleichwertigkeit einer Zusammenfassung in 15 Gruppen mit
der Einzelrechnung über 1 024 Kontakte. Die Häufigkeiten der
Gruppen sind die externe Messannahme. Die vollständige Suche
nach der kürzesten Folge erfolgte separat im Programm.

## Welche Muster fehlen dürfen

Wir entfernten jeweils ein Muster mitsamt allen Wiederholungen.
Die Ordnungsgrenze aus H206 gilt für beliebig viele weitere Übungen
aus dem Restvorrat. Ohne 49 beträgt die Obergrenze für Y −66,
ohne 169 oder ohne 237 jeweils −2. Die Schwelle beträgt acht.
Diese drei Muster sind also auch bei längerer Übung unverzichtbar.
Für jedes der anderen sechs Muster bleibt die Obergrenze bei 14.

Ersetzt man in der Beispielfolge die beiden Rücksetzungen durch
die unmittelbar zuvor aufgezeichneten Wirkungen, sinkt der letzte
Antrieb beider Regeln von 14 auf −2. Im ganzen so bereinigten
Vorrat von sieben Mustern gab es in 19 608 Folgen der Längen
null bis fünf keinen Treffer. Schon H206 schließt ihn dort für
jede Länge aus.

Die vorzeitige Rücksetzung bleibt eine ausdrücklich gekennzeichnete
Störkontrolle. Für die Beobachtung einer eigenen Wirkung muss
das Bild nach der Taste vor dem Eingriff des Labors eintreffen.
Selbst dann kann die lokale Ähnlichkeit zweier Bildwechsel weder
Urheberschaft noch eine gelöste Aufgabe nachweisen.

## Reproduktion

Ab `research/` mit den privaten Ergebnissen von H205 und H206
und einem freien Zielpfad.

```sh
python -B -m unittest intrinsic.test_outcome_witness
python -B -m intrinsic.outcome_witness "$INTR" "$INTR/setup-H207/results.json"
```

SHA-256 der Auswertung
`85d106e7fa5d3e90fc2e5ebf0c5248c199486cff3268dc3fd46217cb8bc062bd`.
