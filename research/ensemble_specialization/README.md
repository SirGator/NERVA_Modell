# Neuronale Spezialisierung · Daten und Wiederholung

[Versuchsbericht](../LR-0090-C.md) · [Vorabplan](PLAN.md) ·
[Auswahl des Kontaktbetrags](results/selection.json)

Aus `NERVA_Modell/research` ausführen.

```bash
bash ensemble_specialization/verify.sh
```

Der [Rust-Host](../examples/ensemble_specialization.rs)
verwendet die Rezeptoren und Relay-Schaltung von LR-0090-B.
Er erweitert den Graphen je Arm um dieselben Zellen und
Kontakte. Die zusätzliche Population verwendet Pair-STDP
und optional die vorhandene eingehende Gewichtskonkurrenz.
Die externe Auswertung prüft in jedem Paar das aktive
Inventar, die Rezeptor- und Empfängerbankspikes und das
Gewichtsbudget des Konkurrenzarms.

In [Auswahl](results/screen/) und [Bestätigung](results/confirm/)
enthält `observations.json.gz` die Spikezeiten der 24
Auslesezellen und Prüfsummen der übrigen beobachteten
Spuren. Das Manifest enthält Reizhashes, Dateihashes,
Versionen und Messkosten. `trials.csv` erfasst eine Zeile
pro Zuordnungsprobe. `groups.csv`, `effects.csv` und
`gates.csv` erfassen die aggregierten Ergebnisse.
`weights.csv` dokumentiert die Zahl veränderter Gewichte
und die größte beobachtete Abweichung von der Eingangsmasse.

## Native Wiederholung

Die Rastermaterialien entstehen deterministisch aus den
angegebenen Belegungsseeds. Das Debian-Replay nutzt die
Originalaufnahmen von [LR-0090-B](../activity_regulation/README.md).

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d ../../Messungen/ensemble-replay-XXXXXXXX)
images=../../Messungen/LR-0090-B/captures
bash ensemble_specialization/verify.sh
python3 -B -m ensemble_specialization.study screen "$root/screen"
python3 -B -m ensemble_specialization.analysis screen --replay "$root/screen"
python3 -B -m ensemble_specialization.study confirm "$root/confirm" \
    --selection ensemble_specialization/results/selection.json --captures "$images"
python3 -B -m ensemble_specialization.analysis confirm --replay "$root/confirm"
```
