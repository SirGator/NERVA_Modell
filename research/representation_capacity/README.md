# LR-0090-E · Messdaten und Wiederholung

[Forschungsbericht](../LR-0090-E.md) · [Vorabplan](PLAN.md) ·
[Schwererer Detailversuch](DETAIL.md) ·
[Debian-Replay](DESKTOP.md) ·
[Auswahl der Anfangsmasse](results/selection.json)

Aus `NERVA_Modell/research` ausführen.

```bash
bash representation_capacity/verify.sh
```

In [Pilot](results/pilot/) und [Hauptreihe](results/confirm/)
enthält `observations.json.gz` native Ereignisse und
Reproduktionshashes. `sessions.csv` dokumentiert je Paar
Codezahl, Zuordnung, Rekrutierung und Stille. `inventory.csv`
enthält Kontakte und effektive Massen. `effects.csv` enthält
die vorab festgelegten gepaarten Vergleiche der Hauptreihe.

Der [Rust-Host](../examples/representation_capacity.rs)
verwendet den Relay aus LR-0090-B als separaten nativen
Lauf je räumlicher Teilauflösung. In einem zweiten
nativen Graphen werden seine tatsächlichen Spikes an
dieselben Eingangsadressen für alle Verarbeitungsarme
weitergegeben. Die übertragene Folge wird im Graphen
erneut gemessen und auf Gleichheit geprüft. Für
eingefrorene Auslese werden die synaptischen Zustände in
das Anfangsgewebe transplantiert.

## Native Wiederholung

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d ../../Messungen/representation-replay-XXXXXXXX)
bash representation_capacity/verify.sh
python3 -B -m representation_capacity.study pilot "$root/pilot"
python3 -B -m representation_capacity.analysis pilot --replay "$root/pilot"
python3 -B -m representation_capacity.study confirm "$root/confirm" \
    --selection representation_capacity/results/selection.json
python3 -B -m representation_capacity.analysis confirm --replay "$root/confirm"
python3 -B -m representation_capacity.detail_stream --replay
```

[Faktordiagnose am Kontextgraphen](../native_context_factors/README.md) ·
[Visuelles E/F→D-Replay](../capacity_context/README.md)
