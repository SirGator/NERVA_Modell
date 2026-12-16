# Geschlossener Kontextversuch im echten Debian-Gast

[Versuchsplan](PLAN.md) · [Sitzungsdaten](results/sessions.csv) ·
[Messarchiv](results/observations.json.gz)

Der Versuch verwendet das vorhandene native NDM-2-Modell und
das [isolierte Baby-0-Labor](../baby0/README.md). Zwei
unabhängige Netzstarts durchlaufen je zwei tatsächlich
auf dem Bildschirm hergestellte Startdarstellungen. Jede
Kombination wird mit aktiver Plastizität, eingefrorenem
Modell und Zufallsaktion in einem eigenen QEMU-Gast geprüft.
Alle Gäste starten ohne Netzwerk mit schreibgeschützter
Live-ISO. Laufende Entwicklungsinstanzen bleiben
außerhalb der Verbindungen des Harnesses.

Der Host gibt vollständige RGB8-Bilder an den Rust-Prozess.
Er stellt den jeweils gewählten Tastendruck, Klick oder
die Bewegung physisch zu und gibt das nächste Bild
zurück. Die Gastquittung dient der externen Prüfung.
Der Modellprozess wird nach Schritt 48 aus seinem
Checkpoint neu hergestellt. Vor und nach dieser Pause
muss dieselbe UI-Aufnahme vorliegen.

Der verworfene Bildvergleich verwendet einen identischen
NDM-2-Zustand einschließlich ausstehender Aktionskopie.
Je eine Kopie erhält das gesehene Folgebild oder die
Aufnahme vor der Aktion. Die Ausgaben dieser Kopien
werden im Gast nicht ausgeführt. Die Störprobe misst
eine Wirkung des Bildinputs auf den beobachteten
Organismus. Leerlauf, Zeigeränderung, Quittung und
Auslösung einer Kachel bleiben unterschiedliche Maße.

## Ergebnisse

Zwölf frische Gäste absolvierten insgesamt **1.152
geschlossene Schritte**. Alle Kaltstarts lieferten
dasselbe unvorbereitete Bild. Innerhalb jeder Startdarstellung
waren die vorbereiteten RGB-Bilder ebenfalls bytegleich.
Alle zwölf Modellprozesse setzten bei Schritt 49 aus dem
validierten Zwischenzustand fort. Die ursprünglichen
Entwicklungsinstanzen liefen getrennt vom Harness.

| Arm | Schritte | Sichtbare Änderungen | Tasten- und Klickquittungen | Wirksame Kachelaktionen | Verschiedene Kacheln je Sitzung im Mittel |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plastisch | 384 | 381 | 172 | 54 | 2 |
| Eingefroren | 384 | 370 | 184 | 47 | 2 |
| Zufällig | 384 | 360 | 180 | 50 | 2 |

Der plastische Arm lag bei wirksamen Kachelaktionen
gegenüber jeder Kontrolle in zwei der vier gepaarten
Sitzungen vorn. Er bildete je Sitzung sieben NDM-2-Felder
und veränderte Gewichte und Kontaktzahlen. Der gemeinsame
Startwert lag bei 16.048 Kontakten. Im plastischen Arm
lag der Endwert zwischen 16.133 und 16.160. In beiden
Kontrollarmen blieb er bei 16.048. Der Vergleich betrifft
damit den gesamten vorhandenen Lernarm. Die kurze Messung
liefert keinen belastbaren Verhaltensvorteil.

Im Bildfork bei Schritt 12 änderte das tatsächlich
empfangene Folgebild in **12 von 12** Fällen den Spikecode
gegenüber dem vorherigen Bild. In **2 von 12** Fällen
änderte sich die nächste Aktion, einmal im plastischen
und einmal im eingefrorenen Arm. Der in der Sitzung
verwendete Bildpfad war in allen zwölf Forks exakt
reproduzierbar. Die Störprobe erfasst damit den Beitrag
sichtbarer Rückmeldung zu Spikes und Handlungsauswahl.

Alle 1.152 nativen Modellantworten und die zwölf Zwischen-
und zwölf Endzustände wurden aus den archivierten RGB-Bildern
exakt reproduziert. Der Median der realen Dauer je Gast
betrug 37,68 Sekunden einschließlich Boot und Prüfungen.
Ein technischer Vorlauf endete wegen eines relativen
Checkpoint-Pfads im separaten Arbeitsverzeichnis des
Rust-Prozesses. Die vollständige Messreihe wurde mit
korrigiertem Pfad in frischen Gästen aufgenommen.

Die beiden Startdarstellungen wurden je Netz und Arm in
getrennten Sitzungen geprüft. Eine Zuordnung gelernter
Aktionen beim Wechsel zwischen beiden Zuständen im selben
fortgesetzten Modell bleibt offen. Der zugrunde liegende
[NDM-2-Kontextspeicher](../NDM-2.md) ist eine
Referenzarchitektur für den synthetischen nativen Kontextversuch.

## Reproduktion

Aus `NERVA_Modell/research` ausführen. Die veröffentlichten
Daten bestehen aus Messwerten, Hashes und Prüfsummen.
Für die exakte Wiederholung der nativen Aktionen sind
die privaten RGB-Rohdaten der ursprünglichen Testgäste nötig.
Die erneute Aufnahme in neuen Gästen ist eine neue Messung.

```bash
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cargo build --offline --locked --release --example ndm2 -j 3
work=$(mktemp -d ../../Messungen/context-desktop-XXXXXXXX)
install -m 700 target/release/examples/ndm2 "$work/ndm2"
export BABY0_BINARY="$work/ndm2"
python3 -B -m context_desktop_loop.study run "$work/guests" --workers 3
python3 -B -m context_desktop_loop.study export "$work/guests" "$work/export"
python3 -B -m context_desktop_loop.study verify "$work/export" --private "$work/guests"
```

Die Archiv- und Tabellenprüfung läuft ohne VM.

```bash
python3 -B -m context_desktop_loop.study verify context_desktop_loop/results
```
