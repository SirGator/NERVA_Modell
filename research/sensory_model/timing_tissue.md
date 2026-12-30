# Hemisphären im gespeicherten Modell vergleichen

Was hat sich durch 96 zusätzliche Lichtreize verändert, wenn die
Antwort in jedem Fall richtig ist? Bei dieser Bildfolge meldet
das Modell immer Motor 1. Erst der Abbruch nach dem zweiten
Fragefragment zeigt, welche Schaltung die unvollständige Frage
an die Auswahl weitergibt.

## Ein Ausgangsmodell, drei Lernverläufe

Nach dem [Build](README.md#direkt-ausprobieren) im Verzeichnis
`research` ausführen. Die Befehle verwenden die mitgelieferten
RGB-Änderungen und schreiben alle Modellstände in ein neues
temporäres Verzeichnis.

~~~sh
p=$(mktemp -d)
python3 -B -S -m sensory_model train "$p/before" --timing-parts 4 --seed 31440 --regional
python3 -B -S -m sensory_model sample wim --motion 111 > "$p/image.json"
for mode in silent together split
do
    python3 -B -S -m sensory_model flashes "$p/before" "$p/$mode" --mode "$mode"
    for test in lead22 abort2 split22
    do
        python3 -B -S -m sensory_model predict "$p/$mode" --input "$p/image.json" \
            --timing-test "$test" --show-timing
    done
done
~~~

`train` übt 96 Beispiele mit Rückmeldung. Für `flashes` werden
anschließend 96 Mal je 20 Elektroden des ersten Sehfeldes
zufällig und ohne Wiederholung innerhalb eines Reizes ausgewählt.
Die Auswahl hängt nur von Startnummer und Reiznummer ab. In
`together` kommen alle 20 Impulse gleichzeitig, in `split` die
ersten zehn und 180 µs später die übrigen zehn. `silent` lässt
dieselbe Anzahl Episoden ohne externe Reize verstreichen.
Keine der drei Folgen enthält eine Bewegungsanweisung. Ein
erneuter Aufruf mit demselben Start wiederholt dieselben Muster.

| Anschluss an die 96 Übungen | Geänderte Eingangskontakte | Geänderte innere Kontakte | Auslösung bei lead22 | Bei Abbruch nach zwei Fragmenten |
|---|---:|---:|---:|---|
| silent | 0 | 0 | 2.173 µs | 20 Elektroden freigegeben |
| together | 3.038 | 1.529 | 2.173 µs | 20 Elektroden freigegeben |
| split | 3.038 | 2.950 | 2.368 µs | keine Freigabe |

Jede Gruppe hat 3.072 Kontakte. `contacts` zählt die unterschiedlichen
Kontakte, deren Gewicht sich geändert hat. `updates` zählt alle
gemessenen Gewichtsänderungen über die Episoden. Bei `split` sind
es innen 10.078. Vor dem Speichern prüft `flashes`, dass in dieser
Phase weder die Auswahl noch die Vorhersage oder die Motorik
neue Gewichte erhalten. Der Befehl lädt den neuen neuronalen Stand
zur Kontrolle und vergleicht alle fünf Gewichtsfelder.

## Was bedeutet die frühere Freigabe?

Beim Test `lead22` treffen 22 Störimpulse gleichzeitig ein.
Im Beispiel endet die dreiteilige Frage bei 2.318 µs. Das
Netz mit geteilten Übungsreizen löst 50 µs danach aus. Die
anderen beiden lösen bereits nach dem zweiten Fragment aus.
Bis zur Freigabe ist die vollständige Frage dann trotzdem
eingetroffen. Bei `abort2` fehlt das letzte Fragment. Alle drei
Modelle bleiben motorisch still. Zwei von ihnen geben jedoch
bei 2.723 µs schon 20 Elektroden an die nächste Region weiter.

Der Test `split22` teilt die 22 frühen Störimpulse in zwei Gruppen.
In diesem Beispiel lösen **alle drei** schon bei 2.173 µs aus.
Das Ergebnis für einen einzelnen Verlauf auf Start 31440 belegt
keine allgemeine Überlegenheit der geteilten Reize.
Die [Vorserie mit 22 Varianten](timing_pairs.md) zeigt auch,
wann dieselben Kontakte zu einer verspäteten Auslösung führen.

Die Anzeige `timing.tissue` gibt für jeden Zeitpunkt die Anzahl
feuernder Zellen der Zeitregion an. `timing.inhibitory_relays`
zählt die aktiven hemmenden Zellen. `trigger_us` und `released`
zeigen getrennt die Auslösung und die tatsächliche Weitergabe.

## Was man verändern kann

Bei `train`, `demo` und `memory` aktiviert `--timing-parts` die
experimentelle Schaltung. Die Auswahl der Hemisphären betrifft
die 384 erregenden Zellen der Zeitregion. Jede erhält acht
Verbindungen aus dem ersten Sehfeld und acht aus diesem Gewebe.
Je zwei benachbarte Zellen versorgen eine von 192 hemmenden
Zellen. Diese leiten an sechs gemeinsame Auslöser weiter.
Der gesamte Weg von der erregenden Zeitregion bis zur Hemmung
des Auslösers dauert 900 µs.

| Option | Werte | Bedeutung |
|---|---|---|
| `--timing-parts` | 1, 2, 3, 4, 6, 8, 16 | Anzahl gleich großer Hemisphären |
| `--timing-bridges` | 0 bis 4 | Anteil der acht inneren Eingänge aus Nachbarhemisphären als Anzahl, normalerweise 2, bei einer Hemisphäre immer 0 |
| `--timing-shape` | mixed, layers, clusters | gemischte Verbindungen, vier Schichten oder zwei Zellgruppen pro Hemisphäre |
| `--timing-learning` | both, input, inner, fixed | beide Kontaktgruppen lernen, nur Eingänge, nur innere Kontakte oder keine der beiden |
| `--timing-gain` | 0.1, 0.12, 0.13 | Gewicht jedes hemmenden Kontakts am Auslöser |

Die erste Angabe der letzten drei Zeilen ist jeweils die
Voreinstellung. Bei einem Sehfeld umfasst das Modell 1.513
Zellen und 29.664 Kontakte. Die feste [Hemmung pro Elektrode](full_cue.md)
ist als `--full-cue` separat wählbar. Beide Varianten schließen
die längere Leitung zum Bildspeicher und laufendes Lernen ein.

`learn` übernimmt die Aufteilung, die Gewichte und alle weiteren
Schalter des gespeicherten Modells. Alle drei Modellstände von
oben bleiben dabei erhalten.

~~~sh
python3 -B -S -m sensory_model lessons --blocks 1 --offset 2 --seed 31440 | \
    python3 -B -S -m sensory_model learn "$p/split" "$p/more"
~~~

## Den Ort der erlernten Gewichte prüfen

Nach den drei Lichtversuchen lässt sich die Zuordnung der
Gewichte auf einzelnen Kopien ändern. Der Befehl erzeugt für
jede Eingabe die normale Antwort und unter `probe.answer`
die Antwort auf der veränderten Kopie. Beide verwenden dieselben
Elektroden des ersten Bildes. Die Eingriffe sind einzeln mit
`predict` ohne `--selective` und ohne Schwellenprobe verfügbar.

~~~sh
for plan in unchanged rotate_input rotate_inner mean_both global reset_inner
do
    python3 -B -S -m sensory_model predict "$p/split" --input "$p/image.json" \
        --timing-test lead22 --show-timing --timing-probe "$plan"
done
~~~

Im obigen Beispiel löst die unveränderte Schaltung bei 2.368 µs
aus. `rotate_input` verteilt die acht Eingangsgewichte jeder
Zelle neu. Die Zelle behält alle acht Werte. 3.066 Kontakte
wechseln ihr Gewicht und der gemeinsame Auslöser feuert bei
2.173 µs. Bei `rotate_inner` wechseln 2.682 innere Kontakte ihr
Gewicht. Hier bleibt es bei 2.368 µs. Auch das Mitteln der
inneren Gewichte je Zelle erhält in diesem Beispiel den Zeitpunkt.
Das Zurücksetzen derselben Gruppe auf die anfänglichen 0,04
zieht ihn dagegen vor. Der Motor bleibt in allen zehn Messungen
derselbe. Der [Versuchsplan](TIMING_WEIGHTS_PLAN.md) erklärt
die Vergleichsbedingungen und die Grenzen der Aussage.
In der [Auswertung aller acht Starts](timing_weights.md)
führt das Verschieben am Eingang zu 173 verlorenen und 29
neu rechtzeitigen Folgen. Innen sind es zwölf und acht.

[Schaltung](timing_tissue.py) · [Test an gespeicherten Modellen](test_timing_tissue.py) ·
[Versuch mit gleichen Zellzahlen](timing_pairs.py) · [Unabhängige Nachrechnung](audit_timing_pairs.py)
