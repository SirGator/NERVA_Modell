# LR-0090-H · Erwerb einer Handlung und ihrer Wirkung

In einer nativen Miniwelt lernte NERVA, welche Lampe
eine ausgelöste Handlung umschaltet. Bei festem
Hintergrund erreichte es in beiden unabhängigen
Serien **24/24 strenge Abrufsitzungen**. Die
kontextabhängige Variante erreichte 5/24 bzw. 3/24
und verfehlte die vorab festgelegte Schwelle.

[Vorabplan](PLAN.md) · [Ergebnistabelle](results/summary.csv) ·
[Gepaarte Effekte](results/effects.csv) ·
[Versuchsarchiv](results/observations.json.gz)

## Was tatsächlich ausgeführt wurde

Ein technischer Impuls veranlasst eine der beiden
Motorgruppen zu feuern. Ausschließlich ihre
tatsächlichen nativen Spikes schalten in der
Miniwelt eine Lampe um. Motorzellen senden
zugleich eine Kopie über native Synapsen.
Die bei konstanter Kopielaufzeit gemeinsam mit
dem Hintergrund aktiven Relais können durch
Pair-STDP einen Zusammenhang zur späteren
sensorischen Antwort entwickeln. Die Miniwelt liefert
das Umschalten als separaten sensorischen Reiz.

In der Messung existiert eine unabhängige Kopie von
Miniwelt und Netz. Die tatsächliche Motorentladung
schaltet weiterhin die Lampe. Der experimentelle
Host unterdrückt jedoch die sensorische
Rückmeldung vollständig. Die gemessene neuronale
Vorwegnahme liegt zwischen 1,15 ms und knapp
1,60 ms nach der Motorentladung, vor der normalen
Rückmeldung. Die 208 Zellen, 5.648 aktiven Kontakte
und Netzgruppen bleiben in sämtlichen Armen identisch.
Der Graph erhält ausschließlich physische Pulse.
Die Entscheidung des externen Beobachters fließt
in keine Lernregel ein.

## Ergebnisse auf je 24 gepaarten Starts

| Strenges Kriterium | Fester Hintergrund I / II | Kontextabhängig I / II |
| --- | ---: | ---: |
| Vor der Exposition | 0/24 / 0/24 | 0/24 / 0/24 |
| Gelernt | **24/24 / 24/24** | 5/24 / 3/24 |
| Eingefroren | 0/24 / 0/24 | 0/24 / 0/24 |
| Kopie beim Erwerb um 10 ms verschoben | 0/24 / 0/24 | 0/24 / 0/24 |
| Kopie nur beim Abruf um 10 ms verschoben | 0/24 / 0/24 | 0/24 / 0/24 |
| Lernend mit physisch umgekehrter Zuordnung | 24/24 / 24/24 | 5/24 / 2/24 |
| Beide getrennt erworbenen, gegenläufigen Zuordnungen | 24/24 / 24/24 | 5/24 / 2/24 |

Bei festem Hintergrund betrug der gepaarte Vorteil
gegenüber Einfrieren sowie beiden Unterbrechungen
der Kopie in beiden Serien 100 Prozentpunkte.
Alle Resamples der gekreuzt gepaarten
95-%-Intervalle ergaben denselben Wert. Die
eigenständige Wirkung des Kopiewegs folgt in
diesem Versuch aus der Abrufunterbrechung auf
dem bereits gelernten Zustand bei gleicher
tatsächlicher Handlung.

Beim Wechsel der physischen Zuordnung in
der Umwelt wechselte die gelernte Antwort
bei unverändertem Startgraphen. Der Vergleich
verwendet getrennte Erwerbsverläufe und
prüft deshalb keine nachträgliche Umkehr
bereits erworbener Zusammenhänge. Im Arm mit
verspäteter Kopie beim Erwerb wurde die kurze
Laufzeit zum Probeabruf wiederhergestellt.

In der Kontextprobe wechselt für dieselbe
Motorgruppe die umgeschaltete Lampe mit
dem physischen Kontext. Die beiden lernenden
Serien erzielten 70/96 und 63/96 richtige
Einzelantworten. Die restlichen Proben der
normal lernenden Arme blieben im Auslesefenster
stumm. In isolierten Kontext-, Motor- und
Leerproben trat in keinem Arm ein sensorischer
Ausgabespike auf. Die unvollständige Abdeckung
aller vier Kontext-Handlungs-Paare verfehlte
das gemeinsame Kriterium. Die gepaarten
Kontextvorteile gegenüber Frozen und
versetzter Kopie von 20,8 bzw. 12,5
Prozentpunkten hatten jeweils eine untere
95-%-Intervallgrenze von null.

Die Befunde betreffen physisch ausgeführte,
technisch ausgelöste Handlungen und zwei
einfache sensorische Wirkungen. Die
Exposition umfasste 18.432 tatsächliche
Lampenumschaltungen über alle Arme.
Freie Aktionserzeugung, RGB-Reize und
kontinuierliches interaktives Lernen in
Debian erfordern jeweils eigene Tests.
Der feste Hintergrund enthält auch in der
Handlungsprobe einen konstanten Eingang.
Er ist eine experimentelle Bedingung für
den nativen Relaismechanismus.

## Reproduktion

Aus `NERVA_Modell/research` ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
cargo test --locked --offline --example action_effect -j 3
cargo build --locked --offline --release --example action_effect -j 3
python3 -B -m action_effect.study verify
python3 -B -m action_effect.study replay
```

Der [Rust-Host](../examples/action_effect.rs) prüft
die aufgenommenen Motor-Spikes, den Kopieweg und
die physischen Zustandswechsel. Das Archiv enthält
die nativen Ausgabeprüfsummen und alle
Probeantworten. Das Replay vergleicht 384
vollständige native Historien.
