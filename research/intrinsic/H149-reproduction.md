# H149 und H150 · Aufbau, Prüfung und Wiederholung

[Plan H149](H149.md) · [Plan H150](H150.md) · [Vorversuch H148](H148-results.md)

Die Aufzeichnungen, ausführbaren Dateien und Zustände bleiben lokal.
Für einen exakten Nachlauf sind das private H149-Archiv und die
dazugehörigen Vorgänger erforderlich. Eine frische Installation
ohne diese Dateien genügt dafür nicht. Alle Aufrufe erfolgen aus
NERVA_Modell/research. Die Python-Module verwenden NumPy. Die
Videoprüfung benötigt FFmpeg und FFprobe. Für einen Neubau werden
die drei getrennten Repositories nebeneinander und die im Lockfile
fixierten Abhängigkeiten im lokalen Cargo-Cache benötigt.

## Bereits aufgenommenen Versuch prüfen

ROOT bezeichnet das private Verzeichnis mit H145, H149, setup-H144
und den Vorstufen ab H103. AUDIT ist ein neuer Ordner neben H149.
Die Schritte schreiben die abgeleiteten Prüfberichte der betreffenden
Phase. Für einen unabhängigen Nachlauf eine private Kopie des
Archivs verwenden. Die Skripte ersetzen keine Aufnahmen, Modelle
oder gespeicherten Zustände.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H149"
AUDIT=$(mktemp -d "$ROOT/verify-H149.XXXXXXXX")
python -B -m intrinsic.context_prepare "$D"
for phase in train tests
do
    python -B -m intrinsic.context_audit "$D" "$AUDIT" "$phase" --quick
    for mode in replay independent
    do
        python -B -m intrinsic.context_replay "$D" "$AUDIT/$phase/$mode" "$phase" "$mode"
    done
    python -B -m intrinsic.context_audit "$D" "$AUDIT" "$phase"
done
python -B -m intrinsic.context_origin "$D" "$AUDIT/H150.json"
```

Der vollständige Nachlauf benutzt jedes tatsächliche Sensorbild und
jede tatsächlich ausstehende eigene Taste. Er muss die Entscheidungen,
alle protokollierten Größen außer Rechenzeiten und die Bytes der
gesamten 126 gespeicherten Endzustände reproduzieren. Die separate
Rechnung rekonstruiert aus den Bildpunkten die Muster, Grauwerte,
Ströme und Aktualisierungen. Sie prüft die optischen Impulse, die
eigenen Rückmeldungen, jede einzelne Motorzelle und die gemeinsame
Auswahl. Für den Motor verwendet sie die gemessenen Kernankünfte.
Sie simuliert den Kern selbst nicht ein zweites Mal unabhängig.

Der physische Gastfilm wird mit zehn Bildern pro Sekunde erfasst.
Das ist eine andere Zeitachse als die 32 Modelltakte zu je zehn
Millisekunden pro Sensorbild. Die Zuordnung erfolgt nach den
monotonen Zeitstempeln von Aufnahme, Entscheidung und tatsächlicher
Taste. Bei Kamerapausen wird das letzte Bild weiter angezeigt.
Die unveränderten Sensorbilder sind separat verlustfrei gespeichert.

## Erneute Aufnahme

Ein neuer privater Arbeitsbereich enthält die benötigten Vorgänger,
einschließlich H145, in der ursprünglichen Verzeichnisstruktur.
Die neue isolierte VM ist eine Kopie des ausgeschalteten H145-Gasts
mit seinen gespeicherten Bildschirmzuständen. ISO ist das lokale
Debian-13-Abbild. GUEST ist das Verzeichnis dieser Kopie. Nur ein
Prozess darf den Gast bedienen. Das Labor startet ihn ohne Netzwerk,
geteilte Hostverzeichnisse oder Gesprächspartner. Das neuronale
Programm kommuniziert ausschließlich mit dem Versuchsgerät, das
Bild und letzte eigene Taste liefert.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H149"
mkdir "$D"
AUDIT=$(mktemp -d "$ROOT/audit-H149.XXXXXXXX")
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.context_build "$D"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    bash observatory/guest.sh "$ISO" "$GUEST"
```

Der Gast bleibt im Vordergrund. In einem zweiten Terminal mit
denselben Pfadangaben und nach Öffnung der beiden QMP-Sockets folgen
die Aufnahme und die erste Prüfung. Auf dem Messrechner galten je
Dienst 8 GiB Arbeitsspeicher, kein Swap und höchstens zehn CPU-Kerne.
Das Programm prüft zusätzlich freien Arbeitsspeicher und Plattenplatz
vor jedem Start. Die ursprüngliche Einrichtung nutzt das Labor
[H136](cue_desk.py) und speichert vier weitere Dokumentansichten.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.context_desk "$GUEST" "$D/setup"
python -B -m intrinsic.context_prepare "$D"
for phase in train tests
do
    systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
        python -B -m intrinsic.context_study "$GUEST" "$D" "$phase"
    python -B -m intrinsic.context_audit "$D" "$AUDIT" "$phase" --quick
done
```

Danach den Gast kontrolliert schließen und die oben beschriebene
vollständige Prüfung ausführen. Die Geräteprüfung vergleicht unter
anderem feste Bildprüfsummen. Eine abweichende Desktop-Konfiguration
ist eine neue Bedingung. Die Einheiten für H149 erzeugen keine
Lehrbeispiele aus Testergebnissen und laden keine Zustände aus H148
oder H150.

## Ohne private Daten

```bash
python -B -m unittest intrinsic.test_dendrite intrinsic.test_context intrinsic.test_context_origin
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckDendriticCovariance.lean
lake env lean -j2 -DwarningAsError=true research/validation/CheckFirstObservation.lean
```

Die kleinen Tests prüfen die Gleichungen, die Ausgewogenheit der
Vorführungen, die Testtrennung und die Wertung zusätzlicher Tasten.
Sie liefern keine Aussage über den Erfolg im Gast.
