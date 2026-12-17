# Aktionsabhängige Vorhersage an lokalen Bewegungsfeldern

Nach drei synthetischen Darbietungen je Motorgruppe prognostizierte das Gewebe
jeweils zehn lokale Bewegungskorrespondenzen bei 20,2 ms. Dieselben ersten
beiden Bilder ergaben bei der anderen bestätigten Motorgruppe das umgekehrte
Vorzeichen. Beide Proben erzeugten je sechs native Spikes in schnellen und
in langsamen Feldern. Bei weggelassenem drittem Bild waren die Prognosen
und die frühen Feldspikes identisch. Nur in der Probe mit dem dritten Bild
folgten zehn tatsächliche Bestätigungsankünfte. [Vorabplan](PLAN.md)

Die einzelnen Unterbrechungen der vorherigen Korrespondenz, des aktuellen
`B`-Ankers und des Motorwegs beseitigten alle frühen Antworten bei erhaltener
Motorkopie und tatsächlicher Bildantwort. Beide Erwerbskontrollen blieben
früh stumm. Die eingefrorene Kontrolle verarbeitete alle sensorischen
Beobachtungen. Die zweite Kontrolle lernte ohne zugestellten
Bestätigungskontakt und erhielt ihn für die anschließende gefrorene Probe
wieder. Die Bedingungen verwenden je 132.650 Zellen, 422.276 Kontakte und
40 Ortsfelder.

Das Modell verwendet feste räumliche Adressen und vorhandene Offsetzeichen.
Die Zuordnung der Motorgruppe und des früheren Versatzes zu einem möglichen
Folgeversatz entsteht aus lokalen Kontaktänderungen. Die festen
Laufzeiten, die gemessene Leistung auf den synthetischen Streifen und die
spätere geometrische Verallgemeinerung sind jeweils eigenständig zu prüfen.

## Rust-Host

Der Host liest einen JSON-Auftrag mit `training` und `probes`. Jede Liste
enthält Objekte mit `a`, `b`, `c` und `motor`. Ein Bild ist eine geordnete
Liste `[Mikrosekunden, signierte Rezeptoradresse]`. In einer Probe steht
`c: null` für ein zurückgehaltenes drittes Bild. `motor` ist `0`, `1` oder
`null`. Die optionalen Erwerbsbedingungen `intact`, `frozen` und
`cut_receipt` stehen unter `control`. Jede Probe darf mit `cut` einen
einzelnen Eingang abklemmen. Die Modi dafür sind `none`, `prior`, `anchor`
und `copy`.

Die Antwort enthält `cells`, `contacts`, `regions`, `control` sowie einen
Datensatz je Erwerb und Probe. `prefix`, `forecast` und `outcome` zeigen
lokale Spikes als `{time_us, x, y, channel, dx}`. `prefix_fields`, `early`
und `late` enthalten je die nativen `fast`- und `slow`-Feldspikes als
`{time_us, x, y, direction}`. `copies`, `gate_count`, `receipt_count`
und `weight_changes` protokollieren die tatsächlichen Motorimpulse,
Koinzidenzen, Bestätigungen und Gewichtsänderungen. In der Probe bleiben die
Gewichte eingefroren. Jede Probe erhält eine Kopie desselben Endzustands.

Ab `NERVA_Modell`, mit `NERVA` als benachbartem Repository:

```bash
crate=research/action_effect/active_blender/local_motion/parallax_forecast/Cargo.toml
cargo test --offline --locked --release --manifest-path "$crate"
cargo build --offline --locked --release --manifest-path "$crate"
```
