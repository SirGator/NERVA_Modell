# LR-0078 · Lokale Konkurrenz und Erhalt selektiver Antworten

**Neue Kontakte in voller Stärke ließen viele zuvor selektive Zellen
auch auf die zweite Reihenfolge reagieren.** Schwächere Anfangsgewichte
verringerten diesen Effekt. Ein zusätzlicher Nutzen einer lokalen
Gewichtsaufteilung für das gemeinsame Behalten beider Antworten blieb
offen.

[Ergebnisse und Grenzen](REPORT.md) · [Festlegung](PLAN.md) ·
[Nachtrag zum Startgewicht](ENTRY.md) · [Debian-Aufnahmen](../selective_vm/README.md) ·
[Integration neuer Zellen](../child_integration/README.md) ·
[Mathematische Untersuchung](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0078.md)

## Ausführen

Aus `NERVA_Modell/research` auf Linux mit benachbartem `NERVA` und
`NERVA_Math`, lokalem Cargo-Cache, Python und NumPy. Gemessen mit
rustc 1.100.1, Python 3.14.10 und NumPy 2.5.5 auf CPU. Die Vorlagen
der VM und die großen Rohbilder werden für das Replay nicht benötigt.

```bash
PYTHON=python3 bash selective_vm/verify.sh
PYTHON=python3 WORKERS=6 bash selectivity/verify.sh --full /tmp/nerva-78-neu
PYTHON=python3 WORKERS=6 bash child_integration/verify.sh /tmp/nerva-78-kinder
```

Der zweite Befehl erzeugt einen **neuen** Ordner mit allen 1.476
Aufträgen und vollständigen nativen Ausgaben, baut die Tabellen und
prüft die deterministischen Spalten einschließlich Ein- und Ausgabehashes.
Ohne `--full ORDNER` entfällt die dauerhafte Ablage. Das dritte Skript
prüft separat 324 Sitzungen mit Wachstum. Eine erfolgreiche Wiederholung
schließt auch negative experimentelle Ergebnisse ein.

Die beiden Prüfungen in NERVA_Math werden aus dessen Stamm gestartet.

```bash
LEAN_NUM_THREADS=5 bash check.sh
LEAN_NUM_THREADS=5 python3 research/validation/check_selectivity.py --entry \
  --children ../NERVA_Modell/research/child_integration/results
```

## Aufbau und Daten

* [study.py](study.py) koppelt die Ausgangsgraphen und Eingangsbelegungen
  und erzeugt eine vorab festgelegte Folge physischer Reize und Eingriffe.
  [Rust](../examples/selectivity.rs) führt die lokale Dynamik aus.
  `GraphBuilder`, `DevelopmentPlan` und die Eingriffsschranken sind in
  [NERVA](https://github.com/SirGator/NERVA/blob/main/docs/selective-development.md)
  dokumentiert. Die Entscheidung, welche Zellen gezählt werden, fällt
  ausschließlich nach Ablauf der Simulation.
* [analysis.py](analysis.py) prüft Konten, Zeitachse, Eingriffspaare,
  Kontaktzahlen, Vorlauf und Identitäten. [effects.py](effects.py)
  berechnet die gepaarten Differenzen mit getrennten Ziehungen auf beiden
  Achsen. [transfer.py](transfer.py) kontrolliert den positiven Eingang
  und die Übereinstimmung der Zellkennungen bei Darstellungswechseln.
* [results](results/) enthält die Serien `one`, `two` und `debian`.
  [results/entry](results/entry/) enthält `three` und `four`. Der
  Schlüssel `id` verbindet alle Zeilen derselben Sitzung.
  `*_manifest.json.gz` hält Aufträge, Basiscommits, zusätzliche
  Quellhashes des Arbeitsbaums, Build, Binärhash, Grenzen und bei Bedarf
  die Hashes beider Bilderbanken fest. Manifest und Kosten variieren
  mit der Umgebung. `resources.csv.gz` enthält CPU- und verstrichene
  Prozesszeit in µs, maximale KiB und Exitcode. Fehlschläge bleiben
  separat erhalten. Die Arbeitsarchive liegen lokal unter
  `Messungen/Beobachtung/20261212/DebianEntwicklung/Selectivity-01`.
* `runs.csv.gz` enthält Rohzähler, Graph-, Vorlauf-, Auftrags- und
  Ausgabehashes. `new_a` zählt neu selektive Kennungen nach A,
  `held_a` dieselben nach B, Ruhe und Störung, `robust_a` zusätzlich
  bei Auslassung. B hat eine strengere Vorgeschichte. `*_joint` ist
  ein Indikator je Sitzung. `*_active`, `*_silent`, `*_saturated`,
  `*_prior`, `*_latency_us` summieren über zwei Richtungsproben.
  Bei einer mittleren Latenz die stillen Proben aus dem Nenner entfernen.
  `new_impulse` und `old_impulse` summieren Gewicht mal räumlicher
  Dämpfung über gepaarte Kontakte vor der Sperre. `entry_mass` und
  `entry_k` sind Summen über tatsächlich entstandene Kontakte.
* `windows.csv.gz` trennt 50 fortgesetzte Lernfenster und 50 isolierte
  Proben, in Debian weitere zehn Proben. `at` bezeichnet den absoluten
  Fensterbeginn in µs, `first_us` die Erstlatenz relativ zum Beginn
  oder leer bei Stille. `prior` zählt Entladungen vor 1 ms. `cells`
  ist die hexadezimale Maske der aktiven Zellen außerhalb der Eingänge.
  Bit j steht für Zell-ID j. Ab 90 % der 192 auswertbaren Zellen zählt
  ein Fenster als gesättigt. Spikes und Konten umfassen das gesamte Netz.
  Proben verändern die fortgesetzte Bilanz nicht.
* `trajectories.csv.gz` enthält die Zellmengen an 22 Prüfzeitpunkten
  und elf abgeleitete Mengen. `steps.csv.gz` enthält den Zustand und
  den ersten Verlust je B-Schritt. `curves.csv` summiert sie pro Arm.
  `summary.csv` summiert die Sitzungswerte. `effects.csv` enthält
  Effektdifferenzen, 95-%-Intervalle und die Zahl undefinierter
  Wiederholungen. Die Einheit folgt dem Nenner. Bei Anteilen entsprechen
  0,1 zehn Prozentpunkten. `gates.json` enthält die Entscheidung.
  [transfer.csv](results/transfer.csv) verschärft die Darstellungsprüfung
  auf dieselben auch bei Ausfall robusten Zellen.
