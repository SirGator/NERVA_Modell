# LR-0084 · Zwei konkurrierende Zwischenzellen

## Vorabplan

Deterministische Kleinstprüfung zu
`Research.LocalDynamics.Dendrites.{pair_detector,no_linear_detector,spread_loses,robust_gap}`.
Vier erregende Eingänge stehen für die beiden möglichen Werte der ersten
und zweiten Komponente. Pro Fall wird genau einer pro Komponente einmal
ausgelöst. An der ersten Integrationsstelle kommen zusammen 2 × 0,6 an.
Untersucht werden alle vier Paare und Abstände von 0, 1 und 2 ms.

* Flach summiert das Soma beide Beiträge direkt.
* Getrennt summieren zwei Zwischenzellen die Beiträge je Wert, eine
  Entladung reicht für das Soma. Eine Kontrollverschaltung vertauscht
  nur die beiden Leitungen der zweiten Komponente.
* Schwelle 1, Zerfallszeit 4 ms. Bei den ersten beiden Abständen sollen
  beide Beiträge auf einer Zelle genügen, bei 2 ms fällt die Summe unter
  die Schwelle. Wir prüfen die vollständige Wahrheitstafel. Die Eingruppierung
  ist vorgegeben. Es gibt keine Lernphase.
* Separate Konkurrenzprobe mit beiden vollständigen Paaren, Gesamteingang
  4 × 0,6, einmal simultan und einmal mit 1 ms Vorsprung für jeweils eines
  der zwei Paare. Eine zusätzliche lokale Hemmzelle pro Zweig hemmt den
  anderen Zweig nach 0,2 ms. Nur bei Vorsprung erwarten wir den Ausfall
  der späteren Entladung. Referenz ist derselbe Graph ohne wirksame
  Querhemmung. Auswertung an den beiden Zwischenzellen, da die
  Refraktärzeit des Somas einen Zweigverlust verdecken kann.

Das sind gewöhnliche Punktneuronen mit ruhenden Anfangszuständen. Alle
liegen zur Kontrolle der Distanzdämpfung am gleichen Ort. Die Verzweigung
erhöht den Schaltungsaufwand und erzeugt neue neuronale Impulse. Gleich
ist die Eingangsladung innerhalb eines Vergleichs, die innere Aktivität
darf sich ändern.

## Gemessen

`cargo test --locked --offline --example local_branches -- --nocapture`
prüft aus dem Ordner `research` die 36 Fälle sowie die sechs zusätzlichen
Konkurrenzbedingungen. Mit `cargo run --locked --offline --example local_branches`
erscheinen sie als kompakte Tabelle. Jedes Bit steht für eine Entladung am
Soma in der Reihenfolge 00, 01, 10, 11.

| Abstand | Flach | Nach Wert gruppiert | Zweite Leitungspaarung vertauscht |
| --- | --- | --- | --- |
| 0 ms | 1111 | 1001 | 0110 |
| 1 ms | 1111 | 1001 | 0110 |
| 2 ms | 0000 | 0000 | 0000 |

Für das reduzierte Modell beträgt der Grenzabstand
`−4 ms · ln((1 − 0,6)/0,6) ≈ 1,62 ms`. Die geprüften Punkte liegen
auf beiden Seiten. Die native Prüfung betrifft diese drei Abstände.
Die allgemeine Unmöglichkeit einer linearen Einzelentscheidung für
beide positiven Diagonalpaare unter Ausschluss der Gegenpaare ist das
separate Lean-Resultat.

Ohne Querhemmung feuerten bei vollständiger Stimulation beide
Zwischenzellen. Mit Querhemmung blieben bei simultaner Reizung beide
aktiv. Bei 1 ms Vorsprung feuerte jeweils nur der erste Zweig. Das
Soma feuerte in allen sechs Bedingungen einmal. Die Refraktärzeit
von 5 ms verdeckt damit den Unterschied auf dieser Ausleseebene.

Das Resultat zeigt, wie die Platzierung einer nichtlinearen Schwelle
und die Gruppierung der Leitungen die Trennbarkeit verändern. Das
Modell enthält keine Mehrkompartimentphysik und erklärt weder die
Entstehung dieser Gruppierung noch ihren Nutzen in der Bewegungsschleife.
