# LR-0079 · Trennung und Erhalt von Antworten

[Bericht](REPORT.md) · [Primärplan](PLAN.md) · [Schutzzeitpunkt](TIMING.md) ·
[Nachprüfungen](CHECKS.md) · [Feste Zellorte](../stationary/README.md) ·
[Lean und Grenzen](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0079.md)

Der [native Versuch](../examples/separation.rs) verwendet den früheren
[AESM-Graphgenerator](../examples/aesm/graph.rs). Neue Versuchsarme
kombinieren vorhandene Primitive. Der Graph erhält Impulse und lokale
Regeln. [Ablauf](study.py), [Messung](analysis.py), [Schätzung](effects.py)
und [Zusatzprüfungen](checks.py) bleiben außen. Auf einer Kopie
ausgelöste Prüfantworten verändern die fortgesetzte Sitzung nicht.

## Wiederholen

Ab `NERVA_Modell/research` mit `NERVA` und `NERVA_Math` daneben,
lokal verfügbaren Cargo-Paketen sowie Python und NumPy. Gemessen
auf CPU mit Python 3.14 und NumPy 2.5.5. Für die Vollprüfung wird der
Anteil der Ressourcen pro Auftrag separat protokolliert. Der optionale
neue Ausgabeordner bewahrt die Rohprotokolle auf.

```bash
export PYTHON=python3 WORKERS=6
bash separation/verify.sh /tmp/nerva-ps-replay
cd ../../NERVA_Math
LEAN_NUM_THREADS=5 python3 research/validation/check_regulation.py
```

`verify.sh` prüft zuerst die Checkpoints und Kleinstmodelle. Es erzeugt
alle 4900 Aufträge neu und vergleicht die dekomprimierten deterministischen
Tabellen, Effekte und Entscheidungen einschließlich der negativen Ergebnisse.
Der vollständige Vergleich gelang. Laufzeit und RAM variieren. Über alle
ursprünglichen Prozesse wurden 802,44 CPU-Sekunden und 834,17 Sekunden
Einzellaufzeit summiert. Das Maximum je Prozess betrug 61844 KiB RSS.
Alle Exitcodes waren null.

| Daten | Sitzungen | Auswertung |
|---|---:|---|
| [one](results/one) und [two](results/two) | 3392 | [53 Bedingungen](results/summary.csv), [Kontraste](results/effects.csv), [Entscheidungen](results/gates.json) |
| [reference](results/reference) | 100 | Frühere Proben, Abgleich mit archivierten Kennungen |
| [delay1 und delay2](results/timing) | 768 | [Schutzbeginn und Dauer](results/timing/summary.csv) |
| [aba1 und aba2](results/checks) | 128 | Dritter Block als Wiederholung bei gleicher Vorgeschichte |
| [lag1 und lag2](results/checks) | 512 | [Unabhängige Prüfung und Unterbrechung](results/checks/effects.csv) |

`manifest.json.gz` enthält je Gruppe die Ausgangsrevisionen samt
Dateihashes der Änderungen, Aufträge und Builddaten. Die [Manifeste
der vollständigen Wiederholung](results/replay) beschreiben den
gemeinsamen Stand nach Hinzufügen der Folgearme und der Auswertung.
Frühere Code- und Binärhashes können dadurch abweichen.

* `runs.csv.gz` speichert Ausgangslage, Auftrags- und Ausgabehashes,
  rohe Zähler und Kosten. `resources.csv.gz` hält Prozessmessungen je
  Sitzungskennung fest. `windows.csv.gz` enthält die zeitlichen Messungen.
* `probes.csv.gz` enthält 35.836 Antwortpaare. Bit i der
  Hexadezimalmaske steht für Zellkennung i. Die 64 Eingangsorte sind
  aus den Antwortmengen entfernt. `silent` und `saturated` zählen
  Richtungen je Paar. Die Sättigungsgrenze liegt bei 90 % der übrigen
  Zellen. `identities.csv.gz` speichert die Mengen für Erwerb und Erhalt.
* `summary.csv` summiert Zähler über Sitzungen. `mean_s` und `mean_gain`
  sind Mittelwerte, `retention` ist der Quotient der summierten Kennungen.
  Für den Kostenvergleich wurde die Abrechnung nach der Erstaufnahme auf
  das gemeinsame Fenster 1–50 begrenzt (`spent_50`, `demand_50`).
  `spent` und `demand` umfassen auch die zusätzlichen 20 Fenster, sofern
  der dritte Block untersucht wurde. Die Korrektur berührt keine Antwort.
* Die [strengere Kontrolle](results/checks/strict.csv) fordert beidseitige
  Aktivität in allen sieben Standardproben. Sie weist den Gewinn seit der
  ersten Probe samt Unsicherheit je Arm aus. Fehlende Nenner bleiben leer.
  Die [Lean-Prüfung](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/ReplayRegulation.lean)
  rekonstruiert die Kennungen und die Trennwerte aus den Tabellen.
