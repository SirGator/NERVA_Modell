# Zeitlich gestaffelte Übertragung zu lokalen Bewegungsfeldern

Im synthetischen Test erhielten die schnellen und langsamen Felder je 36
erregende und 36 hemmende Ankünfte. Die Staffelung erhielt alle 36 erregenden
Impulse je Klasse als Feldspikes. Die gleich starke Simultankontrolle und die
bisherige Schaltung gaben je zwei Feldspikes weiter. Alle drei Varianten
verwendeten 74.087 Zellen, 142.532 Kontakte und dieselben 40 Ortsfelder.
[Vorabplan](RELAY_PLAN.md)

| Weiterleitung | Lokale Bewegungsspikes | Spikes in schnellen Feldern | Spikes in langsamen Feldern |
| --- | ---: | ---: | ---: |
| Bisherige Schaltung | 60 | 2 | 2 |
| Gleich starke Simultankontrolle | 60 | 2 | 2 |
| Lokale Staffelung | 60 | 36 | 36 |

Die Simultankontrolle belegte je Klasse zwei Feld-Zeit-Bündel, mit bis zu
30 erregenden Ankünften in einem Bündel. Bei der Staffelung fiel höchstens
eine erregende Ankunft pro Feld, Richtung und Zeitpunkt an. Die geänderten
Zeitpunkte entstehen durch feste Laufzeiten bestehender Kontakte. Jede
Korrespondenz erhält in ihrem Feld eine Phase anhand ihres örtlichen
Mittelpunkts, ihrer Rasterzeile und ihres signierten Kanals. Die Ankunft
der hemmenden Kopie folgt derselben Phase. In diesem Versuch ist die
Schaltung eine feste Übertragungsbedingung. Die Feldantwort misst die
verfügbare Bewegungsinformation in den getesteten Reizen.

## Native Eingabe und Messung

Der bisherige Job `{"mode":"intact","pairs":[…]}` behält sein Schema. Das
optionale Feld `relay` akzeptiert `legacy`, `simultaneous` oder `serial`.
Die Schnitte behalten ihre bisherige Bedeutung. In den beiden neuen Armen
enthält jeder Versuch `pool_audit.fast` und `pool_audit.slow` mit den
nativen Ankunftszahlen je `(x,y,direction)`. `excitation_times` zählt die
verschiedenen erregenden Ankunftszeitpunkte und `peak_excitatory_batch`
die größte Zahl erregender Ankünfte zu einem Zeitpunkt. Die Feldausgaben
`fast` und `slow` listen weiterhin alle emittierten Spikes mit Mikrosekunden
und können mehrere Spikes derselben Feldzelle enthalten. Die späteren
gemeinsamen Meldungen haben ihre alten Dynamiken. Sie können zeitgleiche
Spikes verschiedener Felder zu einer Antwort zusammenfassen.

Der synthetische Test verwendet zwei Teilstreifen mit je fünf Rasterzeilen
und sechs Rezeptorkanälen. Ein Streifen verschiebt sich um zwei Rasterplätze
nach rechts und der andere um einen. Der Vergleich prüft gleich gebliebene
vorgelagerte Aktivität, Ankunftszahlen und Budgets. Ob die weitergegebenen
Spikes bei neuen physischen Szenen eine räumliche Bewegungsordnung erhalten,
wird mit den physischen Aufnahmen separat gemessen.

```bash
cargo test --locked --release --manifest-path research/action_effect/active_blender/local_motion/downstream/Cargo.toml
```
