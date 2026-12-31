# Bleibt die hellere Bildhälfte nach 30 Minuten auslesbar?

**Gleiche Trefferzahlen können beträchtliche Verschiebungen verdecken.**
Die Kontrolle C mit festen Gewichten erreicht mit dem ursprünglichen Ausleser
nach zehn und nach 30 Minuten jeweils 35 von 48 Treffern. Nur 26 davon
stimmen an beiden Zeitpunkten. Neun frühe Treffer gehen verloren, neun kommen
hinzu. Auch bei festen Gewichten entwickeln sich die zellulären Zustände und
die kurzfristige Freisetzung weiter.

Über die elf Varianten fällt die Trefferzahl im Mittel von 30,36 auf 28,18
mit dem alten Ausleser und auf 28,55 bei neuer Kalibrierung. Die gepaarten
Tauschwerte betragen 0,163 und 0,292. **Ein systematischer Verlust des
Merkmals ist in dieser Entwicklungslinie nicht belegt.** Die Daten reichen
auch für eine Aussage über Gleichwertigkeit nicht aus.

## Welche Treffer wechseln?

Die letzte Spalte zählt frühe Treffer, die nach 30 Minuten bei fester Auslese
falsch und nach neuer Kalibrierung wieder richtig waren. Alle Verluste und
Zugewinne beziehen sich auf die ersten zehn Minuten. Die Rezeptorzeile
dient als Eingangskontrolle und fließt nicht ins Mittel ein.

| Variante | 10 min | 30 min fest | Verloren / neu | 30 min neu kalibriert | Verloren / neu | Wieder richtig |
|---|---:|---:|---:|---:|---:|---:|
| Rezeptoren | 42 | 38 | 9 / 5 | 42 | 3 / 3 | 7 |
| A | 28 | 24 | 13 / 9 | 24 | 15 / 11 | 13 |
| B | 31 | 28 | 10 / 7 | 31 | 8 / 8 | 5 |
| C | 35 | 35 | 9 / 9 | 32 | 12 / 9 | 1 |
| D | 29 | 24 | 14 / 9 | 22 | 16 / 9 | 7 |
| E | 28 | 24 | 11 / 7 | 27 | 13 / 12 | 6 |
| F | 29 | 31 | 10 / 12 | 25 | 14 / 10 | 1 |
| G | 33 | 25 | 15 / 7 | 31 | 13 / 11 | 8 |
| H | 33 | 34 | 8 / 9 | 32 | 12 / 11 | 2 |
| Cplain | 32 | 35 | 8 / 11 | 33 | 8 / 9 | 1 |
| Epos | 30 | 26 | 14 / 10 | 24 | 15 / 9 | 5 |
| Unveränderte Referenz | 26 | 24 | 19 / 17 | 33 | 3 / 10 | 16 |

- **G** fällt mit dem frühen Ausleser am stärksten ab. Er wählt für 21 von
  24 Bildpaaren beide Male links. Von den zehn zunächst vollständig gelösten
  Paaren bleibt keines vollständig richtig. Nach neuer Kalibrierung sind es
  fünf der ursprünglichen zehn. Der Rückgang um acht Treffer hat einen
  Tauschwert von 0,0574, relativ zur zeitgleichen Veränderung in C von 0,1531.
  **H** bleibt mit demselben Verfahren bei 34 nach zuvor 33 Treffern.
- Bei der **unveränderten Referenz** wählt der alte Ausleser immer links. Nach neuer
  Kalibrierung werden 16 der 19 verlorenen Treffer wieder richtig. Neun Paare
  verbessern sich im Saldo, keines verschlechtert sich. Für den Gewinn von
  neun Treffern bei gleichem neuronalem Zustand ergibt sich ein Tauschwert
  von 0,00391. Die 26 frühen Treffer allein geben kaum Evidenz für eine
  zunächst zuverlässig auslesbare Leistung.
- **A** verdeutlicht die Grenze der letzten Spalte. Die alte Auslese
  antwortet immer links, die neue immer rechts. So werden 13 frühe Treffer
  wieder richtig, obwohl keine der beiden späteren Auslesen die Seiten
  unterscheidet. Selbst bei den Rezeptoren wechseln Treffer. Veränderungen
  der Sensorkodierung, des Zugriffs und des Netzes bleiben mögliche Ursachen.

## Messung und Grenzen

Die [elf Varianten](INTRINSIC.md) stammen aus derselben Vorgeschichte.
Bei Fenster 14.853 und 38.853 erhielten eingefrorene Kopien identische
96 Hintergrundbilder. Die Auslese nutzte ausschließlich die Impulszahlen
der 256 Kernzellen im ersten 50-ms-Fenster. Sie verglich die Abstände zu den
beiden Klassenmitteln für die hellere Seite. Gleichstand zählt als rechts.
Die feste Auslese behielt die Mittel des jeweiligen Zweigs nach zehn Minuten.
Die neue Auslese berechnete sie auf denselben 24 Kalibrierpaaren aus
Abschnitt 2 am späteren Zustand. Dabei lernte nur der externe Ausleser.

Die 24 Testbilder aus Abschnitt 4 und ihre Varianten mit vertauschten Hälften
waren bis einschließlich Abschnitt 3 in keiner der beiden exakten
RGB-Orientierungen vorgekommen. Nach 30 Minuten gehörten die Originale zur
Erfahrung. Das ist eine Wiederholungsmessung. Der
[Transfertest auf Abschnitt 5](INTRINSIC.md#welche-information-bleibt-auf-neuen-bildern-zugänglich)
beantwortet eine andere Frage. Ein Trefferwechsel belegt für sich kein
Vergessen einer gelernten Regel.

Für jedes Bild werden die Trefferänderungen beider Orientierungen addiert.
Beim Vergleich mit C wird dessen Änderung je Bild abgezogen. Für den
Gesamtvergleich werden die Änderungen aller elf Varianten je Bild summiert.
Die zweiseitige Referenzverteilung umfasst alle 2²⁴ Vorzeichenkombinationen
der 24 Bildsummen. Dadurch zählen weder die beiden Orientierungen noch
die elf Varianten als unabhängige Wiederholungen. Ähnliche Szenen und
zeitliche Abhängigkeit bleiben möglich. Alle Tauschwerte sind explorativ
und ohne Korrektur für die zahlreichen Vergleiche.

## Reproduktion

Die [kompakten Entscheidungen](intrinsic-retention.json.gz) enthalten je
Bildpaar die Antworten für hellere linke und hellere rechte Seite in dieser
Reihenfolge. Eine Eins bedeutet links. Die [Auswertung](intrinsic_retention.py)
prüft die Übereinstimmung mit den archivierten Helligkeitswerten und
gepaarten Vergleichen für beide Altersstufen. Auswertung und Tests laufen
im Verzeichnis `research` ohne Gast und ohne native Programme.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_retention
OPENBLAS_NUM_THREADS=1 python3 -B -m unittest observatory.test_intrinsic_retention
```

Die vollständige Messung erfordert zusätzlich die lokalen Archive, Checkpoints
und die ursprüngliche Binärdatei `target/intrinsic-information/release/examples/line_information`.
Sie vergleicht alle Helligkeitskennzahlen der 22 eingefrorenen Beobachtungen
mit ihren Originalwerten und prüft gleiche Rezeptorantworten aller Varianten
pro Zeitpunkt. Das vorhandene Ergebnis wird auf Übereinstimmung geprüft.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_retention --collect ../../.nerva-runs/free01 target/intrinsic-pilot
```

Für den optionalen Vergleich von zehn mit 60 Minuten nach Abschluss der
Stundenmessung und Aktualisierung von `intrinsic-duration.json.gz` beim
Sammeln `--offset 74853 --last-segment PFAD_ZUR_VERSIEGELTEN_FORTSETZUNG`
ergänzen. Das Ergebnis heißt getrennt `intrinsic-retention-60.json.gz`.
Zur Auswertung dieses Ergebnisses genügt `--offset 74853`.
