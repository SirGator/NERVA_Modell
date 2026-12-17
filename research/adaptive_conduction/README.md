# Adaptive Laufzeiten · Versuchsdaten und Wiederholung

[Forschungsbericht](../LR-0090-G.md) · [Vorabplan](PLAN.md) ·
[Kontrollen gleicher Laufzeitänderungen](CONTROLS.md)

Aus `NERVA_Modell/research` ausführen.

```bash
bash adaptive_conduction/verify.sh
```

Der [native Host](../examples/adaptive_conduction.rs)
verwendet denselben Cortex wie LR-0090-F und
unveränderte rezeptorische Empfängerspikes bei der
Prüfung. Das bestehende AESM lernt afferente Laufzeiten
in vollständig abgeschlossenen Fenstern. Die zweite Regel
ändert lokale Laufzeiten durch die native Geometrie-
Transaktion. Sie erhält ausschließlich die kürzlich
am selben Neuron beobachteten Ankünfte. Jede Probe
hat einen frischen Kurzzeitzustand und den gespeicherten
Laufzeitstand.

[Auswahl](results/screen/) und [Bestätigung](results/confirm/)
enthalten Ausgangs- und Endlaufzeiten je Kontakt
sowie die nativen Spikeantworten, Ressourcen und
Prüfsummen. Die Laufzeitvektoren werden verlustfrei
als Little-Endian-16-Bit-Arrays gespeichert.
`analysis.py` rekonstruiert daraus vor der Prüfung
die vollständigen Native-Datensätze. `delays.csv`
zeigt erreichte Änderungen und paarweise Laufzeitspalten.
`groups.csv`, `trials.csv` und `effects.csv` dokumentieren
die Zuordnung und Aktivität. [Kontrolldaten](results/controls/)
enthalten gepaarte Effekte bei exakt gleichem Änderungsbudget
je Zelle.

## Native Wiederholung

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d ../../Messungen/adaptive-delay-replay-XXXXXXXX)
bash adaptive_conduction/verify.sh
python3 -B -m adaptive_conduction.study screen "$root/screen"
python3 -B -m adaptive_conduction.analysis screen --replay "$root/screen"
python3 -B -m adaptive_conduction.study confirm "$root/confirm" \
    --selection adaptive_conduction/results/selection.json
python3 -B -m adaptive_conduction.analysis confirm --replay "$root/confirm"
python3 -B -m adaptive_conduction.controls --replay
```
