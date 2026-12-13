# Welchen der beiden Werte soll das Netz zurückgeben?

NERVA erhält zwei Zeichen gleichzeitig. Erst nach einer Pause
erscheint ein Hinweis auf die linke oder die rechte Position. Die
vier Ausgänge sehen nur die letzte Impulswelle. Das Experiment
untersucht, wann ein lokal umgebautes Netz die Werte in der
richtigen Reihenfolge behalten und auf den Hinweis reagieren kann.

**Ergebnis.** Nach einem Schritt beantwortet die lokal umgebaute
Variante B 86,91 % der Fragen zu zurückgehaltenen Paaren richtig.
Mit festen Kontakten erreicht A 72,85 %. Eine ursächliche Zuordnung
dieses Vorteils zu einer frühen Verarbeitung innerhalb und einer
späten Weitergabe zwischen Gruppen bleibt offen. Der
[Bericht](RESULTS.md) enthält auch die Gegenproben mit 16 Schritten,
Störreizen und gleicher Anzahl übertragender Kontakte.

## Was wird gelernt?

* Die [Bibliothek](../../../NERVA/docs/emergent-functional-regionalization.md)
  entwickelt den Graphen anhand einzelner Reize. Weder Funktionsnamen
  noch Gruppengrenzen oder richtige Antworten gehen in den Umbau ein.
* Anschließend lernen die vier Ausgänge an vorgeführten Antworten.
  Eine Kontaktstärke zählt gemeinsame Impulse einer Zelle und des
  jeweiligen Ausgangs. Beim Abruf gewinnt die größte Summe eindeutig
  oder alle Ausgänge schweigen. Diese Form des Lernens benötigt
  Demonstrationen. Es gibt keinen Rückkanal in die Entwicklung.
* Die Umwelt gibt den Zeichenvorrat, die beiden Positionen, das Format
  der Abfrage, den Zeitpunkt des Hinweises und die vier möglichen
  Antworten vor. Die Positionen haben getrennte Sinneszeichen. Die
  Demonstration prüft weder freie Sprachproduktion noch natürliche
  Wahrnehmung oder die Wahl des Abfragezeitpunkts.

## Demo

In `NERVA_Modell/research` mit benachbarter Bibliothek `../../NERVA`.
Die folgenden Paketstände entsprechen dem Messlauf unter Linux mit
Python 3.12.16. Der [Rust-Versuch](../examples/regional_recall.rs)
verwendet die Sperrdatei des Projekts.

```bash
work=$(mktemp -d)
python3.12 -m venv "$work/env"
p="$work/env/bin/python"
"$p" -m pip install numpy==2.5.5 scipy==1.18.1 igraph==1.0.0 texttable==1.7.5
export CARGO_TARGET_DIR="$work/target"
cargo build --locked --release --example regional_recall
bin="$CARGO_TARGET_DIR/release/examples/regional_recall"
"$p" -B -m regional_recall.demo "$bin"
```

Der [Beispiellauf](demo.py) entwickelt die Netze neu. Die Demo
unterdrückt bei **beiden** Ausgabelesern alle Demonstrationsimpulse
der unbekannten Paare. Sie zeigt die erste Darstellung jedes
zurückgehaltenen Falls und die Bilanz über alle 16 Darstellungen.
Ein Strich bedeutet keine eindeutige Ausgabe. Mit Start 27031,
4.096 Zellen, B, lokalen Schwellen und 16 Schritten waren es
122 von 128. Die Demo verwendet den nach einem Schritt trainierten
Leser. Für Varianten dienen `--growth A`, `--growth D`,
`--levels original`, `--delay 1` oder `--cells 16384`. Das Beispiel
ist kein weiterer unabhängiger Messlauf.

## Vier Reihen reproduzieren

```bash
PYTHON="$p" NERVA_RECALL="$bin" WORKERS=4 bash regional_recall/replicate.sh "$work/recall"
for f in regional_recall/data/*; do
    cmp "$f" "$work/recall/tables/${f##*/}"
done
(cd "$work/recall" && sha256sum --quiet -c SHA256SUMS)
```

Das Skript akzeptiert ein neues Ausgabeverzeichnis und ein bis acht
Prozesse. Ohne `NERVA_RECALL` baut es das Rust-Beispiel selbst.
Die Eingangsfolgen, Kontaktlisten, Rohantworten und Beweisprüfdaten
werden lokal rekonstruiert. Die [Ergebnistabellen](data) benötigen
keine gespeicherten Netze. Für Bytevergleiche dieselbe Laufzeitumgebung,
Sperrdatei und identische Stände der benachbarten Bibliothek verwenden.

| Vorab festgelegter Vergleich | Starts | Auswertung |
| --- | --- | --- |
| [Frühe und späte Übertragung](PLAN.md) | 27031–27038 | [Einzelwerte](data/baseline.csv), [Vertauschungen](data/controls.csv) |
| [Schwellen bei langem Abruf](CALIBRATION.md) | 28031–28038 | [Zustände und Treffer](data/delay.csv) |
| [Erholung nach einem Tausch](DISTURBANCE.md) | 29031–29038 | [Störungen](data/perturbations.csv) |
| [Gleiche Anzahl aktiver Kontakte pro Ziel](BUDGET.md) | 30031–30038 | [Kontrolle](data/budget.csv) |

Zusätzliche explorative Auswertungen rechnen auf den vorhandenen
Daten. [Signalwege](data/paths.csv) verwendet die erste Reihe.
[Störung mit gleicher Zahl zusätzlicher Impulse](MATCH.md)
verwendet die dritte Reihe und liefert [diese Zahlen](data/matched.csv).
Der vierte Plan entstand erst nach dem Blick auf die Signalwege.

## Wie die Prüfung funktioniert

1. [trial.py](trial.py) erzeugt die Eingaben. Das Rust-Programm baut
   die Graphen aus dem ersten Datensatz und schreibt sie vor dem
   Einlesen der Unterrichts- und Prüfsequenzen. In der Messreihe hat
   ein separater Kontrollleser alle Demonstrationen. Die Hauptauslese
   sieht bei den zurückgehaltenen Paaren nur stille Lehrerkanäle.
   Diese Bits stehen im gepackten Eingangsvektor und beeinflussen
   keine Gewichte. Die Testeingaben enthalten keine Antwort.
2. [replay.py](replay.py) prüft in Python den Ring, alle Kontakte,
   den Ausschluss verräterischer Hinweise und die Rust-Antworten der
   ersten Reihe. [long_delay.py](long_delay.py) berechnet die örtliche
   Schwellenwahl und alle Antworten der zweiten Reihe unabhängig.
   Die Eingriffe der Reihen drei und vier sind Simulationen auf
   Kopien der exportierten Kontakte mit Abgleich der benutzten
   ungestörten Rust-Ausgaben.
3. Der [Lean-Bericht](../../../NERVA_Math/research/investigations/LR-0070.md)
   trennt die mathematischen Sätze von der numerischen Nachrechnung.
   Mit einem benachbarten Mathematikprojekt aus derselben Shell ausführen.

```bash
(
  cd ../../NERVA_Math
  lake build Research
  lake env lean -DwarningAsError=true --run research/validation/ReplayRegionalRecall.lean \
    "$work/recall/tables/scores.txt" "$work/recall/long"/state_*.txt
)
```

Die erste Zeile liefert in der Reihenfolge A, B, D insgesamt
2.238, 2.670 und 1.196 richtige Antworten sowie 286, 508 und
0 vollständig gelöste Vierergruppen. Die übrigen Zeilen nennen je
Datei die Zahl unveränderter Zustände, richtiger Antworten,
vollständiger Vierergruppen und vollständig gelöster Vierergruppen
mit zwei unveränderten Vorgeschichten. Lean prüft hier die exportierten
Daten und einen Folgeschritt. Die gesamte Rust- und Python-Ausführung
liegt außerhalb dieses Beweises.
