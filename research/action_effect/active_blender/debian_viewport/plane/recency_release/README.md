# Getrennte Freigabe und später Wahlweg

Die getrennte Freigabe beseitigte die knappen Quoren im Replay. In beiden
Übergangstabellen lagen **0/384** intakte Entscheidungen unter 50 µs Abstand,
bei **0/384** Warteaktionen. In der früheren Rampenvariante waren es jeweils
**150/384** knappe Entscheidungen. Die vorab festgelegte Explorationsprüfung
blieb bei **0/6 Starts je Tabelle**. Die Zufallskontrolle erreichte mehr
Positionen, mehr neue Wege und mehr wirksame Bewegungen.

| Gruppe | Bewegungen je 384 | Besuchte Positionen, Summe über sechs Starts | Neue gerichtete Wege |
| --- | ---: | ---: | ---: |
| Intakte Freigabe | 223 | 43 | 59 |
| Kontextkontakte getrennt | 243 | 34 | 30 |
| Gewichte eingefroren | 12 | 18 | 6 |
| Gleichverteilung | 315 | 116 | 199 |

Die Werte gelten für beide Quellen. Über die 1.536 gepaarten Gelegenheiten
unterschieden sich die gewählten Tasten zwischen den Erfassungsreihen nie.
Die Bildprüfsummen an zusammengesetzten Übergängen konnten trotzdem
abweichen. Der vollständige tonische Impulszug und die Zuordnung der
nachfolgenden echten Wirkung blieben geprüft. Jede native Variante hatte
13.107 Zellen und 1.221.984 Kontakte.

## Kausalprobe

In jeder Tabelle änderte das Trennen der neuen Kontextkontakte die Quoren in
**30/36** und die Wahl in **17/36** gepaarten Proben. In allen 17 Fällen
mit geänderter Wahl wurde ein weiterhin verfügbarer später Wahlweg
beobachtet. Insgesamt wurden in jeder Tabelle 71 solche Anschlussantworten
gezählt. Bei Seed 95831, vorwärts, Gelegenheit 2, erreichte Links im intakten
Zustand ein spätes Quorum bei 35.001 µs und nach der isolierten Trennung ein
frühes bei 19.001 µs. Rechts blieb bei 19.081 µs. Dadurch wechselte die Wahl
von Rechts auf Links, während Vorbereitung, Vorhersage, vorangegangene
Aktionskopie und sensorische Spuren gleich blieben.

Alle 3.072 Quellübergänge, 2.304 freien nativen Quittungen,
576 Vorlauferfahrungen und 72 gepaarten Zustandskopien wurden geprüft. Die
48 Sitzungen und das Quellenmanifest wurden bytegenau reproduziert. Die
nachfolgende autoritative Wahl stimmte jeweils mit der intakten verworfenen
Kopie überein. Das trennt den Einfluss auf den Zeitpunkt der Freigabe von der
weiterhin offenen Verbesserung eigenständiger Exploration.

Der Replay verwendet dieselben physisch erfassten Blender-Übergänge aus zwei
Erfassungsreihen einer Szene. Die Wahl des Gewebes bestimmt, welche gemessene
Motorfolge anschließend eingespeist wird. An den vorgesehenen Stellen werden
aus demselben neuronalen Zustand zwei verworfene Proben ausgewertet. Nur die
neu gelernten Kontextkontakte sind in einer Probe getrennt. Das Gewebe erhält
weder Positionsdaten noch externe Bewertung. Die frühe Quorumregel für
Abstände unter 50 µs und der vorhandene späte Ausweichpfad bleiben bestehen.
[Versuchsplan](PLAN.md) · [Native Antworten](results/observations.json.gz) · [Ergebnisse](results/summary.json)

Die Vergleichswerte aus der Rampenvariante stammen von sechs anderen
Netzinitialisierungen. Die beiden Übergangstabellen wiederholen dieselbe
optische Szene. Die Wahl fand beim Replay im Simulator statt, die
physischen Bildpaare stammen aus den früheren Debian-Gästen.

## Wiederholung

Ab `NERVA_Modell/research`, mit dem geprüften nativen Release-Build und
einem leeren privaten Arbeitsverzeichnis. Der native Ausgangsstand und
der SHA256-Wert des eingesetzten Binärprogramms sind im Versuchsarchiv
hinterlegt.

```bash
module=action_effect.active_blender.debian_viewport.plane.recency_release
python3 -B -m "$module.study" verify --binary "$BINARY" \
  --sha256 b8f412c04bc4eb5814e639cd49918ad8ef93a27ced8b8ac3612dec41a8831612 \
  --cells 13107 --contacts 1221984 --jobs 6 --work "$PRIVATE"
python3 -B -m "$module.analysis" verify
```
