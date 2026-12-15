# LR-0080 · Welchen Unterschied macht Erfahrung C?

**Der gemeinsame Erwerb von A, B und C lässt sich gegenüber A/B/A
nicht zuverlässig absichern.** Nach C blieben in beiden Serien 19
von 32 Sitzungen erfolgreich, nach einer weiteren Gabe von A bereits
16 bzw. 17. Diese Kontrolle hatte in allen Fällen bis zu Beginn des
dritten Blocks dieselbe Vorgeschichte.

[Plan vor Messbeginn](PLAN.md) · [Ablauf](study.py) ·
[Unveränderter Rust-Host aus LR-0079](../examples/separation.rs) ·
[Identitätsrechnung](analysis.py) · [Gepaarte Auswertung](effects.py) ·
[Alle Zähler](results/summary.csv) · [Intervalle](results/effects.csv) ·
[Prüfergebnis](results/gates.json)

## Was ist neu hinzugekommen?

Jedes der vier zeitlichen Muster aktiviert dieselben 64 Stellen in
zwei Pulsen. A und B vertauschen die Reihenfolge der beiden Hälften,
C und D verwenden eine zweite Aufteilung. Die Gegenrichtung zu C gehört
bereits vor ihrer ersten Präsentation zur externen Prüfmenge. Die Tests
auf Kopien verändern den fortgesetzten Zustand nicht.

Ein Träger ist hier ein Paar aus Zellkennung und einem von 16 Zeitbins
von je 2 ms. Zur Kontrolle wird auch die Zellkennung allein untersucht.
Die 64 Eingänge zählen in beiden Fällen nicht mit. Für eine neue Antwort
muss der Träger auf genau einen von vier Reizen reagieren, sowohl bei
vollständigem Eingang als auch beim Ausfall von acht Stellen. Unmittelbar
vor diesem Block darf derselbe Träger auf den betreffenden Reiz in keiner
der beiden Varianten reagiert haben. Für den Erhalt müssen dieselben
Träger in allen nachfolgenden Prüfungen exklusiv bleiben. Ausfälle und
Erholungen zwischen zwei Prüfungen sind möglich.

| Bedingung, Zeitcode | A | A/B | A/B/C | A/B/C/D nach Ruhe |
|---|---:|---:|---:|---:|
| Standard | 29 / 30 | 24 / 24 | 19 / 19 | 14 / 12 |
| Lokaler Gewichtsschutz | 29 / 30 | 24 / 22 | 17 / 16 | 14 / 15 |
| Verteiltes Wiederholen | 29 / 30 | 23 / 26 | 20 / 17 | 15 / 8 |
| Nur A wiederholt | 29 / 30 | 19 / 23 | 9 / 14 | 4 / 4 |
| Zufällige zeitliche Aufteilung | 26 / 26 | 19 / 17 | 12 / 8 | 8 / 4 |
| Eingefroren | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

Jede Zahl zählt Sitzungen von 32 je Serie. Die Spalten verlangen
zunehmend mehr gleichzeitig erhaltene Nachweise. Eine Abnahme zwischen
Spalten ist für sich noch kein Maß für das Vergessen alter Erfahrungen.

Der gepaarte Vorteil A/B/C gegenüber A/B/A betrug +9,38
[−3,13 bis +31,25] und +6,25 [−9,38 bis +25,00] Prozentpunkte.
Beide verfehlten +10 Punkte mit positiver Untergrenze. Gegen
Einfrieren waren die Unterschiede positiv. Gegen zeitliche
Durchmischung umfasste das erste Intervall null. Der vierte Block
bleibt daher explorativ. Ein Ersatz von D durch A nach identischem
A/B/C ergab 10 / 13 statt 14 / 12 Erfolgen nach der Ruhe.

Ohne Zeitbins erfüllten nur 1 / 0 Sitzungen im Standard die
Viererbedingung. Bei den Zeitbins blieben 12 / 10 Sitzungen übrig,
wenn ein Merkmal vor seinem Erwerb in keiner Probe auf irgendein
Muster reagiert haben durfte. Ohne Neuheits- und Erhaltsanforderung
waren am Ende sogar bei eingefrorenen Gewichten 30 / 28 Sitzungen
für alle vier Muster selektiv. Aus der Auslesbarkeit eines Codes
folgt kein entsprechender Lerngewinn.

## Reproduktion und Daten

Die beiden Serien sind [one](results/one/)
und [two](results/two/) mit je acht Graphen, vier Anschlussbelegungen
und 15 Armen. Die 15 Pilotläufe dienten ausschließlich der Technik.
Der gepaarte Bootstrap zieht 4000-mal die beiden gekreuzten Achsen
getrennt. Alle 960 Sitzungen ließen sich deterministisch wiederholen.
Der Test begrenzt sich auf 2,56 Sekunden simulierte Zeit je Sitzung.

* `runs.csv.gz` speichert Hashes von Anfangs- und Endgraph, Eingabe und Ausgabe
  und Hashes der vollständigen Ereignisse bis zu den sechs Proben.
  `resources.csv.gz` enthält CPU- und Laufzeiten in µs sowie maximalen
  RSS in KiB je Prozess. `windows.csv.gz` enthält die 80 fortgesetzten
  Fenster, lokale Kontensummen und Gewichtsänderungen je Sitzung.
* `masks.csv.gz` umfasst saubere, gestörte, neu erworbene und erhaltene
  Aktivitätsmasken. Bit i steht für die Zellkennung, im Zeitcode für
  256 · Bin + Zellkennung. `steps.csv.gz` enthält die Schnittmengenbilanz
  je Stufe. `g`, `r`, `s` und `x` zählen neue, erhaltene, unter strenger
  Vorgeschichte erhaltene und aktuell exklusive Träger je Muster.
* [Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/Ladder.md)
  prüft unabhängig 46.080 Maskenzeilen und 11.520 Stufenergebnisse.
  Die Simulationsdynamik und statistischen Intervalle liegen außerhalb
  dieses formalen Abgleichs.

Ab `NERVA_Modell/research` mit benachbarten Projekten, Python, NumPy
und lokal verfügbarem Cargo-Cache. Der optionale neue Ausgabeordner
bewahrt Rohdaten und Manifeste auf.

```bash
PYTHON=python3 WORKERS=6 bash experience_ladder/verify.sh
cd ../../NERVA_Math
LEAN_NUM_THREADS=5 python3 research/validation/check_ladder.py
```

Die [Folgeuntersuchung zu Reizpaaren](../link_learning/README.md)
prüft eine andere Eigenschaft. Kann ein Hinweis allein eine zuvor
fehlende Folgereaktion auslösen, die eigenständig eine weitere auslöst?
