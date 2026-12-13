# EFR-01 reproduzieren

Ausgangspunkt ist `NERVA_Modell/research` mit dem benachbarten
Bibliotheksverzeichnis `../../NERVA`. Rust verwendet die vorhandene
Sperrdatei. Getestet mit Python 3.12.16 auf Linux. Für zeitgleiche
Projekte kann `CARGO_TARGET_DIR` auf ein eigenes Bauverzeichnis zeigen.
Die Zahlen unter [data](data) sind Prüfdaten für die Reproduktion.

```bash
work=$(mktemp -d)
python3.12 -m venv "$work/env"
"$work/env/bin/python" -m pip install numpy==2.5.5 scipy==1.18.1 igraph==1.0.0 texttable==1.7.5
PYTHON="$work/env/bin/python" WORKERS=4 bash regionalization/replicate.sh "$work/efr"
for name in networks access worlds
do
  cmp "regionalization/data/$name.csv" "$work/efr/tables/$name.csv"
done
(cd "$work/efr" && sha256sum --quiet -c SHA256SUMS)
```

Der [Rust-Versuch](../examples/regionalization.rs) verwendet die
Bibliotheksfunktion `Neuron::integrate_input` mit 50 ms zwischen den
beiden Wellen. Einzelne Sinnesimpulse werden von außen erzwungen.
Der Versuch prüft, dass die zweite Welle dem Vergleich der eingehenden
Summe mit der Schwelle entspricht. [Die Auswertung](analysis.py)
wiederholt diesen Vergleich für alle fünf Prüfblöcke aus den Kanten,
Schwellen und Impulsen. Lehrreize werden in 64-Bit-Wörtern geliefert.
Bit null ist der früheste Zeitpunkt. Keine Plastizität während der
Messung. Die Versuche mit E und F verwenden einen getrennten Aufruf.

## Dateien

* [networks.csv](data/networks.csv) enthält 160 Messungen und die
  zugehörigen 160 Zeitkontrollen. Schlüssel sind `seed`, `n`, `mode`
  und `independent`. Die Variante A ist in beiden Reihen identisch.
  `groups` zählt Gruppen, `internal` misst den Anteil interner Kanten,
  `turnover` die mittleren Ersetzungen pro Zelle und Block, `changed`
  den Anteil verlorener Startkanten. `retention`, `transfer`, `pairs`
  sind Trefferanteile. `effect` ist der Ausfallkontrast, `target`
  und `other` seine beiden Teile. `first_effect` und `second_effect`
  betreffen getrennte Ausleseeingriffe. `transmission_pairs` zählt
  die wechselseitigen Ausfälle unter sechs Paaren. `null_` bezeichnet
  eine zufällige Gruppierung mit denselben Größen. `interaction`
  ist die Trefferquote bei zufälliger Trennung abzüglich der Quote
  beim Entfernen aller Gruppenübergänge.
* [access.csv](data/access.csv) verwendet die 160 intakten Netze.
  `matched` von `size` Zellen sind paarbar. `matched_effect` vergleicht
  identische Sensoren, `partial` dieselbe Teilgruppe mit ähnlich
  aktiven Zellen. `redirected` misst den alten Gruppenkontrast bei
  veränderten Kanten. `shuffled_transfer` ist deren Trefferquote.
* [worlds.csv](data/worlds.csv) enthält 288 und 216 Messpunkte im
  Umweltwechsel und im Schutzversuch. Je Netz sind der gemeinsame
  Ausgangszustand und zwei Fortsetzungen aufgeführt. `ari` bezieht
  sich immer auf den Ausgangszustand. `old_` und `new_` benennen
  die Umwelt. `_refit` verwendet eine neu ermittelte Auslese.
  `minimum` bezieht sich auf die beiden eingefrorenen Familienleser.
* Die Ausgabeordner enthalten alle Messwerte in voller Genauigkeit,
  die Startwerte und Unsicherheiten in `contrasts.json`,
  `inputs/inputs.json`, `shift/stability.json` und `slow/stability.json`.
  CSV-Werte sind auf zehn signifikante Stellen begrenzt. Die Gruppen
  in `main/scores.json` und `noise/scores.json` enthalten die
  Ergebnisse aller Einzelinterventionen. Ein Wechsel der Version
  von igraph kann die Gruppensuche verändern.

## Nachrechnung in Lean

Aus dem gleichen Terminal mit unveränderter Variable `work`.

```bash
(
  cd ../../NERVA_Math
  lake build Research
  for arm in main noise
  do
    lake env lean -DwarningAsError=true --run research/validation/ReplayRegionalization.lean "$work/efr/$arm/matrix.txt"
  done
)
```

Pro Zeile stehen die Nummer der Variante ab null, der mittlere
Kontrast als Bruch und die Zahl der wechselseitigen Ausfälle.
Die ganzzahligen Zähler in A bis D sind 357, 33.985, 33.874, 34.887
bei Nenner 30.720. In der Zeitkontrolle 357, 327, 59, 334. Der
Export skaliert 16 Reize je Familie mal vier Kontrollen zu ganzen
Zahlen. Lean prüft die Matrix, die Wertebereiche und die Auswertung.
Rust-Ausführung, Messdaten und Gruppensuche bleiben empirische
Voraussetzungen. Die Beweise und ihre Grenzen stehen in LR-0068.
