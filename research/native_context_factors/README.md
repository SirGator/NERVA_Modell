# C→D · Kontrollierte Diagnose von Dosis, Trägern und Zeit

[Vorabplan](PLAN.md) · [Messdaten](results/observations.json.gz) ·
[Faktortabelle](results/summary.csv) · [Gepaarte Effekte](results/effects.csv)

Der frühere [Anschlussversuch](../native_context_bridge/README.md)
leitete die aufgezeichneten Spikes visueller C-Ensembles über
feste Portzuordnungen an D weiter. In keinem gepaarten Fall
gelangen beide erwarteten Ausgaben. Die separate Diagnose
untersucht drei Einflussgrößen in synthetischen Kontextpulsen
auf demselben [nativen LR-0080-Rust-Graphen](../examples/link_learning.rs)
mit dem Abrufprotokoll von [LR-0090-D](../LR-0090-D.md).

In jeder Bedingung sind 256 Zellen und 16.384 aktive Kontakte
vorhanden. Pro Kontext werden 8, 16 oder 24 Adressen mit
je genau einem Puls angeregt. Zwei Kontexte können keine,
die Hälfte oder alle aktiven Adressen teilen. Zwischen
ihnen bleibt die Cue gleich. Bei zweiphasigen Reizen
liegen die Pulse gleichmäßig bei 15,5 und 16,5 ms. Die
Phase der gemeinsamen Adressen kann für beide Kontexte
gleich sein oder wechseln. Die gemessene Netzreaktion
entsteht durch lokale Pair-STDP. Die Auswertung außerhalb
des Graphen zählt die entstandenen Spikes.

## Beobachteter Abruf

Die Zahlen geben beidseitig richtige Sitzungen unter 24
gepaarten Netz- und Reizstarts an. Vor der Exposition
und in sämtlichen Frozen-Bedingungen lag dieser Wert bei 0/24.

| Kontextpulse | Trägerüberlappung | Synchron | Zweiphasig, gleiche Zuordnung | Zweiphasig, Phasen zwischen Kontexten vertauscht |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 0 % | 16/24 | 17/24 | 16/24 |
| 8 | 50 % | 3/24 | 5/24 | 5/24 |
| 8 | 100 % | 0/24 | 0/24 | 3/24 |
| 16 | 0 % | 24/24 | 24/24 | 23/24 |
| 16 | 50 % | 17/24 | 14/24 | 17/24 |
| 16 | 100 % | 0/24 | 0/24 | 9/24 |
| 24 | 0 % | 24/24 | 24/24 | 24/24 |
| 24 | 50 % | 17/24 | 17/24 | 18/24 |
| 24 | 100 % | 0/24 | 0/24 | 9/24 |

**Dosis und Träger.** Bei synchroner Anregung steigerte
die höhere Dosis den Abruf von 16/24 auf 24/24 mit
disjunkten Trägern, ein gepaarter Gewinn von 33,3
Prozentpunkten mit 95-%-Intervall [4,2 bis 66,7].
Bei 50 Prozent Überlappung plateauierte das Ergebnis
zwischen 16 und 24 Pulsen auf 17/24. Bei höheren
Dosen gingen Treffer häufig mit Ausgaben ohne Cue einher. Bei 24 Pulsen mit disjunkten Trägern
erreichte die strengere Prüfung 0/24 in allen Zeitmodi.
Sie verlangt richtige Antworten und Enthaltung für
isolierte Kontexte, die Cue allein und den Leerreiz.

**Reine Zeitinformation.** Bei identischen Trägern,
Pulszahlen und Zeithistogrammen lieferte der Phasentausch
zwei exakt unterscheidbare Spike-Listen. Mit 16 oder
24 Pulsen lernte D in jeweils 9/24 Sitzungen beide richtigen
Folgeausgaben. Die exakt gleichen Eingangslisten der
Kontrolle erreichten 0/24. Die gepaarten Gewinne von
37,5 Prozentpunkten hatten 95-%-Intervalle von 8,3 bis
70,8 bzw. 8,3 bis 66,7 Prozentpunkten. Die vorab gesetzte
Schwelle für funktionale Nutzbarkeit lag bei 12/24.
Die zusätzlichen Enthaltungen für die strenge
Konjunktion erreichten beide Dosen in 0/24 Sitzungen.

**Zeitliche Störung.** Der kleine portfeste Jitter von
±50 µs verringerte bei synchron präsentierten 24 Pulsen
und halber Überlappung den Erfolg von 17/24 auf 7/24.
Der Befund kommt aus denselben geforkten Zuständen und
derselben Pulszahl. Bei voller Überlappung und
vertauschten Phasen lagen bei 16 bzw. 24 Pulsen die
gejitterten Werte bei 8/24 und 10/24 (je 9/24 ungejittert).

## Reichweite

Mehr aktive Träger helfen in diesem Aufbau vor allem,
wenn sie die Reize voneinander unterscheiden. Derselbe
Zeitcode kann im synthetischen Test eine Teilwirkung
auslösen. Die Probe auf visuelle C-Spikes behält ihre
eigene Aussage. Dort hatten die beiden Testkontexte
je nach C-Arm in fünf oder sechs der zehn Fälle
unterschiedliche Trägermengen, bei einem Median von
24 Pulsen pro Testbild. Der synthetische Phasentausch
erzeugt eine feste, breite Zeitstruktur bei gleich
verteilten Pulsen. Der Versuch variiert keine weiteren
Lernregeln, und verwendet bei jeder Reizform dieselbe
Ereignisdosis im Training und im ungestörten Abruf.
Die Ergebnisse messen weder die Wirkung breiterer
C-Zeitskalen noch die Generalisierung auf ungesehene
visuelle Varianten.

## Wiederholung

Aus `NERVA_Modell/research` ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
cargo test --locked --offline --example link_learning -j 3
cargo build --locked --offline --release --example link_learning -j 3
python3 -B -m native_context_factors.study verify
python3 -B -m native_context_factors.study replay
```

Die Auswertung prüft sämtliche Netz- und Reizpaarungen,
das Zell- und Kontaktbudget, die Gleichheit der Startgraphen
und die Zahl der Reizpulse. Das Replay vergleicht die
vollständigen jeweiligen nativen Ergebnishashes und
sämtliche abgeleiteten Probezeilen.
