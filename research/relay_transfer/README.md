# Thalamusähnliche Weiterleitung · Daten und Wiederholung

[Ergebnisse](../LR-0089.md) · [Vorabplan](PLAN.md) ·
[Gewichtsdiagnose](BRIDGE.md) · [Reservierte Reizpaare](BRIDGE_HOLDOUT.md)

Aus `NERVA_Modell/research` ausführen. Die reguläre Prüfung
baut die nativen Beispiele, prüft das lokale Budget und leitet
die Tabellen erneut aus den archivierten Messungen ab.

```bash
bash relay_transfer/verify.sh
```

[Beobachtungen](results/observations.json.gz) enthalten die
Quell- und Binärprüfsummen, Rohbildprüfsummen, Prüfsummen
der vollständigen nativen Verläufe und die per Probe gemessenen
Ähnlichkeiten, Spikes, Latenzen, Kontaktankünfte und Beträge.
In einem Reizvergleich steht ein leerer Ähnlichkeitswert für
eine stumme Probe oder eine stumme Referenz.
[Gruppen](results/groups.csv), [Sitzungen](results/sessions.csv)
und [Kriterien](results/gates.csv) trennen Netzseed,
Reizbelegung, Eingangsbank, lokale Adaption, Hintergrund und
Pulsdosis. [Budgets](results/budgets.csv) dokumentieren
die Gleichheit der anatomischen und aktiven Kontaktzahlen,
der Startgewichte, Laufzeiten und gedämpften
afferenten Beträge im Paar. Der Hash des Budgets erfasst pro
Kante Kennung, Quelle, Gewicht und Verzögerung. Ein zusätzlicher
Verdrahtungshash erfasst auch das Ziel.

Die erste Differenzlatenz vergleicht exakte Spikeereignisse
des Empfängers vor 10 ms mit einer unabhängigen Fortsetzung
des Hintergrunds. Auch das Ausbleiben eines einzelnen Spikes
erzeugt dabei eine Differenz. Sitzungen ohne erkennbare Differenz
werden als ausbleibende Fälle gezählt. Die konditionale
Medianlatenz berücksichtigt nur beobachtete Differenzen.

[Gewichtsdiagnose](results/bridge.csv) und [reservierte Vergleiche](results/bridge_holdout.csv)
berichten die unmittelbar beobachtete Empfängeraktivität und
die Fortsetzung nach Ende des Eingangs. Für den gewählten Faktor
wurde im privaten Archiv der vollständige Austausch der
beiden Bankgeschichten geprüft.

## Native Wiederholung mit den privaten RGB-Dateien

Die Bilder sind die unter vier isolierten Gästen gewonnenen
[LR-0088-Originalaufnahmen](../sensor_adaptation/README.md).
Sie verbleiben außerhalb des Modellrepositories. Diese Befehle
benötigen keine gestartete VM. Jede neue Simulationswiederholung
benötigt einen frischen Ausgabeordner.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
images=../../Messungen/LR-0088-ZBmVQqBF
run=$(mktemp -d ../../Messungen/relay-replay-XXXXXXXX)
python3 -m relay_transfer.study "$run/runs" --private "$images"
python3 -m relay_transfer.analysis --replay "$run/runs"
python3 -m relay_transfer.bridge --raw "$run/runs" --replay "$run/bridge"
```

Zum erneuten Abgleich der vollständigen Spiegelfolgen bei
Faktor 1,5 auf bereits erzeugten reservierten Aufnahmen

```bash
python3 -m relay_transfer.bridge_holdout --check-raw ../../Messungen/LR-0089/bridge-holdout
```

In der gemessenen Hauptserie lag der Median der Wanduhrzeit
pro Auftrag bei 1,48 s. Das höchste belegte Prozessmaximum
lag bei 440.660 KiB. Der Host setzt pro Auftrag eine Frist
von 150 s und verwendet höchstens 2.048 MiB virtuellen
Adressraum. Die Rohverläufe und eventuelle Fehler stehen
in den privaten Kampagnenordnern.
