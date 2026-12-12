# H166 bis H169 · Gastaufzeichnung und Nachrechnung

Die Aufrufe erfolgen aus `NERVA_Modell/research` mit der
[Umgebung von H161](H161-reproduction.md) und den drei zusätzlich
im [vollständigen H165-Nachlauf](H165-results.md) erzeugten
Netzzuständen. ROOT zeigt auf einen privaten Versuchsbaum.
Zum Prüfen vorhandener Aufnahmen direkt zu „Nachrechnung“ gehen.

Die privaten Originale umfassen H156, H159 und H161 einschließlich
ihrer Vorgänger, das Motorprogramm in setup-H144, die H162-Dateien
in setup-H162 sowie setup-H165 mit den vollständigen Zuständen
unter core. Da die Prüfsummen von Zuständen, Bildern und Aufnahmen
zur Auswertung gehören, genügt der öffentliche Quellcode allein
für die Unit-Tests und die Lean-Beweise. Er enthält keine
Gastzustände, Filmaufnahmen oder privaten Messreihen.

## Neue Gastaufzeichnung

OLD ist der Pfad des ausgeschalteten H156-Labors mit den Ansichten
`sentenceReady`, `terminalH156x20` und `terminalH156x21`.
ISO zeigt auf dieselbe Debian-13-Xfce-ISO. GUEST muss ein neuer
Pfad auf einem Dateisystem mit Kopien per Reflink sein. Wir nutzten
eine private Kopie, 4 GiB Gast-RAM, vier virtuelle Prozessoren, KVM
und keine Netzwerkkarte. Je Prozessgruppe standen höchstens 8 GiB
ohne Swap zur Verfügung. Beim Start wurden mindestens 16 000 000
KiB verfügbarer Arbeitsspeicher vorausgesetzt. Vor den sechs neuen
Gastzuständen prüft das Programm auf über 30 GiB freien Platz
im Gastverzeichnis und vor der Aufnahme auf über 16 GiB im
Versuchsverzeichnis. Auch jeder einzelne Versuch prüft den
verfügbaren Arbeitsspeicher und den freien Plattenplatz.

```bash
set -eu
umask 077
test ! -e "$GUEST"
test ! -S "$OLD/qmp.sock"
test "$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)" -ge 16000000
cp -a --reflink=always "$OLD" "$GUEST"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    bash observatory/guest.sh "$ISO" "$GUEST"
```

Im zweiten Terminal dieselben Pfade verwenden. Die Tastatur
schreibt und speichert die neuen Aufgaben in Mousepad. Nach dem
Fensterwechsel wartet das Labor auf die ruhende Oberfläche.
Die zwei vertrauten Ansichten lädt es aus der Kopie. Die
acht geprüften Schriftstreifen und die Identität aller Pixel
außerhalb dieser Streifen sind Voraussetzungen für den Start.
Während der anschließenden Modellprüfung lädt das Labor einen
der acht Gastzustände, zeigt die Vorlage und löscht sie. Der
Gast bleibt isoliert. Die Testdatei und das Terminal sind geöffnet.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H166"
test -S "$GUEST/qmp.sock" && test -S "$GUEST/record.sock" || exit 1
mkdir "$D"
python -B -m intrinsic.clause_desk "$GUEST" "$D/setup"
python -B -m intrinsic.clause_study "$D"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.clause_study "$D" --guest "$GUEST"
```

## Nachrechnung

In einer Arbeitskopie des Archivs ausführen. Die Aufnahme muss
vollständig sein. Der erste Nachlauf vergleicht den unveränderten
Simulator mit allen gespeicherten Zuständen, der zweite prüft die
Sensor- und Motorrechnung bei den aufgezeichneten Kernankünften.
Das Audit schreibt die abgeleitete Datei `H166/tests/audit.json`
neu. Die übrigen Prüfungen erhalten ein neues Verzeichnis.
Die fotografierte Aufgabenzeile wird mit der vorab geprüften Zeile
verglichen. Die Handlungsauswertung nutzt die unkomprimierten
Einzelbilder und Tastenprotokolle.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H166"
CHECK=$(mktemp -d "$ROOT/check-H166.XXXXXXXX")
python -B -m unittest discover -s intrinsic -t .
for mode in replay independent
do
    systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
        python -B -m intrinsic.clause_replay "$D" "$CHECK/tests/$mode" "$mode"
done
python -B -m intrinsic.clause_audit "$D" "$CHECK"
python -B -m intrinsic.clause_current "$D" "$CHECK/currents.json"
python -B -m intrinsic.rate_profiles "$D" "$CHECK/profiles.json"
```

Im Original durften die beiden Nachläufe mit `--follow` bereits
während der Erhebung abgeschlossene Abschnitte lesen. Am Ende
prüften beide die gesamte Aufnahme. Das Audit enthält auch
Speicherhöchstwerte der Nachläufe. Bei einer neuen Ausführung
sind Unterschiede in diesen Angaben und damit in den Prüfsummen
davon abhängiger Dateien möglich. Zu vergleichen sind besonders
die Endzustände, die Profile, die Ströme und die Tasten.

## Wiederholung des Unterrichts

H169 benötigt die unveränderten Programme von H156, H159 und
H165 und den Unterricht aus H156. Der erste Aufruf benötigt
keine Daten aus H166. Der zweite Aufruf liest die geprüften
Sensorbilder, ohne den Gast zu starten. Die Programme speichern
in einem neuen Nachbarordner zwölf vollständige Netzzustände
mit den zugehörigen Messreihen und danach die ersten drei
Fenster je Prüfung und Fortsetzung.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
R="$ROOT/setup-H169"
test ! -e "$R"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.repeat_lesson "$ROOT" "$R"
python -B -m intrinsic.repeat_audit "$R"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.repeat_probe "$ROOT/H166" "$R" "$R/probe"
```

Der lokale Bericht `course.json` nennt die Eingangsdateien,
Endzustände und Beiträge des ersten Bildwechsels. In
`probe/summary.json` stehen die drei Wahlen in der Reihenfolge
Original, gleich lange Kontrolle mit eingefrorenen Kontakten
und Weiterlernen. In einer Wiederholung dürfen sich unter
anderem die Laufzeiten der einzelnen Takte und damit die
Prüfsummen der Messreihen ändern.

## Lean

```bash
cd ../../NERVA_Math
for proof in ClauseOrder ClauseCurrent RateProfiles RepeatLesson
do
    lake env lean -j2 -DwarningAsError=true "research/validation/Check$proof.lean"
done
```
