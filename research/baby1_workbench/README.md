# Baby-1 auf der Mehrfunktions-Arbeitsfläche

Der native Baby-1-Host steuert denselben Offline-Gast
durch die gesamte Sitzung. Die zwölf sichtbaren
GTK-Funktionen umfassen unter anderem Farben, Zählen,
Licht, Zeichnen und Notizfunktionen. Der Host sieht
RGB-Aufnahmen und verwendet seine bestehende lokale
Plastizität. Das Auswertungsjournal erhält zusätzlich
die physischen Aktorquittungen, um sichtbare
Funktionsaufrufe zu zählen.

Drei feste Zeigerpositionen werden in derselben
Reihenfolge zweimal besucht. Zeigerpositionierungen
durch die Versuchsleitung zählen nicht als Aktionen.
Gastzustand und neuronaler Zustand bleiben zwischen
den Blöcken erhalten. Eine Funktion zählt als in
der ersten Hälfte entdeckt, wenn eine eigene
Ausführung erfolgreich quittiert wird und das
Bild ändert. Wiederverwendung zählt dieselbe
Funktion, wenn sie in der zweiten Hälfte erneut
erfolgreich ausgeführt wird. Dieses Verhaltensmaß
allein belegt noch keinen Erwerb durch Lernen.

| Arm | Sichtbare Funktionsaufrufe | Verschiedene Funktionen je Seed | In der ersten Hälfte entdeckt je Seed | Wiederverwendet je Seed |
| --- | ---: | ---: | ---: | ---: |
| Plastisch | 14/144 | 3 / 1 | 0 / 0 | 0 / 0 |
| Eingefroren | 10/144 | 4 / 0 | 2 / 0 | 1 / 0 |
| Zufällige Aktionswahl | 21/144 | 3 / 4 | 2 / 2 | 2 / 2 |

Die Seeds stehen in der Reihenfolge 90601 und 90602.
Die eingefrorenen Läufe wurden als nachträgliche
Kontrolle ergänzt. Der plastische Host ruft
mehrere Funktionen auf, bleibt bei der Zahl
wirksamer Aufrufe in beiden Seeds aber hinter
der Zufallsreferenz. In der zweiten Hälfte
entfallen elf seiner 14 erfolgreichen Aufrufe
auf Löschen. In der ersten Hälfte führt er keinen
sichtbaren Funktionsaufruf aus. Insgesamt entscheidet
er sich in 58 von 144 Schritten fürs Warten, gegenüber
12 von 144 bei der Zufallsauswahl.

Alle 432 Entscheidungen wurden aus den privaten
RGB-Aufnahmen mit exakt übereinstimmenden nativen
Antworten erneut ausgeführt. Die Prüfsummen der
Modell-Checkpoints stimmten ebenfalls überein.
Netzstart 90601 im plastischen Arm wurde nach
36 Schritten aus dem gesicherten VM- und Modellpaar
in neuen Prozessen fortgesetzt. Der erste
Bildhash nach dem Wiedereinstieg stimmt mit dem
committeten Checkpoint überein.

Die Startprobe enthält 72 Schritte je Gast.
Ein nativer Schritt umfasst 24 Millisekunden
Modellzeit, also 1,728 Sekunden je Gast. Die
protokollierte Hostzeit liegt zwischen 11,34 und
13,57 Sekunden pro Gast und enthält die
Checkpoint-Arbeit innerhalb der Sitzung.
Exploration und Gedächtniserhalt über die
geplanten Zeiträume von 10 Minuten bis 24 Stunden
bleiben offen.

[Versuchsplan](PLAN.md) · [Einzelentscheidungen](results/observations.json.gz) ·
[Sitzungstabelle](results/sessions.csv)

## Reproduktion

Aus `research` ausführen. Die Messung verwendet den
nativen Host aus NERVA_Modell `9ce1288`, gebaut mit
NERVA `f5202db`. Private VM-Zustände und RGB-
Aufnahmen verbleiben im lokalen Arbeitsverzeichnis.

```sh
cargo build --release --offline --locked --example baby1_native
export BABY0_BINARY="$PWD/target/release/examples/baby1_native"
WORK=$(mktemp -d)
mkdir "$WORK/guests"
for seed in 90601 90602; do
  for arm in joint frozen random; do
    dest="$WORK/guests/$seed-$arm"
    if test "$seed-$arm" = 90601-joint; then
      python3 -B -m baby1_workbench.study "$dest" --seed "$seed" --arm "$arm" \
        --steps 36 --keep-frames
      python3 -B -m baby1_workbench.study "$dest" --seed "$seed" --arm "$arm" \
        --steps 72 --resume --keep-frames
    else
      python3 -B -m baby1_workbench.study "$dest" --seed "$seed" --arm "$arm" \
        --steps 72 --keep-frames
    fi
  done
done
python3 -B -m baby1_workbench.report "$WORK/guests" "$WORK/results" --replay-native
python3 -B -m unittest baby1_workbench.test_study baby0.test_lab
```

[Motorgleichstände und gepaarter Folgeversuch](TIE_BREAK.md)

[Protokoll für eine Stunde Modellzeit](LONG_RUN.md)

## Funktionsfelder an neuen Positionen

Mit `--relocated-layout` bleibt die erste Phase bei der bisherigen
Anordnung. Nach den ersten drei Positionsblöcken verschiebt der Gast
alle zwölf Funktionsfelder. Nach weiteren drei Blöcken verwendet er
eine zweite Anordnung. Farben, Zähler und gespeicherte Notizen bleiben
im selben Gast erhalten. Der Modellzustand läuft durch. Der Host
sendet dem Modell weiterhin nur Bilddaten und das für den gewählten
Motorarm konfigurierte Feedback. Der Journalprüfer validiert die
Anordnungswechsel, die quittierte Funktion am Zeiger und die
Wiederaufnahme aus einem gemeinsamen VM- und Modellcheckpoint.

Für eine kurze Funktionsprobe laufen drei Blöcke mit je zwölf
Schritten pro Phase. Die beiden späteren Anordnungen beginnen an
den Grenzen bei Schritt 36 und 72. Die Auswertung zählt wiederholte
Aufrufe vor und nach dem Wechsel. Eine Stunde Modellzeit erfordert
weiterhin 150.000 Schritte. Aussagen über die Wirkung des Lernens
erfordern einen Vergleich bei denselben Anordnungen und demselben
Interaktionsbudget.

```sh
python3 -B -m baby1_workbench.study "$WORK/relocated" --seed 90601 \
  --arm joint-motor-regulation --motor-feedback --relocated-layout \
  --painted-cursor-only --verify-rendered-cursor --keep-frames \
  --block-steps 12 --steps 108 --every 36
python3 -B -m baby1_workbench.study "$WORK/relocated" --replay-native
```
