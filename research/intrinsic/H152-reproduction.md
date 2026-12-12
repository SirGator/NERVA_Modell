# H152 bis H154 prüfen

[Messung](H152-results.md) · [Bildmuster](H153-results.md) · [Zeitfenster](H154-results.md)

Die Aufrufe erfolgen aus NERVA_Modell/research. Benötigt werden
die Umgebung von [H149](H149-reproduction.md) und die privaten
Archive einschließlich der gespeicherten Motorreferenz aus
setup-H144. ROOT ist das übergeordnete Verzeichnis dieser Archive.
Videos, Zustände, Bilder und Rohdaten werden lokal aufbewahrt.
Eine frische Installation der drei Repositories allein enthält
diese Daten nicht.

## Unabhängiger Nachlauf

Für die Prüfung mit einem neuen Ausgabeordner eine private Kopie
des Versuchsbaums verwenden. Die Prüfung schreibt die abgeleitete
Datei H152/tests/audit.json. Sie ersetzt keine Rohdaten.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H152"
CHECK=$(mktemp -d "$ROOT/check-H152.XXXXXXXX")
python -B -m unittest discover -s intrinsic -t .
python -B -m intrinsic.layout_replay "$D" "$CHECK/replay"
python -B -m intrinsic.layout_audit "$D" "$CHECK/replay"
python -B -m intrinsic.layout_panel "$D" "$CHECK/panel.json"
python -B -m intrinsic.pattern_probe "$D" "$CHECK/H153.json"
python -B -m intrinsic.cue_timing "$D" "$CHECK/H154.json"
```

Der vollständige Nachlauf prüft jede vom Modell zurückgegebene
Größe außer der Zeit für die Berechnung und vergleicht alle
48 Endzustände byteweise. Die zusätzliche unabhängige Prüfung
rekonstruiert die Bildverarbeitung, die lokalen Ströme und die
Motorentscheidungen unter den gemessenen Ankünften aus dem Kern.
Sie ersetzt keine unabhängige Simulation des gesamten Kerns.

Die Erfassung verwendete den Stand
[ad78641](https://github.com/SirGator/NERVA_Modell/tree/ad78641f43a127182ea72dd440bda7a0c00e26c7/research/intrinsic).
Die Prüfung der Xfce-Schaltfläche beruht auf einer nachträglichen
Sichtprüfung. In den Bildstreifen des betroffenen Falls sind exakte
Prüfsummen für dieses Archiv hinterlegt. Bei einer erneuten Aufnahme
kann diese Abweichung fehlen oder an anderer Stelle auftreten.
Daher ist die strenge Archivprüfung für die Originalreihe bestimmt.

In H153 enthält jedes Ergebnis in trials unter single die
Ablesung ausschließlich im ersten freien Fenster. Unter keys
steht der vollständig ersetzte Anfang. Die zugehörigen Tabellen
stehen auf der obersten Ergebnisebene und unter prefix. In H154
geben die drei Stellen der Kennung von links nach rechts Vorschau,
Vorlage und erstes freies Fenster an. Bei pair bedeutet 1 Tausch,
bei rate schnelle Abnahme. Alle diese Eingriffe finden an
gespeicherten Messungen statt.

## Neuaufnahme

Eine neue isolierte Kopie des ausgeschalteten H149-Gasts muss
die schon angelegten Bildschirmzustände enthalten. Das lokale
ISO-Abbild, der Gastordner und die H149-Archive müssen zueinander
passen. Der Gast bleibt ohne Netz und ohne geteilte Ordner.
GUEST benennt die neue Kopie. ISO bezeichnet das Debian-Abbild.
Den Gast separat wie bei H149 starten.

```bash
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    bash observatory/guest.sh "$ISO" "$GUEST"
```

Die Messung verwendet in einem zweiten Terminal einen neuen ROOT
mit den benötigten Vorgängern. Der Gast muss beide lokalen
Gerätesockets bereitstellen. Die Aufnahme setzt mehr als 12 GiB
freien Plattenplatz und die pro Start geprüfte Speicherreserve voraus.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
mkdir "$ROOT/H152"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.layout_study "$GUEST" "$ROOT/H152"
```

Die vorbereiteten Dokumente werden vom Labor ausschließlich
über die GUI angezeigt und formatiert. Das Modell sieht die
fertige Ansicht. Die laborgesteuerten Schritte sind im Gastfilm
enthalten. Es gibt keinen zusätzlichen Dialogkanal.

## Lean

Im Hauptverzeichnis des getrennten Repositorys NERVA_Math ausführen.

```bash
lake env lean -j2 -DwarningAsError=true research/validation/CheckPooledPattern.lean
lake env lean -j2 -DwarningAsError=true research/validation/CheckCueTiming.lean
```
