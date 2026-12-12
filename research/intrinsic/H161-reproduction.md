# H161 bis H164 · Wiederholung und Prüfung

Aus `NERVA_Modell/research` mit der Umgebung von
[H156](H156-reproduction.md) und [H159](H159-results.md) ausführen.
Die drei Repositories liegen nebeneinander. ROOT ist der absolute
Pfad zu einer privaten, beschreibbaren Kopie des Versuchsbaums.
Benötigt werden die unveränderten Vorläufer einschließlich
setup-H144 mit dem geprüften Motorprogramm, H156 mit seinen
Unterrichtsbildern, H159 mit Prognose und Testprotokoll sowie
deren Abhängigkeiten. Die Programme prüfen die Versionen der
Quellen, Versuchspläne und Binärdateien. Ein Git-Checkout allein
enthält weder Gastabbild noch Bildfolgen und Speicherstände.

## Neue Aufnahme in der VM

Diesen Abschnitt bei einem vorhandenen H161-Archiv überspringen.
Für eine neue Aufnahme muss `$ROOT/H161` noch frei sein. OLD
bezeichnet den ausgeschalteten H156-Gast mit den gespeicherten
Ansichten `sentenceReady`, `terminalH156x20` und `terminalH156x21`.
ISO verweist auf dasselbe Debian-13-Xfce-Abbild. GUEST ist ein
neuer privater Pfad auf demselben Dateisystem. Im Original
wurden vor dem Start mindestens 16 000 000 KiB verfügbarer
Arbeitsspeicher geprüft. Der Lauf prüft zusätzlich vor jedem
Durchgang seine Speicherreserve. Mehr als 16 GiB freier Platz
im Versuchsbaum sind beim Aufnahmestart erforderlich.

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

Im zweiten Terminal dieselben absoluten Pfade setzen. Erst
bei verfügbaren Gerätesockets fortfahren. Das Labor speichert
die vier neuen Texte über simulierte physische Tasten im Gast.
Die bekannte Darstellung wird aus dem gespeicherten Desktop
geladen. Alle sechs Bilder werden vor der Modellprüfung erfasst.
Die vorab geprüften Schriftzeilen sind an die Darstellung dieses
Gasts gebunden. Die gesamte Prüfung der Aufträge wird in einem
durchgehenden Kamerastrom aufgezeichnet.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H161"
test -S "$GUEST/qmp.sock" && test -S "$GUEST/record.sock" || exit 1
mkdir "$D"
python -B -m intrinsic.duration_desk "$GUEST" "$D/setup"
python -B -m intrinsic.duration_study "$D"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.duration_study "$D" --guest "$GUEST"
```

## Archivprüfung ohne Gast

Das Audit erneuert `H161/tests/audit.json` in der privaten
Arbeitskopie. Alle anderen neuen Berichte und Nachweise erhalten
ein eigenes Verzeichnis. Die Nachläufe vergleichen alle
Taktmessungen und Endzustände mit dem Original. Die unabhängige
Rechnung setzt bei den erfassten Kernankünften an und berechnet
unter anderem die Sensorfelder und die Motorik erneut. Der
historische Sonderfall von [H163](H163-results.md) ist an die
beiden ursprünglichen Bildprüfsummen gebunden. Weitere Abweichungen
bei Neuaufnahmen erfordern eine eigene Prüfung.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H161"
CHECK=$(mktemp -d "$ROOT/check-H161.XXXXXXXX")
python -B -m unittest discover -s intrinsic -t .
for mode in replay independent
do
    python -B -m intrinsic.duration_replay "$D" "$CHECK/tests/$mode" "$mode"
done
python -B -m intrinsic.duration_audit "$D" "$CHECK"
for h in H159 H161
do
    python -B -m intrinsic.learning_lag "$ROOT/$h" "$CHECK/$h.json"
done
python -B -m intrinsic.panel_history "$D" "$CHECK/panel.json"
python -B -m intrinsic.context_threshold "$ROOT" "$CHECK/threshold.json"
```

Die letzten drei Auswertungen sind voneinander unabhängig.
H162 berechnet erste Entscheidungen unter anderen zeitlichen
Zuordnungen. H163 wiederholt die vollständigen Läufe mit
abweichenden Bildschirmfolgen bis zur ersten verschiedenen
Handlung. H164 prüft die sieben Paare je Vorlagenzelle.
Keines der Programme überträgt Ergebnisse an den Gast.

## Lean

```bash
cd ../../NERVA_Math
for proof in CueDuration LearningLag ContextThreshold
do
    lake env lean -j2 -DwarningAsError=true "research/validation/Check$proof.lean"
done
```
