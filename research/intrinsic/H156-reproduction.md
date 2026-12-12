# H156 und H157 · Aufbau und Prüfung

Die drei getrennten Repositories liegen nebeneinander. Die
Python-Aufrufe erfolgen aus NERVA_Modell/research. Benötigt werden
die lokale Umgebung von [H149](H149-reproduction.md), NumPy,
Pillow, FFmpeg und die privaten Aufnahmen und gespeicherten
Netzzustände der Vorgänger. Bei H156 ist der frühere H135-Stand
mit einer Million Kernzellen der gemeinsame Ausgangspunkt.
Das Labornetz sieht die gesamte gedämpfte Bildfläche und seine
eigenen Tastenkopien. Beim ersten Lernbild liegt noch die eigene
Taste k aus dem Vorgänger vor. Ein externes Labor stellt die
Bildschirme her. Die Aufgabe und die Lösung werden dem Netz
über keine zusätzliche Schnittstelle übermittelt.

## Nachlauf des Originals

ROOT bezeichnet die private Kopie des Versuchsbaums einschließlich
setup-H144, H145, H149 und ihrer Vorgänger. Die Aufrufe erneuern
die abgeleiteten Prüfberichte in der Kopie. Sie überschreiben
keine Rohaufnahmen oder Modelle. Die versiegelte Datei
H156/comparison.json enthält den Vergleich der fünf Paare und
beider Einzüge vor dem Unterricht. Der vollständige Nachlauf
verwendet das ursprüngliche Netzprogramm und misst alle
63 Endzustände. Die separate Rechnung prüft die sensorischen
Felder, Kontakte und Tasten bei den gemessenen Ankünften aus dem
Kern. Sie ist keine unabhängige Simulation des gesamten Kerns.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H156"
CHECK=$(mktemp -d "$ROOT/check-H156.XXXXXXXX")
python -B -m unittest discover -s intrinsic -t .
python -B -m intrinsic.order_video "$D"
for phase in train tests
do
    python -B -m intrinsic.order_audit "$D" "$CHECK" "$phase" --quick
    for mode in replay independent
    do
        python -B -m intrinsic.order_replay "$D" "$CHECK/$phase/$mode" "$phase" "$mode"
    done
    python -B -m intrinsic.order_audit "$D" "$CHECK" "$phase"
done
python -B -m intrinsic.order_probe "$D" "$CHECK/controls.json"
python -B -m intrinsic.pair_reversal "$D" "$CHECK/H157.json"
```

Der Kontrollvergleich berechnet zu jedem der 60 Anfänge die
gleichen 96 Unterrichtsbilder mit räumlichen Helligkeiten und
mit Häufigkeiten von 3×3-Mustern nach. Er setzt am jeweiligen
Motorzustand nach der tatsächlich gezeigten Unterrichtsfolge an.
Die alternative Ablesung gilt von Beginn der Vorschau an. Für
jede Variante endet die Rechnung mit der ersten freien Antwort.
Diese Antworten können von den vollständigen Testergebnissen
abweichen. [H157](H157.md) zerlegt die lokalen Ströme noch
einmal nach Orientierung, Achse und Abstand.

## Zwei Nachprüfungen im getrennten Einrichtungsfilm

Der ursprüngliche Aufruf von order_setup ohne --seal verlangt
ein unmittelbar vorausgehendes Kamerabild für jede leere
Arbeitsfläche. Dieser strenge Test schlägt beim H156-Original
fehl. Die nachträgliche Prüfung in [order_video](order_video.py)
bewahrt den ursprünglichen Vergleich und die ursprünglichen
Dateien. Nur bei der exakten Prüfsumme des Einrichtungsprotokolls
werden zwei Stellen gesondert behandelt.

- Vor Aufgabe 21 zeigte die Kamera beim Wiederherstellen des Gasts
  noch die vorherige Ansicht. Das letzte Kamerabild vor dem
  leeren Editor lag 5,6 Sekunden zurück. Das verlustfrei erfasste
  Ausgangsbild stimmt mit der leeren Vorlage überein. Das erste
  neue Kamerabild 2380 folgte 125 836 Mikrosekunden später.
  Dessen Textzeile war ebenfalls leer. Damit lässt sich das
  vorherige Standbild nicht zur zeitgenauen Rekonstruktion des
  Fensterwechsels verwenden.
- In der Wiederholung 21598 der letzten Ansicht lagen fünf
  Helligkeitsabweichungen über der ursprünglichen Grenze 24,
  höchstens bei 40. Die Prüfung verlangt genau die beobachteten
  Stellen und Werte. Der kleinste maximale Unterschied zwischen
  verschiedenen Zeichen in den acht großen Ansichten
  betrug 173, größer als die doppelte Abweichung. Das schließt
  eine Verwechslung mit einem anderen der gemessenen Zeichen
  durch diesen Fehler aus. Der größte Fehler der übrigen
  geprüften Bilder war 15.

Diese Prüfung betrifft die Vorbereitung vor dem ersten Lernbild.
Die vollständige Kamerafolge mit 21 602 Bildern einschließlich
20 913 Wiederholungen und die gesondert gespeicherten
verlustfreien Eingänge sind unverändert. Von den zehn leeren
und zehn fertig angezeigten Ansichten einschließlich gehaltener
Bilder wurden zusammen 20 613 Textstreifen verglichen.

## Neue Aufnahme

Für die Aufnahme gelten die Voraussetzungen von H149 einschließlich
offline verfügbarer Rust-Abhängigkeiten. In einem neuen ROOT mit
den unveränderten Vorgängern darf H156 noch nicht existieren.
Eine ausgeschaltete isolierte Kopie des H149-Gasts ist mit den
zwanzig vorbereiteten Desktops erforderlich. Die neue Kopie
GUEST wird von genau einem Labor bedient. ISO ist das lokale
Debian-13-Abbild. Der Gast bekommt keine Netzwerkverbindung,
geteilten Ordner oder Verbindung zu einem Gesprächspartner.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H156"
mkdir "$D"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.order_build "$D"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    bash observatory/guest.sh "$ISO" "$GUEST"
```

Mit dem laufenden Gast im zweiten Terminal nach Öffnung beider
Gerätesockets und mit denselben Pfaden ausführen. Für die
Aufnahme und die Nachläufe wurden separate Gruppen wie oben
verwendet. Das Labor prüft die Speicherreserve vor jedem Start.
Für die zehn Bildschirmzustände sind vorab mehr als 46 GiB
Plattenplatz verfügbar zu halten. Das Anlegen der vollständigen
Gastzustände kann lange dauern. Die Kamera schreibt auch während
solcher Pausen den Verlauf fort.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H156"
CHECK=$(mktemp -d "$ROOT/audit-H156.XXXXXXXX")
python -B -m intrinsic.order_desk "$GUEST" "$D/setup"
python -B -m intrinsic.order_setup "$D" --seal
python -B -m intrinsic.order_video "$D"
python -B -m intrinsic.order_study "$GUEST" "$D" train
python -B -m intrinsic.order_audit "$D" "$CHECK" train --quick
python -B -m intrinsic.order_study "$GUEST" "$D" tests
```

Anschließend die Nachläufe wie oben ausführen. Die Prüfung
verwendet die visuell kontrollierten RGB-Bänder des Originals.
Bei einer neuen Installation kann sich die Darstellung ändern.
Eine Abweichung ist vor einem Zusammenlegen mit dem ursprünglichen
Versuch getrennt zu untersuchen. Die Sensorbilder bleiben vollständig.
Die Zeilenmaske gehört nur zur unabhängigen Auswertung.

## Lean

Aus dem Hauptverzeichnis von NERVA_Math ausführen.

```bash
lake env lean -j2 -DwarningAsError=true research/validation/CheckOrderedFields.lean
lake env lean -j2 -DwarningAsError=true research/validation/CheckPairReversal.lean
```
