# Laterale Hemmung · Daten und Wiederholung

[Versuchsbericht](../LR-0090-A.md) · [Vorabplan](PLAN.md) ·
[Auswahl der Variante](results/selection.json)

Aus `NERVA_Modell/research` ausführen.

```bash
bash lateral_inhibition/verify.sh
```

Der [Rust-Host](../examples/lateral_inhibition.rs) arbeitet mit
den unveränderten Rezeptoren von LR-0088 und der unveränderten
Grundschaltung von LR-0089. Die neue Verdrahtung kontrolliert
jede Zelle und Kante. Die Tests vergleichen Zell- und
Kontaktinventar, sämtliche positiven Kanten, Eingangs- und
Ausgangsgrade sowie die effektive Amplitude jeder umgeleiteten
Hemmung. Ein zweiter Test vergleicht die beobachteten
afferenten Spikes und Ankünfte.

Die [Auswahlserie](results/screen/) dokumentiert alle 18 Arme.
Die [Bestätigungsserie](results/confirm/) enthält nur die
ausgewählte Variante und ihre Referenz. In beiden Serien
liegen die Daten in `observations.json.gz`. Das Manifest
enthält Basiscommits, Quell- und Binärhashes. Je Auftrag sind
Budget, Reizhashes, Prüfsummen der vollständigen nativen
Folgen, Aufwandsmessung und Ausleseergebnisse erfasst.
Die Auswertung prüft vor der Speicherung die tatsächlichen
sensorischen Spikezeiten, Ankünfte und Beträge. In
`budgets.csv` hält der Grad-Hash für jede Zelle Ein-
und Ausgangszahl fest. Die Rohbilder und vollständigen
nativen Folgen liegen im privaten Messarchiv.

[Effekte im Bestätigungssatz](results/confirm/effects.csv)
werden pro Netzstart und Belegung gepaart berechnet.
[Fallweise Verluste und Gewinne](results/confirm/paired_weak.csv)
zeigen für schwache Reize zusätzlich, welche einzelnen
Nachweise, Signale und stillen Reaktionen nur in einer
Variante vorliegen. Die [lokale Gegenprobe](results/confirm/witness.csv)
zählt tatsächliche Spikezeiten an einer festen Adresse.

## Rohdaten neu rechnen

Die [Aufnahmefunktion aus LR-0088](../sensor_adaptation/capture.py)
startet mit einem leeren Ausgabeordner jeweils einen
eigenen isolierten Gast. Sie benötigt das vorhandene
[Debian-Labor](../baby0/README.md). Neue Aufnahmen sind
eine neue Messung. Für die exakte Wiederholung werden die
bereits archivierten Originalbilder benötigt.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d ../../Messungen/lateral-replay-XXXXXXXX)
images=../../Messungen/LR-0090-A/captures
python3 -m lateral_inhibition.study screen "$root/screen"
python3 -m lateral_inhibition.analysis screen --replay "$root/screen"
python3 -m lateral_inhibition.study confirm "$root/confirm" \
    --private "$images" --decision lateral_inhibition/results/selection.json
python3 -m lateral_inhibition.analysis confirm --replay "$root/confirm"
python3 -m lateral_inhibition.diagnose --private "$root/confirm"
```

Die private Aufnahme lässt sich für eine weitere unabhängige
Serie nach demselben Verfahren wiederholen.

```bash
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1
images=$(mktemp -d ../../Messungen/lateral-images-XXXXXXXX)
for seed in 90081 90082 90083 90084; do
    python3 -B -c 'from pathlib import Path
import sys
from sensor_adaptation.capture import acquire
root, seed = Path(sys.argv[1]), int(sys.argv[2])
acquire(root / str(seed), seed)' "$images" "$seed"
done
```

Im protokollierten Lauf benötigte ein Auftrag der Auswahlserie
im Median 4,81 s bei maximal 1.023.296 KiB gemessener
Prozessgröße. In der Bestätigung lag der Median bei 0,57 s,
das gemessene Prozessmaximum bei 210.764 KiB. Zeit und
Speicher sind technische Messwerte des jeweiligen Hosts.
Die Verläufe unter dem Pfad `screen-final` liefern die
tatsächlich ausgewertete Auswahlserie.
