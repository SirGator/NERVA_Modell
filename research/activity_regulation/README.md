# Lokale Aktivitätsregulation · Daten und Wiederholung

[Versuchsbericht](../LR-0090-B.md) · [Vorabplan](PLAN.md) ·
[Festgelegte Lernrate](results/selection.json)

Aus `NERVA_Modell/research` ausführen.

```bash
bash activity_regulation/verify.sh
```

Der [Rust-Host](../examples/activity_regulation.rs) führt die Regel
auf dem LR-0089-Gewebe mit den beiden Hemmungslagen aus LR-0090-A aus.
Jede Variante hat 1.248 Zellen und 3.456 aktive Kontakte. Die Tests
prüfen Grad, synaptische Beträge, afferente Spikes und Ankünfte über
die Vergleichsarme hinweg. Die lokale Regel verwendet ausschließlich
die nativen Aktivitäts- und Eingangsspuren der jeweiligen Empfängerzelle.

[Auswahl](results/screen/) und [Bestätigung](results/confirm/) enthalten
die Messdaten in `observations.json.gz`. Das Manifest erfasst Commits,
Datei- und Binärhashes, Reizbelegung, ausgewählte Lernrate und
Ressourcenverbrauch. Die Messdaten enthalten Bild- und native
Ergebnishashes je Paar sowie Zuordnungswerte und Spike-Zählungen
je Probe. Daraus werden folgende Tabellen erzeugt.

| Tabelle | Inhalt |
| --- | --- |
| `budgets.csv` | Zellen, Kontakte, Grade und Prüfsummen der Verschaltung |
| `groups.csv`, `sessions.csv` | Gepoolte bzw. je Netz und Belegung gruppierte Antwortzählungen |
| `history.csv` | Aktivität und Schwellenverlauf pro 25-ms-Abschnitt |
| `effects.csv` | Gepaarte Effekte und Intervalle über Netz- und Reizachse |
| `gates.csv` | Prüfung der im Vorabplan festgelegten Anforderungen |

Die Rohbilder und vollständigen nativen Verläufe liegen im privaten
Messarchiv. Die deterministische Wiederholung vergleicht belegungsweise
die Reizhashes und vollständigen nativen Ergebnishashes. Laufzeit und
Speicherwerte werden bei diesem Vergleich ausgelassen.

## Rohdaten neu rechnen

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d ../../Messungen/activity-replay-XXXXXXXX)
images=../../Messungen/LR-0090-B/captures
bash activity_regulation/verify.sh
python3 -B -m activity_regulation.study screen "$root/screen"
python3 -B -m activity_regulation.analysis screen --replay "$root/screen"
python3 -B -m activity_regulation.study confirm "$root/confirm" \
    --private "$images" --selection activity_regulation/results/selection.json
python3 -B -m activity_regulation.analysis confirm --replay "$root/confirm"
```

Für neue Daten ruft die Aufnahmeprozedur aus
[LR-0088](../sensor_adaptation/capture.py) das
[Debian-Labor](../baby0/README.md) mit einem frischen,
isolierten Gast je Start auf. Für exakte Wiederholung sind
die oben angegebenen Originaldateien zu verwenden.

```bash
set -euo pipefail
umask 077
images=$(mktemp -d ../../Messungen/activity-images-XXXXXXXX)
for seed in 90091 90092 90093 90094; do
    python3 -B -c 'from pathlib import Path
import sys
from sensor_adaptation.capture import acquire
root, seed = Path(sys.argv[1]), int(sys.argv[2])
acquire(root / str(seed), seed)' "$images" "$seed"
done
```
