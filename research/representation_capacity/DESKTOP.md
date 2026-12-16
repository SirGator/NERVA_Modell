# LR-0090-E · Transfer auf archivierte Debian-Aufnahmen

[Vorabplan](DESKTOP_PLAN.md) · [Rust-Ansteuerung](desktop.py) ·
[Gruppenergebnisse](desktop_results/groups.csv) ·
[Gepaarte Effekte](desktop_results/effects.csv)

## Was das Gewebe erhielt

Vier bereits in LR-0090-B verwendete Debian-Aufnahmefamilien
wurden mit zwei neuen Netzstarts gekreuzt. Je Familie gibt es
sechs Zustandsreferenzen und sechs getrennte Prüfaufnahmen.
Das ergibt je Variante 48 Prüfzuordnungen. Die Aufnahmefamilien
sind die Reizeinheiten, die sechs Bilder pro Gast und die beiden
Auswertungen derselben Bilder sind gruppierte Wiederholungen.

Die 1.280×800-RGB-Bilder wurden auf 8×8 bzw. 16×8
Blockmittelwerte reduziert. Im groben Raster entspricht ein
Block 160×100 Originalpixeln. Die feinere Probe halbiert
die Blockbreite. Ortsinformation innerhalb eines Blocks,
Texturen und andere Details unterhalb der Blockauflösung
gehen bei der Mittelung verloren. Jede Aufnahme speist viermal
dieselben RGB-Werte ein. Die Zeitcodierung entsteht in
der festen Kontrast-zu-Latenz-Transduktion und im Gewebe.
Sie entspricht einer codierten Standaufnahme.

Grobe Prüfsequenzen enthalten je 1.536 Rezeptorereignisse.
Bei 16×8 sind es 3.072, für echte wie duplizierte
feine Zellen. Grobe und duplizierte Bilder führen dieselbe
nominale Ladung. Die tatsächliche 16×8-Abtastung erhöht sie
in diesen Aufnahmen um 0,47 bis 1,03 normierte Einheiten
je vier Frames. Das Relay erhält in allen Varianten pro
Ereignis einen festen Puls von 1,125. Unterschiede der
tatsächlichen Relay-Dosis durch zusätzliche Ereignisse
gehören somit zum Versuchsaufbau. Je Cortex-Zielzelle
ist die projizierte Startgewichtsmasse in allen Armen 21.

Die Plastizität nutzte 64 synthetische Trainingsframes.
Die Desktopbilder wurden ausschließlich zur Prüfung
eingesetzt. Die Impulse, die mit Paar-STDP veränderten
Gewichte und die Auslese lassen sich unabhängig prüfen.
Die Zuordnung wird nach dem nativen Lauf aus den
beobachteten Spikes berechnet.

## Antwortcodes je Stufe

| Frontend | Stufe | Zuordnungen aus Spikezählung | Zuordnungen aus 250-µs-Zeitbins |
|---|---|---:|---:|
| 8×8 und dupliziertes 16×8, je | Sensor | 0/48 | 48/48 |
| 8×8 und dupliziertes 16×8, je | Relay | 48/48 | 48/48 |
| 8×8 und dupliziertes 16×8, je | Empfänger | 48/48 | 48/48 |
| Echtes 16×8 | Sensor | 0/48 | 48/48 |
| Echtes 16×8 | Relay | 48/48 | 48/48 |
| Echtes 16×8 | Empfänger | 48/48 | 48/48 |

Alle Sensorproben erzeugten Aktivität. Die Spikezählung
je Adresse ergab pro Aufnahmefamilie nur einen Code.
Die Zeitbins lieferten sechs unterschiedliche Codes. Auf
der Relay-Stufe blieben sechs unterschiedliche Codes auch
bei der Spikezählung erhalten. Bei der Empfängerbank
erfüllten Zählcodes in 11/48 groben und 0/48 feinen
Fällen zusätzlich den festen Ähnlichkeitsschnitt 0,85.
Die richtige Rangfolge kann also bei einem festen
Trennwert unzureichend sein.

## Cortex-Vergleich

| Arm | Startkonfiguration | Spikezählung eingefroren / plastisch | Zeitcode eingefroren / plastisch |
|---|---|---:|---:|
| A | 8×8, 24 Cortex-Zellen | 34/48 · 33/48 | 41/48 · 41/48 |
| C | 8×8, 96 Cortex-Zellen | 43/48 · 43/48 | 47/48 · 47/48 |
| D | 16×8 dupliziert, 96 Cortex-Zellen | 43/48 · 43/48 | 47/48 · 47/48 |
| D | 16×8 echt, 96 Cortex-Zellen | 47/48 · 47/48 | 47/48 · 47/48 |
| E | 16×8 echt, 96 Cortex-Zellen, räumliches Layout | 41/48 · 41/48 | 44/48 · 44/48 |
| F | 16×8 echt, 96 Cortex-Zellen, kontinuierliche Exposition | 41/48 · 43/48 | 44/48 · 44/48 |
| G | 16×8 echt, 384 Cortex-Zellen, kontinuierliche Exposition | 47/48 · 47/48 | 47/48 · 47/48 |

Die Tabellen zählen die erregenden Cortex-Zellen. Die
zugehörigen Hemmungszellen, Ports und tatsächlichen Kontakte
stehen im [Graphinventar](desktop_results/inventory.csv).
Jede Cortex-Probe war aktiv. Gegenüber A betrug der
Zähleffekt von C bei eingefrorenen Gewichten +18,8
Prozentpunkte, mit gepaartem 95-%-Intervall von 0 bis
+37,5. D mit echten Subzellen lag gegenüber dem
Duplikat in beiden Lernarmen um +8,3 Punkte vorn
[0 bis +25,0]. Der entsprechende Zeitcode lag in
beiden Varianten schon bei 47/48. In der größeren
Population G erfüllte der Zeitcode das feste
Trennkriterium in 30/48 eingefrorenen und
29/48 plastischen Fällen.

Der Zugewinn durch Plastizität in F lag bei +4,2
Prozentpunkten [0 bis +16,7]. In fünf der übrigen
Varianten blieb die Zahl richtiger Zuordnungen gleich.
Bei A ging eine Zuordnung verloren. Mit den zwei
Netzstarts bleibt ein robuster Lerngewinn offen.
Die Aufnahmefamilien und die Transduktion begrenzen
die Reichweite. Ein in der VM selbst lernender
Wahrnehmungs- und Handlungskreislauf wurde durch
dieses interaktionsfreie Replay noch nicht geprüft.

## Reproduktion

Die 32 nativen Zweitläufe ergaben dieselben Eingangs-
und vollständigen Ergebnishashes wie die erste Serie.
Das [Auswertungsarchiv](desktop_results/observations.json.gz)
enthält diese Hashes, die externen Messwerte je Stufe,
die Quellen und die Laufzeitmessungen. Die originalen
RGB-Dateien verbleiben im privaten Aufnahmeordner.

```bash
cd NERVA_Modell/research
export OPENBLAS_NUM_THREADS=1
python3 -B -m representation_capacity.desktop
cargo build --offline --locked --release --example representation_capacity -j 3
replay=$(mktemp -d ../../Messungen/representation-desktop-XXXXXXXX)
python3 -B -m representation_capacity.desktop \
    --captures ../../Messungen/LR-0090-B/captures --output "$replay/run"
python3 -B -m representation_capacity.desktop \
    --replay "$replay/run/observations.json.gz"
```
