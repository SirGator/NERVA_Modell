# Reale Bildfolgen in eine native Checkpoint-Kette übernehmen

Ein frischer netzloser Debian-Gast erhielt die gleiche
Blender-Erscheinung wie die [frühere Live-Vorhersage](../step_live/README.md).
Die äußere Tastenbindung vertauschte die beiden Rechtswirkungen.
Der bereits erworbene Kohorten-Zustand begann bei Episode 96.
Die zuvor festgelegte Folge gab beide Rechtsports jeweils viermal
aus. Die beiden Linksports behielten ihre ursprüngliche Wirkung.
[Vorabplan](PLAN.md) · [Prüfprotokoll](results/summary.json)

Alle acht real quittierten Erlebnisse wurden in den nativen
Zustand übernommen. Die gespeicherten Zustände schritten einzeln
von Episode **96 auf 104** fort. Der Host meldete insgesamt
**431 Gewichtsänderungen** und **208 lokale Bestätigungsankünfte**.
Der jeweilige Vorhersageeintrag lag **3,546 bis 4,178 ms** vor
der Auslösung der physischen Taste dauerhaft im Protokoll.

| Eingefrorene Probe | Summe der beiden schnellen Spikeanteile vor dem Erwerb | Nach acht neuen Erfahrungen |
| --- | ---: | ---: |
| Rechts, Port 0 | 0 | 87⁄163 |
| Rechts, Port 3 | 2977⁄2914 | 12⁄31 |
| Links, Port 2 | 0 | 0 |
| Links, Port 1 | 3011⁄2860 | 3011⁄2860 |

Die rechte Rangfolge kehrte sich erstmals nach sechs neuen
Erfahrungen um. Auf den wieder aufgenommenen Eingängen am
Ende blieb die neue Rangfolge erhalten. Alle acht rechten
Vorgeschichten hatten dieselben vollständigen tonischen A/B-Impulse.
Bei der linken Kontrolle stimmten die vollständigen Tonikfolgen
von Anfang, gespeicherter Gegenprobe und erneuter Live-Aufnahme
überein. Die linken Feldanteile behielten ihre ursprüngliche Reihenfolge.

Der tatsächlich ausgelöste Port 0 verschob die Schwerpunkte der
nahen und fernen Fläche um 66,32 und 33,20 px. Bei Port 3 betrugen
die Verschiebungsbeträge 44,32 und 22,13 px. Damit kehrte sich
gezielt die native Vorhersageordnung der beiden rechten Wirkungen
in diesem Umfeld um.

## Reihenfolge und Abgrenzung

Jede Probe für beide rechten Motorports verwendete nur die aktuellen
Bilder A und B und den letzten gespeicherten Zustand. Erst nach
Speicherung dieser Probe wurde die vorab festgelegte Taste gesendet.
Der Erwerbsaufruf erhielt anschließend das tatsächliche C-Bild über
den ursprünglichen 32×20-Sensor und die bestätigte logische
Motorport-Kennung. Er schrieb eine neue Checkpoint-Datei. Ein
separater Prozess lud diese Datei für die nächste Vorhersage.

Eine gemeldete Gewichtsänderung kann auf eine frühere lokale
Bestätigung reagieren. Ihr Zeitstempel allein ordnet die Änderung
deshalb keiner einzelnen neu eingetroffenen Wirkung zu. Das Modell
erhielt den aufgetretenen sensorischen Reiz, keinen Hinweis auf
die vertauschte Tastenbindung. Die Stichprobe betrifft ein bekanntes
Präfix, eine Tiefenanordnung und einen einzelnen Gastlauf. Die
Tastenauswahl war im Ablauf vorgegeben.

## Wiederholung

Der Gegencheck liest erneut alle privaten Vollbilder und ihre
Tastenquittungen, spielt die acht native Erwerbsschritte sowie die
eingefrorenen Vergleichsproben erneut ab und vergleicht die
Checkpoint-Dateien über ihre Prüfsummen. Die vollständige
Wiederholung ergab dieselben nativen Antworten und dieselben
acht gespeicherten Zustände. Die SHA-256 des
öffentlichen Protokolls lautet
`2e45bb5d6ee3c81a304fc44a0ea0e6c809059ba1b215c09b4098be534cdd40e2`.
Das Protokoll enthält die Zählungen der Gewichtsänderungen, die Ergebnisse der
sichtbaren Feldproben und Bild-/Zustandsprüfsummen. Vollständige
Reizströme, private Bilder und Checkpoint-Dateien verbleiben im
Versuchsverzeichnis.

```bash
module=action_effect.active_blender.debian_viewport.parallax.step_live_learning
python3 -B -m "$module.study" verify --private "$PRIVATE" --scene "$SCENE" \
  --sensor "$FINE_SENSOR" --binary "$CHECKPOINT_HOST" --checkpoint "$CHECKPOINT"
```

Der Befehl läuft ab `NERVA_Modell/research`. `SCENE` verweist auf
die linke Tiefenanordnung der physischen Bestätigungsaufnahme.
`CHECKPOINT` und `CHECKPOINT_HOST` sind die gepinnten Artefakte des
[Kaltstartversuchs](../FORECAST_RESTART.md), `FINE_SENSOR` dessen
bereits verwendeter 32×20-Vollbildsensor. Für einen neuen echten
Gastlauf dienen `capture`, ein neues privates Verzeichnis und ein
neuer `--output`-Pfad.
