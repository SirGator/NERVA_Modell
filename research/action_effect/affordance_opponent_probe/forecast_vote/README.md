# Früher Motorzugriff bei einer erlernten Wirkungsvorhersage

**Bei zwei wirksamen Ausgängen wechselte die vorhersageabhängige
Motorwahl in 48 von 48 Paaren passend zur Vorgeschichte. Der
gleich große direkte Vergleich schaffte das in 2 von 48 Paaren.**
Das [vorab festgelegte Kriterium](PLAN.md) war bei allen sechs neuen
Netzstarts erfüllt. Es verlangte je Start mindestens vier zusätzliche
vollständige Paare mit zeitlichem Nachweis und einen strikten
Vorsprung gegenüber jeder Kontrolle. Die Gewinne betrugen sieben,
acht, acht, acht, acht und sieben Paare. Auch das [ursprüngliche
Kriterium](../PLAN.md) war erfüllt. Die [Entscheidung](results/gates.json)
und [gepaarten Differenzen](results/deltas.csv) trennen beide Prüfungen.

## Intervention

Im [vorherigen Versuch](../README.md) konnte eine unwirksame
Taste mit frühem Motorimpuls den richtigen Vergleich des Rückwegs
übergehen. Die [optionale Schaltung](https://github.com/SirGator/NERVA_Modell/tree/bf030fbbcb9d91f125b99e190829f0f50b05f0cc/research/action_effect/affordance_native_opponent)
leitet den ersten Vorhersagespike einer Taste an eine Bereitschaftszelle.
Diese und die motorische Vorbereitung können gemeinsam die frühe
Erregung auslösen. Die spätere Erregung 20 ms nach der Vorbereitung
bleibt für alle Tasten verfügbar. Das Gewebe bekommt dafür keine Liste
der wirksamen Tasten. Die Koinzidenz und die Leitungszeiten sind
vorgegeben. Die Verbindungen für die erwartete signierte sensorische
Wirkung lernen lokal aus den bestätigten Aktionen.

Jeder der 216 Graphen enthält 11.165 Zellen und 1.208.092 Kontakte.
Früher Direktzugang und Vorhersagezugang unterscheiden sich darin,
welcher der beiden vorhandenen Wege zur Motorzelle aktiv ist.
Erwerbsquittungen, Vorhersageraster und vorgelagerte Vergleichssignale
stimmten in den beiden aktiven Armen für dieselben Eingaben exakt
überein. Bei 144 Originalentscheidungen pro Arm betrachteten wir
jeweils vier Kanäle. Im direkten Arm feuerten alle 240 von 576
Kandidaten ohne Vorhersage bereits nach 4 ms. Bei vorhersageabhängigem
Zugang feuerten diese 240 Kanäle erst nach 20 ms. Im eingefrorenen
Arm lagen alle 576 Motorimpulse im späten Zeitfenster. Der Mechanismus
ermöglicht also weiterhin eine Handlung ohne positive Vorhersage.
[Zeitmessungen](results/timing.csv)

## Was die Kontrollen zeigen

Für jedes Zentrum Q lernen separate Graphen achtmal die Folgen aller
vier Tasten aus dem [ursprünglichen Leseraum](../../affordance_lab/README.md).
Die beiden Abfragen P → Q und R → Q erhalten das identische aktuelle
Bild und denselben erworbenen Zustand auf getrennten Kopien. Die
vorausgegangene Motorkopie und der zugehörige signierte Effekt stammen
aus gemessenen Übergängen. Das vollständige Paar erfordert die
Anschlusswahlen Q → R und Q → P. Bei einem zeitlichen Nachweis
kommen die vorbereiteten Vorhersagen beider Kandidaten und das
Vergleichssignal für den Rückweg jeweils vor dem ersten Motorimpuls.

| Zwei wirksame Ausgänge | Vollständige Paare / 48 | Davon mit zeitlichem Nachweis | Sichtbare Wahl / 96 | Rückkehr / 96 |
| --- | ---: | ---: | ---: | ---: |
| Vorhersagezugang | 48 | 48 | 96 | 0 |
| Direkter Zugang | 2 | 2 | 17 | 0 |
| Vorhersagezugang ohne motorische Hemmung | 0 | 0 | 96 | 48 |
| Ohne sensorische Vorgeschichte | 0 | 0 | 96 | 48 |
| Signale beider Ankünfte gekreuzt | 0 | 0 | 96 | 96 |
| Signale innerhalb derselben Taste permutiert | 20 | 0 | 96 | 28 |
| Eingefroren | 0 | 0 | 30 | 15 |

Eine sichtbare Änderung kann in die Ausgangsansicht zurückführen.
Die beiden Eingriffe ohne Hemmung bzw. ohne sensorische Vorgeschichte
erzeugen genauso viele sichtbare Effekte wie der intakte Arm und
verfehlen jedes vollständige Paar. Bei der Permutation teilen
einige verschiedene physische Übergänge sogar ihre gesamte Impulsfolge.
Dass in einem Paar zweimal die gewünschte Taste gewinnt, beweist
noch keine passende Unterdrückung in beiden Richtungen.
[Einzelentscheidungen](results/responses.csv.gz) ·
[Paarvergleich](results/pairs.csv)

Bei drei wirksamen Ausgängen verlangen die vier zusätzlichen Fälle je
Start ausdrücklich eine sinnvolle Fortsetzung mit derselben Taste.
Hier gelangen 13 von 24 Paaren gegenüber 4 von 24 im direkten Arm.
Alle 48 Einzelentscheidungen des Vorhersagearms bewirkten eine Änderung
ohne Rückkehr. In 17 Fällen gewann der ebenfalls wirksame dritte
Ausgang. Der Median betrug drei vollständige Paare von vier.
[Netzstarts](results/seeds.csv)

## Darstellung und Reichweite

Der Vorhersagearm bestand bei den sieben Zentren außerhalb des
früheren Vorhersageversuchs alle 42 Originalpaare. Jedes dieser
Zentren war beim eigenen Erwerb bekannt. Beim Wechsel der Darstellung
ohne weitere Rückmeldung wurden für die acht Zentren mit zwei
Ausgängen folgende Werte gemessen.

| [Ansicht](results/summary.csv) | Vollständige Paare / 48 | Davon mit zeitlichem Nachweis | Paare mit beiden exakt vorhergesagten Adressmengen |
| --- | ---: | ---: | ---: |
| Original | 48 | 48 | 48 |
| Farbe und Schrift | 44 | 36 | 0 |
| Versetzter Inhalt | 31 | 6 | 0 |

Die Abweichung zwischen Gewinner und vorlaufendem Vergleich ist nach
der Verschiebung besonders groß. Ein genauer Transfer der sensorischen
Wirkung bleibt offen. Alle Starts teilen die physischen Aufnahmen und
Zentren. Die sechs Starts sind die Vergleichseinheiten. Der Test
kann einen Vorteil bei der Wahl zwischen vorab vollständig erfahrenen
Wirkungen zeigen. Das selbstständige Erreichen weiterer Ansichten mit
einem einzigen fortgesetzten Netz prüft eine getrennte
[Untersuchung](../warm_choice/README.md).

## Reproduktion

Die sechs Archive `results/native-95411.json.gz` bis
`results/native-95416.json.gz` enthalten 216 vollständige Sitzungen mit
6.912 Erwerbsschritten, 2.808 Proben und ihren Eingabeprüfsummen.
Bei der vollständigen nativen Wiederholung stimmten alle 216 Sitzungen
exakt mit den Archivdaten überein. Mit vier parallelen Prozessen
dauerte diese Prüfung rund 15 Minuten.
Die öffentliche Prüfung ab `NERVA_Modell/research` rekonstruiert
die Eingaben, Motorentscheidungen und Tabellen und führt drei Tests
aus. Die eingefrorene Kontrolle ist beiden Vergleichen gemeinsam
und steht nur einmal im Archiv.

```bash
exp=action_effect/affordance_opponent_probe/forecast_vote
bash "$exp/verify.sh"
```

Der [native Host](https://github.com/SirGator/NERVA_Modell/tree/bf030fbbcb9d91f125b99e190829f0f50b05f0cc/research/action_effect/affordance_native_opponent)
wird im separaten Checkout `OPPONENT_REPO` mit der üblichen lokalen
NERVA-Abhängigkeit gebaut. Ein unabhängiger Build darf eine andere
Binärprüfsumme haben. Seine Antwortdaten müssen vollständig gleich
sein. Optional begrenzt ein zusätzlicher Startwert hinter dem
Programmpfad den Vergleich auf dessen 36 Sitzungen.

```bash
host="$OPPONENT_REPO/research"
cargo build --offline --locked --release --target-dir "$host/target" \
    --manifest-path "$host/action_effect/affordance_native_opponent/Cargo.toml"
binary="$host/target/release/nerva-affordance-opponent"
bash "$exp/verify.sh" "$binary"
```

Für eine neue Serie eine separate Arbeitskopie ohne den Ergebnisordner
dieser Teilstudie und die im Plan genannte Binärversion verwenden.

```bash
m=action_effect.affordance_opponent_probe.forecast_vote
work="$(mktemp -d)"
python3 -B -m "$m.study" smoke --binary "$binary" --scratch "$work"
python3 -B -m "$m.study" record --binary "$binary" --scratch "$work"
python3 -B -m "$m.analysis" write
bash "$exp/verify.sh"
```
