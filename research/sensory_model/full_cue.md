# Auf das dritte Fragefragment warten

Mit `--full-cue` erhält jede Elektrode des ersten Sehfeldes
einen zweiten Weg zum gemeinsamen Auslöser. Eine hemmende
Zelle gibt den Eingang später mit umgekehrtem Vorzeichen
weiter. So klingt die Wirkung der frühen Störung vor Beginn
der Frage weitgehend ab. Der Bildspeicher erhält die einzelnen
Eingänge nach 330 µs. Bei der Freigabe soll das erste Zeichen
vollständig vorliegen und das zweite noch nicht eintreffen.

Diese Schaltung hat 1.065 Zellen und 22.880 Verbindungen bei
einem Sehfeld und laufender Gewichtsbegrenzung. Sie läuft
mit denselben NERVA-Zellen wie die [frühere Zeitregion](window.md).
Die beiden Leitungszeiten, die Stärke der Hemmung und die
Schwelle sind vorgegeben. Die Wahl der Bildposition, die
Vorhersage und die Bewegung lernen in den Übungen. Ein Eingang
enthält weder eine Bildnummer noch den Zeitpunkt des echten
Fragebeginns.

## Den gespeicherten Stand prüfen

Im Verzeichnis `research` nach dem [Build](README.md#direkt-ausprobieren)
ein neues Verzeichnis für das Modell verwenden.

~~~sh
p=$(mktemp -d)
python3 -B -S -m sensory_model train "$p/model" --full-cue --regional --seed 31440
python3 -B -S -m sensory_model sample wim --motion 111 > "$p/image.json"
for k in lead22 split22 abort1 abort2 lead23
do
    python3 -B -S -m sensory_model predict "$p/model" --input "$p/image.json" \
        --timing-test "$k" --show-timing
done
~~~

Bei diesem Start bedeutet Motor 1 das Zeichen i und Motor 3
das Zeichen m. Nach 96 Übungen soll die Frage w das erste
der beiden Zeichen auswählen. Wir prüfen die gemessenen
RGB-Änderungen in der Ansicht `bold` mit bewegtem Cursor.
Der Zeittest verändert die Eingänge zwischen der Vorstufe
und der Wahl des Zeichens. Alle übrigen Einstellungen und
die Modellgewichte bleiben zwischen den Abfragen gleich.

| Test | Frühe Eingänge | Auslösung in µs | Freigaben in µs | Motor |
|---|---|---:|---|---|
| lead22 | 22 auf einmal | 2.368 | 2.918, 5.318, 6.518 | 1 |
| split22 | 11 und 11 | 2.368 | 2.918, 5.318, 6.518 | 1 |
| abort1 | 22 und nur ein Fragefragment | keine | keine | still |
| abort2 | 22 und nur zwei Fragefragmente | keine | keine | still |
| lead23 | 23 auf einmal | 51 | 601, 3.001 | 3 |

Die Angabe `timing.input` enthält je Zeitpunkt die Mikrosekunden
und die Anzahl aktiver Elektroden im ersten Sehfeld.
`timing.trigger_us` ist der gemessene Auslösezeitpunkt oder
`null`. Unter `timing.released` stehen die Zeiten und Anzahlen,
die von dort tatsächlich die nachfolgenden Zellen erreichen.
Bei `lead22` treffen nach dem Vorimpuls elf, neun und vier
Frageelektroden bei 1.947, 2.123 und 2.318 µs ein. Bei
`lead23` werden zuerst 23 Elektroden der Störung weitergegeben.

## Verwendung in anderen Versuchen

`--full-cue` ist für `demo`, `train` und `memory` wählbar.
Es enthält die Einstellungen für verteilte Bilder und laufendes
Lernen. Der Befehl `learn` übernimmt die Schaltung vom Elternmodell.
Vorhandene Stände behalten ihre bisherige Zeitregion. Die
ortsabhängige Bewegungsvorhersage, zwei Sehfelder, die selektive
Ausgabe und das [Weiterlernen mit anderen Fragen](question_model.md)
bleiben kombinierbar.

Bei `--timing-test sweep22` wechseln die Vorimpulse zwischen
einer und 22 Elektroden. Die Abbrüche sind gezielte Einzeltests
mit `predict`. `--show-timing` ist auch bei früheren Modellen
mit Zeitregion verfügbar. Der [Versuchsplan](TIME_GATE_PLAN.md)
beschreibt den Vergleich mit zwei gleich großen Kontrollen.
Die [Ergebnisse auf 24 weiteren Starts](time_gate_confirmation.md)
zeigen die getrennte Wirkung von Hemmung und Leitungszeit.
Die gemessenen Grenzen hängen von der Zahl aktiver Elektroden
und den verwendeten Zeitabständen ab.
