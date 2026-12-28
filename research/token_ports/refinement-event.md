# Ein zuverlässiger Folgereiz reicht für die Bildbenennung nicht aus

Während der Übung war die Spur der verbundenen Eingangszelle bei
**20.480 von 20.480** passenden Symbolen größer als zwei. Bei keinem
der 61.440 anderen Symbole überschritt sie diese Schwelle. Mit diesem
eindeutigen Folgereiz löst die geprüfte Lernregel **597 von 960** neuen
Bildern in allen vier Benennungen. Die frühere Regel erreicht 618.

## Einordnung des Signals

Die Anatomie der Portpaare und die Folge Bild, dann Symbol liefern
dem Lerner Vorwissen. Eine starke Reaktion im Symbolfenster ist in
diesem Versuch ein lokal verfügbares Lehrsignal. Dass ein Kontakt
dieses Signal verwenden kann, belegt kein Lernen der Zuordnung der
Ports selbst. Im Test bleiben die Bildfolgen und vier Benennungen
getrennt. Kein Symbol wird mit dem Testbild gezeigt. Die Regeln
zum Schließen fehlender Verbindungen bleiben unverändert.

In der [Entwicklung](refinement-event-protocol.md) erhält jedes
Ausgabeneuron nach einem Bild entweder sein eigenes späteres Ereignis,
das des gepaarten Eingangs oder dessen starke Reaktion. Bei den
Ereignisregeln ist auch die Bildantwort binär. Die Tabelle zeigt
Punkte auf zehn Graphen, pro Feld bei Rate 0,003, 0,01 und 0,03.
Die Referenz mit dem Wert der Spur erreicht 334.

| Lernsignal | Produkt | Kovarianz |
|---|---:|---:|
| Eigener Spike | 213 / 276 / 289 | 199 / 199 / 234 |
| Eingangsspike | 213 / 286 / 290 | 203 / 207 / 212 |
| Starke Eingangsreaktion | 215 / 291 / **335** | 201 / 208 / 239 |

## Bestätigung auf 15381 bis 15400

Die drei Ereignisregeln verwenden hier jeweils das Produkt mit Rate
0,03. Ein Punkt entspricht einer in allen vier Benennungen richtigen
Antwort, ein Bild mit vier Fehlern zählt −1. Die letzte Spalte zählt
weitere aktive Ausgänge über die 3.840 Versuche.

| Bedingung | Punkte | Vollständig / 960 | Einzeln / 3.840 | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|---:|
| Alte Regel mit Spurwerten | 615 | 618 | 3.333 | 297 | 327 |
| Eigener Spike | 548 | 558 | 3.218 | 249 | 733 |
| Eingangsspike | 521 | 528 | 3.198 | 244 | 753 |
| Starke Eingangsreaktion | 595 | 597 | 3.348 | 290 | 435 |
| Keine neuen Kontakte | −959 | 0 | 1 | 3.839 | 0 |
| Zufällige Quellen | 138 | 170 | 2.393 | 1.413 | 82 |
| Unabhängige Benennung | −870 | 0 | 92 | 3.736 | 484 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 531 | 538 | 3.209 | 269 | 667 |

Die starke Eingangsreaktion gewinnt 47 Punkte gegenüber dem eigenen
Spike, bei 15 von 20 gewonnenen Graphen. Ein Punkt fehlt zum verlangten
Mindestabstand. Gegen die ursprüngliche Regel sind es −20 Punkte bei
acht gewonnenen Graphen. Die übrigen Ziele sind ebenfalls verfehlt.
Die 15 zusätzlichen Einzelantworten gegenüber der ursprünglichen
Regel verteilen sich zu ungünstig auf die Benennungen.

Auf den gleichen Lernläufen der gewählten Variante zeigt der eigene
spätere Spike 20.223 Treffer und 1.501 Fehlalarme. Ein beliebiger
Eingangsspike liefert 20.480 Treffer und 1.302 Fehlalarme. Die
Schwelle zwei trennt diese Beobachtungen perfekt. Ein binärer Fehler
verschwindet bereits nach einem einzigen Spike zum richtigen Bild.
Die Regel erhält dann keinen Hinweis, wie robust diese Antwort auf
veränderte Bilder sein wird. Ob dies die geringere Trefferquote
verursacht, wurde hier nicht isoliert.

## Reproduktion

[Gewichte, Ereigniszahlen, Antworten und Ressourcen](refinement_event).
Die Ereigniszahlen sind Summen aus dem Rust-Versuch, die Rohspuren
der Trainingszyklen sind darin nicht enthalten. Die Testspuren
werden für jeden Fall ausgewertet. Summierte Prozesslaufzeiten 608,42 s
und 484,36 s. Maximal 17.708 und 59.212 KiB RSS je Prozess einschließlich
möglicher Startkosten des Python-Elternprozesses. Der ältere Lauf
15351 mit Normierung auf 0,85 ergibt nach der Aufteilung der Funktionen
für Darstellung und Aktualisierung identische Protokolle.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_event.py
python3 -B research/token_ports/refinement_event.py --run /tmp/new-events --jobs 5
~~~
