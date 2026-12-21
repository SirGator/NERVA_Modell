# Baby-1 über eine Stunde Modellzeit

Der erste Langzeitvergleich verwendet Seed 90601 und
drei Offline-Gäste mit Losregel und lokalen Lernregeln,
eingefrorenen Gewichten beziehungsweise Zufallsaktionen.
Alle drei Arme verwenden dieselben Funktionen und
dieselbe Folge von Ausgangspositionen. Die Reihenfolge
läuft in Blöcken zu 8.333 Schritten. Der Positionswechsel
ist Teil des kontrollierten Versuchsablaufs.

| Messpunkt | Schritte | Modellzeit |
| --- | ---: | ---: |
| Exploration | 25.000 | 10 Minuten |
| Wiederverwendung | 150.000 | 1 Stunde |

Ein Schritt entspricht 24 ms Modellzeit. Jeder Arm
speichert alle 2.500 Schritte, also je Minute Modellzeit,
einen gemeinsamen VM- und Modellcheckpoint. Das Journal
bleibt über die Checkpoints hinweg erhalten. Die zwei
Checkpoint-Slots werden abwechselnd überschrieben.

Die Auswertung erfasst sichtbare Funktionsaufrufe und
erneute Aufrufe von Funktionen aus den ersten drei
Blöcken. Die Grenze dieser Blöcke liegt bei Schritt
24.999. Wiederholte Aufrufe können auch zufällig entstehen.
Ein Vorteil muss sich deshalb im Vergleich mit den
Kontrollarmen zeigen. Zielgerichtete Wiederverwendung
erfordert zusätzlich Aufgaben mit definierten Wirkungen.
Die Phasen über sechs und 24 Stunden sowie weitere Seeds
gehören zur anschließenden Auswertung.

## Reproduktion

Aus `research` ausführen. Für alle Arme denselben
nativen Host verwenden. Das Journal hält den Hash des
Hosts und der VM-Komponenten fest. Private VM-Zustände
bleiben lokal. Diese Langläufe speichern die Bildhashes
im Journal ohne Vollbilder für ein natives Replay.

```sh
WORK=$(mktemp -d)
for arm in joint-tie-break frozen random; do
  python3 -B -m baby1_workbench.study "$WORK/90601-$arm" \
    --seed 90601 --arm "$arm" --block-steps 8333 \
    --steps 150000 --every 2500 >"$WORK/$arm.log" 2>&1 &
done
wait
```

Nach einer Unterbrechung denselben Aufruf für den
jeweiligen Arm mit `--resume` wiederholen, sobald ein
Checkpoint vorliegt und der bisherige Prozess beendet
ist. Mit `--summary` lässt sich für jeden Arm der letzte
committete Checkpoint auswerten. Die Prüfung umfasst
das Journal bis zu diesem Checkpoint und erzeugt kein
zusätzliches Archiv. Für einen vollständigen Export
steht `--audit PFAD` zur Verfügung.

Für einen Vergleich bei gleicher Modellzeit wählt
`--summary --at-step 25000` den Zehn-Minuten-Checkpoint,
sobald alle Arme ihn erreicht haben. Auch wenn ein neuerer
Checkpoint vorliegt, prüft die Auswertung das vollständige
committete Journal und gibt die Kennzahlen zum gewählten
Schritt aus. Die alten VM- und Modelldateien können durch
den Wechsel der Checkpoint-Slots bereits überschrieben sein.
