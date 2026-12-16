# Cortex-Zeitdiagnose · Daten und Wiederholung

[Forschungsbericht](../LR-0090-F.md) · [Vorabplan](PLAN.md) ·
[Pilotentscheidung](results/selection.json)

Aus `NERVA_Modell/research` ausführen.

```bash
bash cortex_timing/verify.sh
```

Der [Rust-Host](../examples/cortex_timing.rs) verwendet
die veröffentlichten Relay- und Cortexbausteine aus
LR-0090-E. Er bereitet die Zeit- oder Hemmungsvariante
vor jedem Probe-Fork vor und prüft Zellen, Endpunkte,
aktive Kontakte, Gewichte sowie alle tatsächlichen
Empfängerspikes. Die Beobachtung an Strom und Membran
verwendet das vorhandene native Ereignisprotokoll.

Jede Serie enthält `observations.json.gz` mit
Eingangsspikes, Strom- und Potentialfeldern, Antwortspikes,
Versuchsparametern und Prüfsummen. In `inventory.csv`
stehen alle veränderten Parameter und wirksamen Ladungen.
`groups.csv`, `sessions.csv` und `effects.csv` dokumentieren
die Zuordnungs- und Aktivitätsmessungen. Die
[Uhrendiagnose](results/confirm/readout_clock.csv) verschiebt
die externen Bingrenzen nach der Messung.

Die 16 historischen Anker lieferten exakt die früher
beobachteten Cortexspikes. Alle 16 Anker, neun Pilot-
und 24 Bestätigungsaufträge ließen sich jeweils mit
identischem nativen Hash wiederholen.

## Native Wiederholung

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d ../../Messungen/cortex-timing-replay-XXXXXXXX)
bash cortex_timing/verify.sh
for stage in anchor screen; do
    python3 -B -m cortex_timing.study "$stage" "$root/$stage"
    python3 -B -m cortex_timing.analysis "$stage" --replay "$root/$stage"
done
python3 -B -m cortex_timing.study confirm "$root/confirm" \
    --selection cortex_timing/results/selection.json
python3 -B -m cortex_timing.analysis confirm --replay "$root/confirm"
```
