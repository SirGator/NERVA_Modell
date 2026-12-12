# E6d · Reihenfolge bei gleicher Neuronenzahl

Festlegung vor der gerichteten Vergleichsreihe. In der zusätzlichen
[Kontrolle von E6c](E6.md) erzeugte das Vertauschen der ersten zwei
Tasten jedes Mal dieselbe dritte Antwort. Der Satz `swapped` in
`CheckContextScale.lean` erklärt, warum zusätzliche Zellen derselben
Bauart die Reihenfolge mit ihren abschließenden Impulsen nicht abbilden
können. Unterschiedliche Eingangsstärken liefern eine prüfbare Alternative.

Wir verwenden dieselben zufälligen Dreiergruppen. Ausschließlich
die erste gezogene Leitung jeder Zusatzzelle behält das Gewicht 0,92.
Die beiden anderen erhalten 0,84. Ohne Kenntnis der Übung, der
Portbelegung oder des gewünschten Ergebnisses. Der Grund für diese
Wahl ist die Membrangleichung. Bei einem Restfaktor von rund 0,135
erreicht schwach vor stark etwa 1,033, stark vor schwach etwa 0,964.
Die Schwelle beträgt 1. Bei verschiedenen Eingängen ist ein zweiter
starker Eingang an derselben Zelle ausgeschlossen.

* Offline-Kontrolle auf den beiden schon ausgewerteten Materialien
  7621 und 7623. Die VM liefert keine neuen Bilder. Übung mit denselben
  208 früheren Einzelerfahrungen und den 320 aufgezeichneten Handlungen,
  lokale Wachstumsregel wie zuvor, Motorzeitkonstante 300 µs. Breiten
  256, 1.024, 4.096 und 16.384, Startwerte 91 bis 93. Die feste
  Skalierung 256 geteilt durch Breite aus E6c bleibt gleich. Der
  Vergleich umfasst für jede Konfiguration auch die alte symmetrische
  Schaltung aus denselben Startwerten. Kein neuer Test an unabhängigen
  Aufgaben. Bedingt durch die geringere Gewichtssumme kann auch der
  gesamte motorische Antrieb sinken.
* Wir vergleichen die eingefrorene Fortsetzung der acht Übungspaare
  bei normaler und vertauschter Reihenfolge anhand der einzelnen
  Impulse und gewählten Motoranschlüsse. Getrennt nach 600 µs und
  1.200 µs. Bei 600 µs dürfen im veränderten Netz die aktiven Mengen
  der zwei Richtungen keine Zelle teilen. Zwei leere Mengen zählen
  als ununterscheidbar. Bei 1.200 µs erwarten wir keine Impulse der
  Zusatzzellen. Für vertauschte Eingaben gibt es keine Zielvorgabe.
* Zusätzlich werten wir je Netz den vollständigen E6c-Test mit
  eigener motorischer Rückkopplung aus. Wir erwarten, dass die
  größte gerichtete Schaltung beide E6c-Kriterien für Gabelungen
  und vollständige Verläufe in jedem Block erreicht, bei 600 µs
  jedes der acht Paare durch seine Zusatzimpulse von seiner Umkehrung
  trennt und seltener dieselbe Taste bei Umkehrung wählt als die
  symmetrische Schaltung. Zusätzlich prüfen wir die Blockade der
  Zusatzprojektion gegen E6c und die früheren Einzelzeichen.
* Bei einem Treffer wäre die Reihenfolge durch die Architektur
  unterscheidbar. Richtige und falsche Bedeutung einer vertauschten
  Folge wurden weder erklärt noch geübt. Damit bleibt die Anwendung
  einer abstrakten Ordnungsregel offen.

## Ergebnis vom 12. Dezember 2026

**Ab 4.096 Zusatzzellen aktivierte jede der beiden Reihenfolgen eigene
Zellen und alle 96 vollständigen Verläufe stimmten.** Das größere
Netz mit 16.384 Zusatzzellen erfüllte alle drei vorab festgelegten
Kriterien. Bei 1.024 waren die beiden Impulsmengen stets verschieden,
aber einzelne Richtungen blieben ohne Aktivität.

Je Zeile zwei Aufnahmen mal drei Verdrahtungen. Pro Netz acht
verschiedene Paare und zweimal acht vollständige Verläufe. Die
Wiederholungen sind abhängig. Die 48 Paarfälle je Breite enthalten
16 verschiedene Paare. Die beiden Kontrollrichtungen werden aus
den aufgezeichneten Übungshandlungen eingespeist. Der vollständige
Test beginnt wie in E6c mit einem einzigen sichtbaren Zeichen.

| Zusatz | Impuls vorwärts / rückwärts von je 48 | Verschiedene Mengen von 48 | Beide aktiv von 48 | Richtige dritte Taste von 48 | Richtige Gabelungen von 48 | Vollständig von 96 | Beide Kriterien von 12 Blöcken |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 256 | 19 / 34 | 40 | 13 | 33 | 18 | 66 | 2 |
| 1.024 | 45 / 44 | 48 | 41 | 46 | 44 | 92 | 12 |
| 4.096 | 48 / 48 | 48 | 48 | 48 | 48 | 96 | 12 |
| 16.384 | 48 / 48 | 48 | 48 | 48 | 48 | 96 | 12 |

Bei gleichen Eingangsstärken waren die beiden Mengen in allen
192 Fällen identisch. Bei 256 gelangen damit 88/96 vollständige
Verläufe und bei allen größeren Breiten 96/96. Die ungleichen
Eingangsstärken senkten bei kleineren Breiten die Zahl der Zellen
mit passenden Eingängen. Gleichzeitig verminderte sich das Gewicht
der eingehenden Signale. Die größere Breite glich die Einbußen auf
diesem Material aus. Keine der 48 Schaltungen änderte eine der
52 früheren Einzelantworten. Die Blockaden ergaben genau die
Verläufe aus E6c. Alle 24 symmetrischen Kopien stimmten mit den
früheren Kalibrierungs- und Lernständen per SHA-256 überein.

### Was hat sich bei Umkehrung verändert?

Im ersten Dreierfragment von 7621 mit Verdrahtung 91 und 16.384
Zusatzzellen erzeugte die Rückmeldung `es` die geübte Antwort `y`.
Nach `se` antwortete das symmetrische Netz wieder mit `y`, das
veränderte mit `s`. Dieser letzte Schritt war bereits direkt als
`e` gefolgt von `s` geübt worden.

Die symmetrischen Netze wiederholten bei Umkehrung in 190/192 Fällen
ihre Antwort, die gerichteten in 0/192. In sämtlichen 192 gerichteten
Fällen war die Antwort auf die Umkehrung die ursprüngliche
Zwischentaste. Das passt zum geübten direkten Übergang. Sogar in den
acht Fällen mit beidseitig leerer Zusatzpopulation änderte sich die
Motorwahl. Die gemessenen Zellmengen zeigen, in
welchen Fällen die Zusatzpopulation die Richtungen unterscheiden kann. Für die umgestellten Paare wurden
keine neuen Fortsetzungen erlernt. Ein allgemeines Verständnis der
Reihenfolge oder der Bedeutung einer Handlung ist damit offen.

### Prüfung der Vorhersagen

Der Lean-Abschnitt `Research.ContextScale.Directed` in
`NERVA_Math/research/validation/CheckContextScale.lean` liefert
unter den angegebenen Restfaktoren die Disjunktheit der Zellmengen
und die leere Menge bei langem Abstand. Unter gleichverteilten
Dreiergruppen mit einem starken und zwei schwachen Eingängen
decken 24 von 7.800 Möglichkeiten ein bestimmtes gerichtetes Paar
ab. Das entspricht 1/325 pro Zelle. Für die realen Verdrahtungen
wurden alle 384 gerichteten Listen bei 600 µs aus den Startwerten
vorhergesagt. Alle Listen mit zusammen 6.230 Impulsen stimmten
exakt. Bei 1.200 µs blieb die Zusatzpopulation in beiden Bauarten
für beide Richtungen vollständig still.

### Reproduktion

Ab `NERVA_Modell/research` mit den Aufnahmen und Größenvergleichen
aus [E6c](E6.md) in `OUT`. `PARENT` verweist auf E2a. Das Programm
`echo-c` dient zur Prüfung der Aufnahmen. Das neu gebaute `echo-d`
übernimmt beide Vergleichsbedingungen. Für die Prüfung bestehender
Daten genügt der letzte Aufruf mit dem ursprünglichen Programm
(SHA-256 `a3230c70d19ceb7b8401704212da3bacc4af11cad32f87d0ea5d801df47616aa`).

```bash
set -euo pipefail
umask 077
cargo test --release --locked --example echo
cargo build --release --locked --example echo
cp target/release/examples/echo "$OUT/echo-d"
python3 -m echo.context_direction "$PARENT/7201-normal" "$OUT/7621-normal" "$OUT/directed" --binary "$OUT/echo-d" --jobs 4
python3 -m echo.context_direction "$PARENT/7207-reverse" "$OUT/7623-reverse" "$OUT/directed" --binary "$OUT/echo-d" --jobs 4
python3 -m echo.context_direction_audit "$OUT" "$OUT/directed" --binary "$OUT/echo-d" > "$OUT/directed/comparison.json"
```
