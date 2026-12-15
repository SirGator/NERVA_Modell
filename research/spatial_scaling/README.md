# LR-0076 · Raum, Leitung und distale Zeitinformation

**Der erwartete Verlust an zeitlicher Trennung blieb aus.** Bei 1.024
Zellen, Eingangsgrad 16 und einem Viertel weiten Kanten trennten beide
Raummodelle alle 36 Prüfungen. Bei Grad 8 kamen im größeren Würfel
in allen 36 Prüfungen Signale an den entfernten Zellen an. Keine dieser
Zellen feuerte. Ankunft, Entladung und Trennbarkeit müssen deshalb
getrennt ausgewertet werden.

[Vorab festgelegter Plan](PLAN.md) · [Bericht und Grenzen](REPORT.md) ·
[Native Simulation](../examples/spatial_scaling.rs) ·
[Beobachter](analyze.py) · [Ergebnistabelle](results/summary.csv)

Der Aufbau verwendet `nerva::framework::GraphBuilder`, `Observe` und die
vorhandene CPU-Laufzeit. Jede Folge startet auf einer eigenen Kopie des
unbenutzten Zustands. Die Zellen erhalten lediglich Ströme und Zeit.
Aufteilung, Vergleichscodes und Feldgewichte werden extern ausgewertet.
Die synthetischen Reize sind selbst erzeugt. Eine VM wird für diese
Kontrolle nicht benötigt. Die formale Einordnung steht im Nachbarprojekt
`NERVA_Math/research/investigations/LR-0076.md`.

## Reproduktion

Aus `NERVA_Modell/research` auf Linux mit benachbarten Git-Arbeitsbäumen
für NERVA und NERVA_Math, den gesperrten Cargo-Abhängigkeiten sowie Python
mit NumPy ausführen. Für den zweiten Befehl einen neuen Pfad verwenden.

```bash
bash spatial_scaling/verify.sh
WORKERS=4 bash spatial_scaling/verify.sh --full "$PWD/results/spatial-replay-01"
```

Der kurze Lauf prüft die Rust-Kleinstmodelle, den Beobachter, die
Massenbilanzen und die erneute Berechnung der Tabellen aus den einzelnen
Fenstern. Der Vollversuch erzeugt zusätzlich 264 native Dateien. Er
vergleicht ihre SHA-256-Werte über die Graphentabelle sowie die
entpackten Versuchsdaten, Zusammenfassungen und gepaarten Kontraste.
Verbrauchswerte werden neu gemessen und bleiben vom Gleichheitstest
ausgenommen. Eine erneute Auswertung vorhandener Rohdaten ist getrennt
möglich.

```bash
export OPENBLAS_NUM_THREADS=1
python3 -m spatial_scaling.analyze "$PWD/results/spatial-replay-01" "$PWD/results/spatial-analysis-02"
```

## Daten

* [manifest.json](results/manifest.json) enthält Basisrevisionen,
  Quellhashes einschließlich des im Umbau befindlichen Frameworks,
  Build, Backend, Zeitprotokoll und sämtliche Graphkonfigurationen.
  Die Basisrevisionen allein erfassen den Arbeitsstand während der
  Migration nur teilweise. Maßgeblich sind die zusätzlich protokollierten
  Quelldateien und die reproduzierten Ausgaben.
* [graphs.csv](results/graphs.csv) enthält die tatsächlich gemessenen
  Graphen. `direct` zählt direkte Kontakte von den Eingängen zu den
  distalen Zellen. `s_lr` summiert auf jeder gerichteten Kante das
  Produkt aus linkem Quellgewicht und rechtem Zielgewicht. Die anderen
  drei Spalten folgen derselben Konvention. Längen in Modellkoordinaten,
  Dichte in Zellen pro Volumeneinheit, Zeiten in µs.
* [trials.csv.gz](results/trials.csv.gz) enthält ein Protokoll pro
  Fenster, einschließlich beider Referenzfolgen. `same` und `other`
  sind Hamming-Abstände zu den beiden Antworten bei 600 µs.
  `collision` vergleicht diese beiden Referenzen miteinander.
  Bewertungsfelder bleiben bei 600 µs leer. Fehlende Latenz steht für
  kein Ereignis im Fenster. `spike_sha256` bezieht sich auf die geordnete
  Folge aller Paare aus Zeit und Zellkennung in kompakter JSON-Darstellung.
* [summary.csv](results/summary.csv) zählt ausschließlich Prüfungen bei
  750 µs. `distal_cells/distal_n` ist der Anteil erreichter Zellen mit
  mindestens einer Entladung. Bei Medianen nennt `n_*` die Zahl der
  Fenster mit Ereignis. Eine Referenzkollision zählt für beide betroffenen
  Prüfreihenfolgen. [contrasts.csv](results/contrasts.csv) enthält
  Differenzen Bedingung minus Kontrolle in Prozentpunkten mit unteren
  und oberen Bootstrapgrenzen. Die Spalten `active_*` kamen nach Sichtung
  der Deckeneffekte hinzu und dienen der Exploration.
* [costs.csv](results/costs.csv) misst Wand- und CPU-Sekunden sowie den
  maximalen residenten Speicher in KiB je nativem Prozess mit zwölf
  Fenstern. Die Werte schließen Graphaufbau und JSON-Ausgabe ein.
* Im frischen Ausgabeordner liegt je Prozess die Datei
  `N-Grad-Topologie-Raummodell-Zuwachs-Seed.json.gz`. Sie enthält das
  Paar `[Graph, Fenster]`. Standorte sind normierte Positionen mit
  Hemmungsflag. Pro Ziel folgen in ID-Reihenfolge genau `degree`
  Einträge aus Quell-ID, Länge und Dauer. Jedes Fenster enthält auch die
  vollständigen Eingangs- und Spikefolgen. Die begleitenden `.log`-Dateien
  sichern Status, Standardfehler, Verbrauch und Prüfsumme der nativen
  JSON-Bytes. Der ursprüngliche Lauf liegt im Messarchiv unter
  `Beobachtung/20261212/DebianEntwicklung/Allometry-01`.
