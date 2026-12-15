# Wenn acht von 64 Kontakten je Ziel ausfallen

Bei unveränderter äußerer Reizfolge stört der Wechsel der verfügbaren
Synapsen den strengen Erwerb hier stärker als eine dauerhafte Sperre.
Die [vorgegebene Mindestübereinstimmung](PLAN.md) mit der Referenz
verfehlen beide Arme. Die Stichprobe erlaubt keine allgemeine Rangfolge
von Schädigungsarten.

| Verfügbarkeit | Streng A / B von je 24 | Auch in Referenz erfolgreich A / B | Ganze Folge nach Ruhe, voller Hinweis A / B |
|---|---:|---:|---:|
| Alle Kontakte | 15 / 13 | 15 / 13 | 22 / 19 |
| Dieselben acht gesperrt | 7 / 7 | 7 / 6 | 12 / 15 |
| Acht je Fenster neu gezogen | 2 / 0 | 2 / 0 | 9 / 8 |
| Wechselnd, eingefroren | 0 / 0 | 0 / 0 | 0 / 0 |
| Wechselnd, durchmischt | 0 / 0 | 0 / 0 | 0 / 0 |

Jede Serie kreuzt drei Graphen mit zwei Reizbelegungen und vier
Zuordnungen je Sitzung. Unter dauerhafter Sperre stimmen 7/15 und
6/13 Erfolge mit der Referenz überein. Unter wechselnder Sperre
sind es 2/15 und 0/13. Eine zusätzliche erfolgreiche Zuordnung in
Serie B bei dauerhafter Sperre erklärt den Unterschied zwischen
sieben Erfolgen und sechs übereinstimmenden Fällen. Die Sperre beginnt
vor dem Lernen. Die Schnittmenge misst Übereinstimmung gepaarter
Verläufe. Gedächtnisverlust nach einer späteren Schädigung bleibt offen.

## Eingriff und Reichweite

Der [Rust-Host](../examples/contact_loss.rs) benutzt den Aufbau und
die Ereignisverarbeitung aus [LR-0081](../examples/density_links.rs).
Er ändert ausschließlich die Verfügbarkeit ausgewählter Kontakte.
Pro 32-ms-Fenster sind bei Ausfall genau 2.048 von 16.384 Kontakten
deaktiviert. Das native Gewebe prüft jede Maske und die leere
Ereigniswarteschlange am Übergang. Der Startwert hängt nur vom
Netzseed ab, der Wechsel nur von der simulierten Zeit. Alle
diagnostischen Kopien verwenden dieselbe Verfügbarkeit wie das
zugehörige Hauptfenster. Identische Anfangsaktivität wird zwischen den
Ausfallarmen kontrolliert. Diese Störung ist über ein ganzes Fenster
korreliert. Ein unabhängiger Ausfall bei jeder einzelnen Übertragung
kann sich anders auswirken. Erregender Anteil, Gewichte und tatsächliche
Last der ausgefallenen Kontakte sind nicht paarweise fixiert.

Die Auswertung übernimmt `strict_prior` und die exakten LR-0080-Zeiten,
mit Erhalt auch bei Auslassung eines Viertels des Hinweises. Von 60
Sitzungen werden die zwölf ungestörten Ausgaben zusätzlich mit dem
ursprünglichen Simulator vollständig verglichen. Die breite Streuung
bei nur zwei Belegungen begrenzt die Aussagekraft der [gepaarten
Intervalle](results/summary.csv). `mean`, `lo` und `hi` geben die
Differenz zur ungestörten Referenz als Anteil an.

## Reproduktion

Aus `research` mit NumPy und lokalem Cargo-Cache
`PYTHON=python3 WORKERS=4 contact_loss/verify.sh` ausführen. Die
[Ergebnistabellen](results) enthalten Fenster und Antworten, Hashes
der Maskenschlüssel, Zustandswechsel der Synapsen, Prozesskosten und
die Fälle der beiden Serien. Aus Netzseed und Fensterzeit reproduziert
Rust alle Masken. Der nächste Vergleich sollte den Ausfall getrennt
nur im Training oder nur im Abruf einschalten.
