# Live-Vorhersage vor dem zweiten Tastendruck

Der vorhandene Kohorten-Checkpoint ordnete die Schrittweiten in
**beiden physisch ausgeführten Vergleichspaaren** richtig. Die
Vorgeschichten A und B waren innerhalb jedes Paars bytegleich und
hatten dieselben vollständigen 32×20-Impulsfolgen. Auch in allen vier
Vergleichen mit demselben Live-Präfix im jeweiligen Checkpoint-Aufruf
erzeugte der längere Motorzweig den höheren Wert. Bild C traf jeweils
erst nach der festgelegten realen Tastenausführung ein. In sämtlichen
acht nativen Proben blieben sensorische Ergebnisereignisse und
Gewichtsänderungen aus. [Vorabplan](PLAN.md) · [Messdaten](results/evidence.json.gz)

| Richtung der Kamera | Summe der schnellen Anteile für kurzen / langen Motorzweig | Tatsächliche Verschiebung nah / fern bei 0,20 | Tatsächliche Verschiebung nah / fern bei 0,30 |
| --- | ---: | ---: | ---: |
| Rechts | 0 / 2977⁄2914 | 44,32 / 22,13 px | 66,32 / 33,20 px |
| Links | 0 / 3011⁄2860 | 44,00 / 21,70 px | 66,00 / 32,67 px |

Der Wert summiert je sichtbarer Fläche den Anteil schneller Feldspikes
an allen Feldspikes passenden Vorzeichens. Jede der beiden
Flächenantworten kann bis zu eins beitragen. Die externen Aperturen
verwenden nur das bereits sichtbare Bild B. Die tatsächlichen C-Bilder
erzeugten in beiden Paaren unterschiedliche Feinimpulse. Die
Optikprüfung bestätigte alle vier gemessenen Verschiebungen.

## Physische Reihenfolge

Ein frischer Debian-Gast erhielt 21 quittierte Tasten und vier
Wartefenster im unveränderten Anfang der Chronologie von
[`confirmation/near_left`](../step_confirmation/README.md).
Die Netzwerkkarte war deaktiviert und beide Medien waren
schreibgeschützt. Jeder der vier Kaltstarts stellte denselben
Checkpoint nach 96 Erwerbsepisoden wieder her. Der Host erhielt nur A,
B und zwei Motorport-Kennungen, ohne Training und mit
`c: null`. Die frühere Bestätigungsregel im Checkpoint blieb aktiv
konfiguriert. In diesen eingefrorenen Proben erhielt sie keine neuen
Erfahrungen.

Die vier nativen Antworten lagen **14,338 bis 17,972 ms** vor
dem Eintritt in die physische Tastenfunktion vor. Der Schreibaufruf
samt `fsync` des privaten Protokolls war **3,733 bis 4,369 ms** vorher
abgeschlossen. Diese Spannen sind Abstände zwischen protokollierter
Antwort, lokaler Speicherung und Tastenauslösung. Die Netzlatenz im
simulierten Vorhersagefenster ist eine andere Messgröße.

Der Ablauf legte alle tatsächlichen Tasten vorab fest. Die Proben
prüfen die zeitliche Reihenfolge und die Unterscheidung zweier
Schrittweiten in vorhandenen Gewichten an einer bekannten
Erscheinungsfamilie. Die vier physischen Gelegenheiten stammen aus
demselben Gastlauf.

## Exakte Wiederholung

Die SHA-256 der öffentlichen Daten lautet
`1a96b8ecd30afbd01c49b356c0f2e302ed542bd4ef4106d94763ec15331cc9e9`.
Das Archiv enthält die tatsächlich eingespeisten Impulse,
SHA-256-Prüfsummen der nativen Antworten,
Feldspike-Zählungen, Optikmaße und Gerätequittungen. Das private
Protokoll hält zusätzlich die vollständigen nativen Antworten und
RGB-Aufnahmen fest. Der Checkpoint wurde über den
[veröffentlichten Kaltstartversuch](../FORECAST_RESTART.md) erzeugt.

Der Gegencheck liest erneut A, B und C aus den privaten Bilddateien,
führt alle vier Kaltstarts nochmals aus und vergleicht Impulse,
native Antworten, optische Messungen, Quittungen und Archiv. Die
ursprüngliche Abfolge der Tasteneingaben wird dabei nur gelesen.

```bash
module=action_effect.active_blender.debian_viewport.parallax.step_live
python3 -B -m "$module.study" verify --private "$PRIVATE" --scene "$SCENE" \
  --sensor "$FINE_SENSOR" --binary "$CHECKPOINT_HOST" --checkpoint "$CHECKPOINT"
```

Ab `NERVA_Modell/research`: `SCENE` enthält die drei gepinnten
Szenen- und Mediendateien der linken Tiefenanordnung aus der physischen
Bestätigungsaufnahme. `FINE_SENSOR` bezeichnet deren Feinrasterprogramm.
`PRIVATE` ist der private Gastlauf. Für eine neue physische Wiederholung
wählt man `capture`, ein neues privates Verzeichnis und einen neuen
`--archive`-Pfad. Zeitmessungen können sich zwischen Gastläufen ändern.
