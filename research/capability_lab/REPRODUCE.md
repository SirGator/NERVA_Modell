# Reproduktion auf einer CPU

Die Beispiele beginnen in `NERVA_Modell/research`. Ausgangsstand
der privaten Baukopie war NERVA `73c3e57` und NERVA_Modell
`89a330a3` mit dem lokalen Beispiel `fast_memory.rs` samt
Untermodulen. Verwendet wurden Rust 1.100.1, Python 3.12.16 und
NumPy 2.5.5 unter Linux. Der reine Lernversuch benötigt weder
Sprachgewichte noch GPU, Gast oder externe Daten. Ohne lokal
zwischengespeicherte Rust-Abhängigkeiten beim ersten Bau den
Schalter `--offline` weglassen.

```bash
set -euo pipefail
umask 077
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONSAFEPATH=1
export PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
out="$(mktemp -d "${TMPDIR:-/tmp}/nerva-labor-XXXXXXXX")"
export CARGO_TARGET_DIR="$out/build"
cargo test --locked --offline --release --example fast_memory
cargo build --locked --offline --release --example fast_memory
export NERVA_LAB="$CARGO_TARGET_DIR/release/examples/fast_memory"
python3 -B -m unittest -v capability_lab.test_lab
python3 -B -m capability_lab.experiment "$NERVA_LAB" "$out/results"
mkdir "$out/summen" "$out/gemeinsam" "$out/auswahl" "$out/export"
python3 -B -m capability_lab.score "$out/results" "$out/summen"
python3 -B -m capability_lab.verify "$NERVA_LAB" "$out/results" "$out/live"
python3 -B -m capability_lab.simultaneous "$out/live" "$out/gemeinsam"
python3 -B -m capability_lab.export "$out/live.json" "$out/export"
python3 -B -m capability_lab.hierarchy "$NERVA_LAB" "$out/trials"
python3 -B -m capability_lab.order "$NERVA_LAB" "$out/trials" "$out/trials" "$out/order.json"
python3 -B -m capability_lab.choice "$NERVA_LAB" "$out/auswahl"
python3 -B -m capability_lab.demo --reiz 12 --ohne-satz
```

* `summen/report.json` enthält die rekonstruierten Kontaktwerte.
  `live.json` verwendet alle nativen Spannungen. Für jedes Netz
  dürfen sich im Nachlauf weder vorgelegte Reize noch Trainingsgewichte
  ändern. Die Tabelle in `export/bedingungen.csv` gibt Anteile
  von null bis eins an. `net` ist die vorzeichenbehaftete Differenz
  der Trefferquote auf A vor und nach B. `export/nerva-lernen.html`
  enthält die interaktive Auswahl.
* `gemeinsam/report.json` wertet die drei Forderungen gleichzeitig
  aus. `strict` zählt den Anteil der 16 Welten mit vollständigem
  Erfolg. `history` verlangt zusätzlich korrekte frühere
  Ablesungen der jeweiligen Ziele. `met_every_checked_stage`
  prüft ab dem betreffenden C-Zeitpunkt die übrigen gemessenen
  Zustände einschließlich des gewählten. Kein Test quantifiziert
  über beliebige Fortsetzungen.
* `hierarchy.json` prüft alle vier Vorerfahrungen und beide
  Zielarten. `order.py` führt jede Probe in umgekehrter Folge
  aus. Das dritte Argument kann auf eine ältere Reihe verweisen.
  Beim obigen Selbstvergleich ist die Zahl geänderter Vektoren
  gegenüber der ebenfalls korrigierten Reihe null. Die im Bericht
  genannten 23 010 Änderungen beziehen sich auf die ursprüngliche
  Aufzeichnung vor der Zeitkorrektur.
* `auswahl/report.json` enthält die beiden Wertungen derselben
  Impulse. `pulses.json.gz` enthält sämtliche Antworten, die
  Eingangssignaturen und zwei Reihen mit und ohne Hemmung.
* Bei den historischen Messungen wurden vier Stichproben je
  Zustand jeweils in einer frischen Netzkopie geprüft. Der letzte
  Stand verwendet für jede Folge eine eingefrorene Netzkopie mit
  50 ms Abstand bei 300 µs Membranzeitkonstante. Alle alten
  Stichproben wurden beim vollständigen Nachlauf bitgenau bestätigt.

## Sprache und Mathematik

Die optionale Kopplung benutzt die in der
[Anleitung zum Schreiber](../answer_memory/REPRODUCE.md)
definierten Variablen. `out` bezeichnet weiter den Laborordner.

```bash
mkdir "$out/kopplung"
"$GP" -B -m capability_lab.joint "$J" "$Z/train" "$ANSWER_BINARY" \
    "$RAW" "$D" "$Z/blind" "$out/live" "$out/kopplung" --device "$DEVICE"
```

Für die Mathematik im separaten Verzeichnis `NERVA_Math` genügen
`lake build Research`, `python3 -B research/validation/check_catalog.py`
und `bash check.sh`. Das Modul `Research.Model.CapabilityLab`
enthält zehn Sätze. Weitere zwölf stehen in
`Research.Model.AnswerMemory`. Der kontrollierte Lauf prüfte
zusätzlich die Axiome aller 22 Sätze sowie beide Einzelmodule
mit Warnungen als Fehler. Die Systembibliothek, die lokalen
Forschungsmodelle und die neuen Zieldefinitionen aus der
parallel entwickelten Integrationsreihe bleiben getrennt.
