# Gleichmäßige Schwellen nach LR-0090-B

[Vorabplan](PLAN.md) · [Rust-Versuch](../examples/uniform_threshold.rs) ·
[Zell- und Synapsenbudget in LR-0090-B](../LR-0090-B.md)

## Kontrollarme

Wir verwendeten die 60 archivierten Netz- und Reizpaare von
LR-0090-B. Die neue Messung erhielt dieselben Rezeptorimpulse.
Eine Variante ersetzte die lokalen Grundschwellen in O durch
ihren Mittelwert, berechnet nach Exposition und Pause.
Dabei blieben die übrigen neuronalen Zustände des lokalen
Arms bis zum Eingriff erhalten. Die zweite Variante
erhielt von Anfang an eine Grundschwelle von 0,73 und
verwendete ausschließlich die schnelle Anpassung nach Spikes.
Dieser Festwert wurde aus der Raster-Auswahl von LR-0090-B
bestimmt. Das gleiche Experiment prüfte Hemmung des
eigenen Pools und des Nachbarpools.

Die beiden Kontrollen nutzen jeweils 1.248 Zellen und
3.456 aktive Synapsen. Afferente Spikezeiten und
Synapsenankünfte stimmen mit den Referenzen überein.
Die Grundschwellen und Spuren der lokal lernenden O-Zellen
wurden im neuen Rust-Versuch erneut berechnet und gegen
die ursprünglichen Werte geprüft. Die ursprünglichen
schnellen, lokalen und umgeordneten Antwortdaten sind
die Bezugswerte.

## Ergebnisse

| Schwacher Reiz | Hemmung | Konkurrenz | Schnell | Lokal | Mittelwert | Festwert 0,73 |
|---|---|---|---:|---:|---:|---:|
| Debian | Eigener Pool | Nein | 0/144 | 144/144 | 144/144 | 144/144 |
| Debian | Eigener Pool | Ja | 133/144 | 144/144 | 144/144 | 144/144 |
| Debian | Nachbarpool | Nein | 0/144 | 144/144 | 144/144 | 144/144 |
| Debian | Nachbarpool | Ja | 127/144 | 144/144 | 144/144 | 144/144 |
| Raster | Eigener Pool | Nein | 0/144 | 141/144 | 143/144 | 143/144 |
| Raster | Eigener Pool | Ja | 73/144 | 126/144 | 139/144 | 139/144 |
| Raster | Nachbarpool | Nein | 0/144 | 144/144 | 144/144 | 144/144 |
| Raster | Nachbarpool | Ja | 117/144 | 131/144 | 129/144 | 129/144 |

Die einheitlichen Grundschwellen reproduzierten den Zugang zu den
schwachen Debian-Signalen. Alle Reizproben mit einheitlichen Schwellen
blieben vom jeweiligen Leerreiz unterscheidbar. Leere Reize ohne
Hintergrund blieben in allen Fällen stumm. Für schwache Rasterreize
mit Nachbarhemmung unter Konkurrenz verfehlten beide einheitlichen
Arme die vorab festgelegte Verlusttoleranz. Die Differenz zur
lokalen Regel betrug −1,39 Prozentpunkte mit gepaartem
95-%-Intervall von −13,89 bis +9,72. In den übrigen sieben
Gruppen lagen beide unteren Grenzen über −5 Prozentpunkten.

Mit Konkurrenz blieb das feste Kosinus-Trennkriterium für schwache
Debian-Reize in allen Armen bei 0/144. Die Festwertkontrolle
erzeugte beim Hintergrund allein im eigenen Pool 6.044 Spikes
über 24 Netz- und Aufnahmepaare. Der lokal gelernte Arm erzeugte
4.983 Spikes. Die einheitliche Absenkung reicht in diesem Replay
für die gleiche Rangfolge. Die feinere Trennung unter Konkurrenz
und die Übertragbarkeit auf neue Hintergründe bleiben offen.

Die 60 nativen Replays lieferten in beiden Wiederholungen dieselben
Ergebnishashes und Kennwerte. Die Netze und Reizbelegungen
stammen aus derselben Bestätigungsserie wie LR-0090-B.

## Reproduktion

```bash
cd NERVA_Modell/research
bash uniform_threshold/verify.sh
```

[Gruppenergebnisse](results/groups.csv) und [gepaarte
Effekte](results/effects.csv) werden aus dem kompakten
[Messarchiv](results/observations.json.gz) erzeugt. Das
Archiv enthält die Kennwerte einzelner Proben,
Eingangs- und Ergebnishashes und die gemessenen Kosten.
Der vollständige Reizstrom liegt in den privaten
LR-0090-B-Originalarchiven. Für eine native Wiederholung
mit diesen Archiven kann ein neuer Ausgabeordner verwendet
werden.

```bash
export OPENBLAS_NUM_THREADS=1
cargo build --offline --locked --release --example uniform_threshold
replay=$(mktemp -d ../../Messungen/uniform-threshold-XXXXXXXX)
python3 -B -m uniform_threshold.study \
    --origin ../../Messungen/LR-0090-B/confirm --output "$replay/run"
python3 -B -m uniform_threshold.study --replay "$replay/run/observations.json.gz"
```
