# Rezeptoradaptation · Messdaten und Wiederholung

[Bericht](../LR-0088.md) · [Vorabplan](PLAN.md) ·
[Auflösungsnachprüfung](RESOLUTION.md)

Aus `NERVA_Modell/research` ausführen. Die reguläre Prüfung baut
den nativen Host und wiederholt auf Wunsch die synthetischen
Messungen. Die laufende VM ist dafür nicht erforderlich.

```bash
bash sensor_adaptation/verify.sh
FULL=1 bash sensor_adaptation/verify.sh
```

[Beobachtungen](results/observations.json.gz) enthalten Quell- und
Binärprüfsummen, Basiscommits, Reizprüfsummen, Einzelwerte für alle
Vergleiche, Antwortprüfsummen und die Manifeste der vier Gaststarts.
[Summen](results/groups.csv), [Einzelstarts](results/sessions.csv)
und [Kriterien](results/gates.csv) werden daraus neu berechnet.
In `observations.json.gz` steht ein fehlender Kosinus für einen
zu schwachen Ziel- oder Referenzvektor. Die Abweichung unter
Helligkeits-Offset ist die maximale betragsmäßige Abweichung
einzelner Komponenten in der jeweiligen Darstellung.
[Auflösungsdaten](results/resolution.json.gz) und
[Auflösungstabelle](results/resolution.csv) separat prüfen.
Die Rohbilder der vier Gäste bleiben im lokalen Messarchiv.
Python erzeugt die Testreize, startet die physische Aufnahme und
wertet Vektoren aus. Rust erzeugt sämtliche Rezeptorsignale.

## Originalaufnahmen wieder auswerten

```bash
original=../../Messungen/LR-0088-ZBmVQqBF
python3 -m sensor_adaptation.study --capture "$original" --replay
python3 -m sensor_adaptation.resolution --private "$original"
```

Für neue Aufnahmen das [Debian-Labor](../baby0/README.md) vorbereiten.
Die Befehle starten eigene, isolierte Gäste von der vorhandenen
Debian-Live-ISO. Jede Wiederholung benötigt einen neuen Zielordner.
Die Zeigerposition und die Funktionstitel werden nur für den
Versuch verwendet. Der Rezeptorhost sieht RGB und Abtastzeit.

```bash
export OPENBLAS_NUM_THREADS=1
run=$(mktemp -d ../../Messungen/receptors-XXXXXXXX)
for seed in 88081 88082 88083 88084; do
    python3 -m sensor_adaptation.capture "$run" "$seed"
done
python3 -m sensor_adaptation.study --capture "$run" --output "$run/analysis"
```

Die erneute Aufnahme testet frische Bildschirmdaten. Pixel- und
Antwortprüfsummen können sich deshalb ändern.
