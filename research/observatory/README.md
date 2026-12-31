# Netzbeobachtung in Debian 13

[Intrinsische Plastizität und der Vergleich mit Paar-STDP](INTRINSIC.md) ·
[Langzeitvergleich mit Ratenkorrektur, Abbau und Motorzubau](RATE_COMPARISON.md) ·
[Warum wird NERVA bei weiterem Lernen stiller?](ATTENUATION.md) ·
[Wiederkehrende Synapsen, Bildinformation und Verhalten auf derselben Entwicklungslinie](LINE_RESEARCH.md) ·
[Freie Debian-Beobachtung, Dunkelphasen und Kontaktabbau](OPEN_LINE.md)

NERVA läuft auf dem Host. QEMU liefert die ganze Gastanzeige und nimmt
Tastatur- und Zeigerereignisse entgegen. Im Gast wird für diesen Versuch
kein NERVA-Programm benötigt. Ein lokaler Betrachter liest die
aufgezeichneten Messwerte. Die Modellverbindung akzeptiert nach der
Konfiguration nur noch Bildpfade und die eigenen ausgeführten
Motorkanäle. Kein zusätzlicher Kanal für Anwendungsnamen, Objekte, Ziele, Testwerte oder
Beweise erreicht das Netz. Die Versuchsleitung schreibt neue Aufträge ausschließlich in die Datei
`Aufgabe.txt` auf dem Gastdesktop. Der Inhalt ist dem Netz erst zugänglich,
wenn die Datei sichtbar geöffnet ist. Voröffnungen sind als eigene
Entwicklungsbedingung ausgewiesen.

[Primärer Sensory-Forschungspfad auf dem Debian-Desktop](../SENSORY_DESKTOP_RESEARCH.md)

[Motorische Stille und Langzeitbetrieb](../SENSORY_TIEFENRECHERCHE.md) ·
[Messungen an den Motorzuflüssen](MOTOR_INPUT.md) ·
[Forschungsziel von einer Stunde bis 30 Tage](../SENSORY_LANGZEITFORSCHUNG_GOAL.md) ·
[Zeitplan und Fortschritt](#zeitplan-und-fortschritt)

[Lernschwellen, Messabstände und vorübergehende Erfolge](THRESHOLDS.md) ·
[Schriftgröße, ruhende Schreibmarke und sichtbare Endzeilen](TYPE.md) ·
[Motorpausen und Dateiprüfungen ohne externen Takt](REST.md) ·
[Sichtbare Korrektur, Demonstration und widersprüchlicher Unterricht](PACED.md) ·
[Lernraum, lokaler Dialog und Transfer ohne Partner](SOCIAL.md) ·
[Längere Übung und verzögerte Ausgabe](DELAY.md) ·
[Kausale Sensorprüfung](CHANNELS.md) ·
[Dateiaufträge und Uhrenkontrolle](DOCUMENT.md) · [Buchstaben im Terminal](GLYPHS.md) ·
[Historische Panelaufgaben](DESKTOP.md) · [Millionenversuch](MILLION.md) ·
[Versuchsplan](PLAN.md) · [Ergebnisse und Wissensstand](RESULTS.md) ·
[Messprogramm](../examples/observe.rs) · [Eingriffe](../examples/intervene.rs) ·
[Formale Grundlagen](https://github.com/SirGator/NERVA_Math/blob/main/research/lean/Research/Model/Observation.lean)

## Aufnahmen und Sichtung

Filme, Rohdaten, VM und wiederherstellbare Verläufe bleiben lokal
außerhalb der drei Git-Repositories. Jeder vollständige Film zeigt die
gesamte Kamerazeit vom Start der Aufzeichnung bis zum Nachlauf. Auch
externe App-Wechsel, erfolglose Aktionen und Rechenpausen sind enthalten.
Boot, Modellaufbau, Wiederherstellung und abschließendes Speichern der
VM liegen außerhalb der Kamerazeit. Die Offline-Gegenproben steuern
keine zweite VM und werden in den Messprotokollen ausgewertet.

| Datei im privaten Laufverzeichnis | Inhalt |
|---|---|
| `guest.mp4`, `clock.jsonl` | Fortlaufendes Gastbild, tatsächliche Aufnahmezeiten, etwaige Wiederholungen |
| `frames/` | Verlustfreie, über RGB-Inhalt und Abmessungen adressierte Sensoreingaben |
| `actions.jsonl` | Tatsächliche Geräteereignisse mit Zeit und Herkunft |
| `meta.json`, `journal.jsonl` | Konfiguration, Quellstände, Programm- und ISO-Hash, Messwerte, Zeit, Aktionen |
| `header.json.gz`, `windows/` | Zellpositionen, Anfangsstruktur, Stichprobe, Ereignisse und Strukturänderungen |
| `Messfilm.mp4`, `Kurzfilm.mp4` | Gast und neuronale Messungen, normal und dreifach beschleunigt |
| `render.json` | Zuordnung jedes Kamerabilds zum Messfenster und zur externen Steuerung |

Die obere Filmzeit läuft in Wiedergabesekunden. Die Laufzeit beruht
auf der monotonen Hostuhr ab Kamerastart. Im Film bleibt ein Wert bis
zum nächsten Messpunkt stehen. Die Simulationszeit läuft nur während
der Modellfenster, bei Fortsetzung ab dem alten Stand. Während einer
langen Rechnung zeigt der Betrachter die letzte abgeschlossene Messung.
Der Gast läuft weiter. Die Aufzeichnung nutzt ein zweites QMP-Socket
mit zehn Bildern pro Sekunde. Eine überzogene Frist wird durch Wiederholung
des letzten Bildes dokumentiert. Kein Zwischenbild wird erfunden.
Die Kurzfassung enthält bei 30 Bildern pro Sekunde dieselbe Bildfolge.

## Reproduktion

Vorausgesetzt werden Linux mit KVM und Benutzerzugriff auf /dev/kvm,
eine Debian-13-Live-ISO mit Xfce, QEMU, qemu-img, bsdtar, flock, FFmpeg
mit libx264 und drawtext, ffprobe, Python mit Pillow, Rust und Node.js.
Die im übergeordneten Projektordner vorhandenen QEMU-Werkzeuge werden
bevorzugt. Alternativ wird der Suchpfad verwendet. Die Befehle beginnen
in `NERVA_Modell/research`.

```bash
umask 077
export STATE="$PWD/../../VM/debian13/beobachtung"
export OUT="$PWD/../../Messungen/Beobachtung/versuch"
mkdir -p "$OUT"
cargo build --locked --release --example observe --example intervene
(cd ../Dashboard/frontend && npm ci && npm run observer)
bash observatory/guest.sh /pfad/zur/debian-live-xfce.iso "$STATE"
```

Den Gast im ersten Terminal laufen lassen. Die weiteren Befehle laufen
mit denselben Pfaden in einem zweiten Terminal. Das Skript startet
Debian mit vier virtuellen CPUs und 4 GiB, ohne Netzwerkkarte, Freigaben
oder Zugangsdaten des Hosts. Für ein neues Labor zuerst das Startbild
kontrollieren. Erst nach vollständigem Start des Desktops den
Ausgangszustand einmalig anlegen. Ein vorhandener Snapshot wird bei
neuen Läufen wiederverwendet.

Für eine lange freie Erkundung kann ein neues reguläres Labor mit
`--keep-display-awake` starten. Das Gastprofil deaktiviert
Bildschirmschoner, Energiesparabschaltung und Light Locker in der
isolierten Sitzung. Das vollständige Debian-Desktopangebot bleibt
verfügbar. Der Beobachter speichert die Prüfsumme des Gastprofils in
der Checkpoint-Kette. Neue Labore mit demselben Basisabbild und
Gastprofil erhalten bytegleiche Initramfs-Dateien. Dieses Profil
lässt sich mit dem schreibgeschützten Quellenmedium kombinieren.

```bash
bash observatory/guest.sh "$ISO" "$STATE" --keep-display-awake
```

Für ein Labor mit Quellenmedium steht `--keep-display-awake`
hinter `--library "$LIBRARY_IMAGE"`.

Für lokale Lernquellen kann ein neues Labor zusätzlich ein
schreibgeschütztes Dateisystem erhalten. Lege begutachtete Dateien
in `$LIBRARY_FILES` ab. Verwende für `$STATE` ein neues Labor.

```bash
mkdir -p "$OUT"
LIBRARY_IMAGE=$(mktemp "$OUT/library-XXXXXXXX.img")
truncate -s 256M "$LIBRARY_IMAGE"
mkfs.ext4 -F -L NERVA-LIB -d "$LIBRARY_FILES" "$LIBRARY_IMAGE"
bash observatory/guest.sh "$ISO" "$STATE" --library "$LIBRARY_IMAGE"
```

In Thunar erscheint das Medium als `NERVA-LIB`. Der Desktop-Host
prüft den Nur-Lese-Status des Laufwerks und erfasst die Prüfsumme
der Quellen im Versuchsjournal. Ein fortgesetzter Gast verwendet
das ursprünglich registrierte Medium.

```bash
python3 - <<'PY'
from pathlib import Path
import os
from observatory.rig import session, request
with session(Path(os.environ["STATE"]) / "qmp.sock") as stream:
    request(stream, "screendump", filename=str(Path(os.environ["OUT"]) / "start.ppm"))
    print(request(stream, "human-monitor-command", **{"command-line": "info snapshots"}))
PY
# Einmalig beim neuen, leeren Labor nach Sichtung von start.ppm
python3 - <<'PY'
from pathlib import Path
import os
from observatory.rig import session, snapshot
with session(Path(os.environ["STATE"]) / "qmp.sock", timeout=900) as stream:
    snapshot(stream, save=True, name="desktop")
PY
```

Jeder Aufruf benötigt ein neues Laufverzeichnis. Pro Gast steuert ein
Versuchsprozess die Eingaben. Der Betrachter kann gleichzeitig laufen.

Für die primäre Lernumgebung überlässt `--independent-desktop` die
Anwendungswahl dem Modell. Falls ein Auftrag angegeben ist, legt die
Versuchsleitung die geschlossene Datei `Aufgabe.txt` vor der Übergabe an.
Ohne Auftrag beginnt die Sitzung auf dem gespeicherten Desktop.
Das Profil bleibt beim Wiederaufnehmen eines gemeinsamen Gast- und
Modellcheckpoints erhalten.

Mit `--decision-frames-only` speichert der Host pro Modellfenster
das tatsächlich gesehene Bild, native Messwerte und die Geräteereignisse.
Der zweite Bildschirmabgriff für einen durchgehenden Film entfällt.
Die Entscheidungsprüfung und die Wiederholung aus den tatsächlich
gesehenen Bildern bleiben verfügbar. Diese Einstellung eignet sich
für längere Aufzeichnungen mit geringerem Bedarf an Videodaten.

```bash
python3 -m observatory.live "$STATE" "$OUT/start" --independent-desktop \
  --mode desktop-peak --keyboard full --resolution 64 --distributed --verify \
  --task "Write the word BLUE in a new document and save it." --steps 40 --checkpoint
python3 -m observatory.live "$STATE" "$OUT/continued" --mode desktop-peak \
  --resume "$OUT/start" --steps 24 --checkpoint
```

In kontrollierten Referenzläufen kann die Versuchsleitung Anwendungen
gezielt bereitstellen und wechseln.

```bash
python3 -m observatory.live "$STATE" "$OUT/transfer42" --seed 42 \
  --steps 180 --rgb --verify --checkpoint --name Transfer42 \
  --apps thunar mousepad thunar
python3 -m observatory.live "$STATE" "$OUT/return42" --steps 102 \
  --resume "$OUT/transfer42" --apps continue ristretto --name Wechsel42
python3 -m observatory.live "$STATE" "$OUT/pointer43b" --steps 120 \
  --seed 43 --rgb --verify --mode pointer --name Zeiger43 \
  --apps ristretto mousepad thunar
python3 -m observatory.serve "$OUT/transfer42" --port 8767
```

[Lokaler Betrachter](http://127.0.0.1:8767/) mit Archiv oder laufendem
Verzeichnis. Das Gastbild im Browser ist die jeweils verwendete Eingabe.
Pause und Zeitsprung bewegen nur den Betrachter. Ein Klick auf den
Status wechselt bei einem laufenden Versuch zur neuesten Messung.
Bei einem abgeschlossenen Lauf startet die Wiedergabe am Ende neu.
Der Betrachter bindet ausschließlich an die lokale Loopback-Adresse.
Die Auswertung und die Ansichten schreiben nichts ins Modell.

**Fortsetzung.** `--checkpoint` sichert Gast und vollständiges CPU-Modell.
`--resume` lädt beides mit der ursprünglichen Gerätebelegung. Altdaten
ohne Binärabbild werden aus dem vollständigen Verlauf rekonstruiert.
Dafür muss die gleiche ausführbare Datei verwendet werden. Über
`NERVA_OBSERVER_BINARY` lässt sie sich nach einem Neubau auswählen.

Für längere freie Exploration arbeitet der Treiber auf einem einzelnen
gemeinsamen Checkpoint weiter. Sechs Abschnitte mit je 12.000 Fenstern
zu 50 ms ergeben eine Stunde Modellzeit. Die Hostzeit hängt von der
Bildaufnahme, den Geräteintervallen und dem neuronalen Schritt ab.

```bash
python3 -m observatory.continuous "$STATE" "$START_CHECKPOINT" "$CAMPAIGN" \
  --blocks 6 --windows 12000 --delay 0.4
python3 -m observatory.exploration "$START_CHECKPOINT" "$CAMPAIGN/block-01" \
  --block-windows 1200 --live
```

Jeder abgeschlossene Abschnitt liefert einen eigenen Gast- und
Modellcheckpoint. Der Treiber prüft die Modelluhr, Prüfsummen und
die Abstammung vor dem nächsten Abschnitt. Befehle und Logs liegen
im Laufverzeichnis. Der geplante Gesamtumfang und der Fingerabdruck
des Startcheckpoints stehen in `campaign.json`.

Sobald der Gast nach einem Ausfall wieder per QMP erreichbar ist,
lädt derselbe Aufruf mit `--resume` den gespeicherten Plan.
Abgeschlossene Abschnitte werden geprüft. Der erste fehlende
Abschnitt setzt vom letzten gültigen Gast- und Modellcheckpoint
fort. Teiljournale und Logs bleiben im bisherigen Verzeichnis.
Ein neuer Versuch erhält das Suffix `-retry-1` oder die nächste
freie Nummer. Der aktive Versuchsprozess hält die Sperre auch,
wenn sein Treiber unterbrochen wird.

```bash
python3 -m observatory.continuous "$STATE" "$START_CHECKPOINT" "$CAMPAIGN" \
  --blocks 6 --windows 12000 --delay 0.4 --resume
```

Eine laufende Auswertung mit `--live` liest nur vollständig
geschriebene Journalzeilen.
Bei mehreren Abschnitten werden alle aufeinanderfolgenden Verzeichnisse
in zeitlicher Reihenfolge angegeben.
Der Geräte-Audit prüft abgeschlossene Abschnitte einer freien
Sitzung einschließlich der übernommenen Zeigerposition und der
noch ausstehenden Aktionsrückmeldung. Mit `--through` prüft er
auch den Anfang eines laufenden Abschnitts. Dazu muss ein
weiteres vollständiges Beobachtungsfenster vorliegen, dessen
Aufnahmezeit die letzte geprüfte Geräteaktion eingrenzt.

```bash
python3 -m observatory.audit_task "$START_CHECKPOINT" "$CAMPAIGN/block-01"
python3 -m observatory.audit_task "$CAMPAIGN/block-02" --through 1152
```

Ein gepaarter Versuch mit motorischer Homöostase lädt für
jeden Arm denselben nativen Modellcheckpoint und denselben
Startsnapshot eines separaten Gasts. Der Eingangs-Sollwert ist
der variierte Parameter. Das Beobachterprogramm aktiviert nur
die motorischen Wartungsuhren. Gewichtslernen und strukturelle
Entwicklung sind während der Probe deaktiviert. Der Audit
prüft Regelbereich, Topologieänderungen und Geräteereignisse.

```bash
for rate in 50 35; do
  python3 -m observatory.live "$STATE" "$OUT/rate-$rate" \
    --carry-model "$START_CHECKPOINT" --carry-observer "$SOURCE_OBSERVER" \
    --independent-desktop --mode desktop-peak --decision-frames-only \
    --steps 160 --delay 0.4 --motor-homeostasis-input-rate "$rate"
  python3 -m observatory.audit_task "$OUT/rate-$rate"
  python3 -m observatory.mirror "$OUT/rate-$rate" "$OUT/mirror-$rate" \
    --carry-observer "$SOURCE_OBSERVER"
done
```

`STATE` enthält den mit `savevm desktop` angelegten Startsnapshot.
Für die Prüfung beider Arme lassen sich die Bildfingerabdrücke
im jeweiligen ersten Journaleintrag vergleichen. `mirror` spielt
die Kamerafolgen ab und vergleicht den finalen CPU-Checkpoint.

Mit `--motor-homeostasis-learning` bleibt die im Quellcheckpoint
aktive synaptische Lernregel mitsamt ihren Spuren aktiv. Die
Topologie bleibt während dieser Vergleichsbedingung fest.
Mit `--checkpoint` lassen sich Gast und CPU-Modell zusammen
sichern. `--resume` und `observatory.continuous` übernehmen
Eingangs-Sollwert, Wartungsuhren und Lernzustand aus dem
Checkpoint. Für einen Replay mit zusätzlichem Neustart kann
`observatory.mirror` innerhalb des Journals über `--split N`
eine weitere Checkpoint-Grenze setzen.

Für eine Offline-Diagnose kann `journal.process` mit
`motor_arrival_audit=True` gestartet werden. Das native
Beobachterprogramm zeichnet dann pro Fenster synaptische
Ankünfte an Motorzellen auf, gruppiert nach Zielzelle und
exaktem Modellzeitpunkt. Jede Zeile enthält Ziel-ID,
Zeitpunkt in Mikrosekunden, Anzahl der Ankünfte und ihre
summierte vorzeichenbehaftete Amplitude. Die Option
nutzt die aufgezeichneten Beobachtungsereignisse und
ist standardmäßig aus.

`motor_integration_audit=True` zeichnet für Motorzellen
die tatsächlichen Integrationsereignisse auf. Jede Zeile
enthält Ziel-ID, Modellzeit, Potenzial vor und nach der
Integration, Feuerschwelle, Ende der Refraktärzeit,
aufsummierten Eingang und das Spike-Ergebnis. Damit lässt
sich das Verhalten an den Integrationsgrenzen auswerten.

`--motor-homeostasis-metaplasticity` ergänzt im aktiven
Lernarm die vorhandene lokale Anpassung der motorischen
LTP- und LTD-Faktoren. Die bisherigen STDP- und Ratenspuren
bleiben beim Zuschalten erhalten. Das Journal speichert die
Bedingung. Fortsetzung und Replay prüfen den gespeicherten
Regelzustand. Für einen gepaarten Vergleich starten beide
Arme aus demselben Quellcheckpoint und Gast-Snapshot.

`--start-snapshot NAME` wählt für einen neuen unabhängigen
Lauf einen vorbereiteten Anwendungssnapshot. `--stop-marker`
akzeptiert Label, Referenzjournal, Fensternummer und die vier
Koordinaten eines exakten RGB-Ausschnitts. Bei einem Treffer
wird das Kamerabild separat archiviert. Das Modell verarbeitet
dieses Bild nicht und der Host sendet keine weitere Aktion.
Der Geräte-Audit prüft den Ausschnitt und die zeitliche Grenze.
Eine fortgesetzte Sitzung übernimmt die Marker ihres Vorgängers.

Mit `observatory.visual_events --transition KONTEXT EFFEKT`
und `--action` lassen sich wiederholte Beobachtungen eines
konkreten Effekts aus ausgewählten RGB-Markern zählen. Als
Gelegenheit gilt ein Fenster mit sichtbarem Kontext, in dem
der Effekt noch fehlt. Der Effekt muss ab dem nächsten Bild
für `--min-windows` Fenster sichtbar bleiben. Die Auswertung
zählt die vollständige gesendete Aktion, andere Aktionen und
inaktive Fenster getrennt. `--min-separation` steuert den
Mindestabstand zur ersten Beobachtung. Die Metrik beschreibt
beobachtete Wiederholungen unter demselben sichtbaren Kontext.

Für eine Offline-Probe kann ein Modellzustand aus einem noch
nicht abgeschlossenen Journal rekonstruiert werden. Der
Treiber lädt den gemeinsamen Vorgängercheckpoint, prüft die
Abstammung und reproduziert Motorausgaben, Spikezählungen und
Modellzeit bis zum gewählten Fenster. Die tatsächlichen
Aktionskopien bleiben erhalten. Bei einem fehlenden oder
abweichenden Fenster entsteht kein neuer Modellcheckpoint.
Die Rekonstruktion liefert ein CPU-Modell für kontrollierte
Proben. Der separate Gastzustand stammt weiterhin aus einem
gemeinsamen Checkpoint.

```bash
python3 -m observatory.reconstruct "$START_CHECKPOINT" "$INCOMPLETE_BLOCK" \
  "$OUT/model-probe" --windows 1152
```

Für einen neuen Gast mit demselben Netz genügt `--save-model`. Der
Folgelauf verwendet `--carry-model` mit einer neuen Aufgabe oder einem
freien Desktop. Das Netz übernimmt auch die ausstehende Kopie der
letzten tatsächlich gesendeten Aktion. Die Bedienoberfläche wird aus
dem Basis-Snapshot neu aufgebaut. `--start-current` nimmt für eine
neue freie Sitzung den vorbereiteten laufenden Gast und speichert
das Bild vor der Übergabe.
Die Vorgeschichte ist kein frischer Start und wird in den Metadaten
verknüpft. Es werden nur vertrauenswürdige eigene lokale Zustände
geladen. Die Prüfsummen erkennen versehentliche Änderungen.

Für einen expliziten Transfer mit einem neueren Beobachter prüft
`--carry-observer` die Programmdatei der Quellsitzung. Der neue
native Beobachter prüft anschließend den gespeicherten Zustand und
die geerbte Modellkonfiguration. Optional lässt sich beim Übergang
die bereits unterstützte lokale Helligkeitsanpassung einschalten.
Die normale Fortsetzung mit `--resume` setzt den ursprünglichen
Beobachter und das passende gemeinsame Gast- und Modellabbild voraus.

```bash
python3 -B -m observatory.live "$NEW_STATE" "$OUT/carried" \
  --carry-model "$CHECKPOINT" --carry-observer "$ORIGINAL_OBSERVER" \
  --independent-desktop --start-current --mode desktop-peak \
  --visual-exposure --decision-frames-only --steps 256 --checkpoint
```

Ein unabhängiger Beobachter kann den Transfer aus dem
Originalcheckpoint und den aufgezeichneten Bildern nachspielen.
Mit `--split` prüft er zusätzlich den Neustart innerhalb der
Sitzung und vergleicht den finalen CPU-Zustand bytegenau.

```bash
python3 -B -m observatory.mirror "$OUT/carried" "$OUT/mirror" \
  --carry-observer "$ORIGINAL_OBSERVER" --split 128
```

```bash
python3 -m observatory.live "$STATE" "$OUT/first" --save-model --fixed-clock \
  --task "Show the contents of the current directory in a terminal." \
  --keyboard full --mode desktop-peak --distributed --verify --steps 140
python3 -m observatory.live "$STATE" "$OUT/second" --carry-model "$OUT/first" \
  --task "List the entries of this folder in a terminal." --fixed-clock \
  --mode desktop-peak --steps 140
python3 -m observatory.native_check "$OUT/second" "$OUT/restart-test" --split 37
```

`native_check` vergleicht alle protokollierten neuronalen Messwerte mit
einer durchgehenden und einer neu gestarteten Wiedergabe. Ausgenommen
ist die Rechenzeit. Bei neueren Läufen muss die SHA-256 des gespeicherten
Endzustands auch mit dem Original übereinstimmen. Speicherung nach
sauberem Abschluss, keine automatische Rettung laufender Fenster.

**Steuerung.** `--keyboard navigation` hat sieben Ausgänge,
`full` verwendet das ISO-Layout mit Modifikatoren. `--mode tap` tippt,
`held` hält bis zur nächsten Änderung, `pointer` verwendet die sieben
Ausgänge für Richtungen, Linksklick, Rechtsklick und Abwärtsscrollen.
Bei absolutem Gerät wird eine normierte Position integriert und am
Bildrand begrenzt. Die Kopie kodiert den an QEMU geschickten Kanal.
Die tatsächliche Wirkung ist erst im nächsten Kamerabild zu sehen.
Extern gestartete Programme werden vom Modell nicht als eigene Taste
zurückgelesen. `continue` setzt ohne externen Start fort.

## Hemisphären und Gewebe im Desktop-Beobachter

Für neue Netze lässt sich die Anfangsverschaltung des
[regulären Modells](../../Modell/README.md#hemisphären-und-innere-verschaltung)
direkt in `observatory.live` wählen. Ohne zusätzliche Optionen bleibt
der räumliche Kern aktiv. Eine einzelne gemischte Hemisphäre ist eine
eigene Vergleichsbedingung. Die räumlichen Regionen des Beobachters
bleiben in beiden Fällen erhalten.

| Option | Wirkung beim Aufbau |
|---|---|
| `--hemispheres 4` | Vier möglichst gleich große Teile der mit `--seed` gemischten Kernzellen |
| `--hemisphere-sizes 96,64,48,48` | Eigene Teilgrößen, zusammen gleich `--cells` |
| `--bridges 1` | Pro Zelle eine ausgehende Verbindung zum nächsten Teil. Voreinstellung bei mehreren Teilen, bei einem Teil null |
| `--layers 4` oder `--clusters 4` | Pro Teil vier gleich große Schichten oder Gruppen. Ohne beide Optionen bleibt die lokale Verschaltung gemischt |
| `--fixed-topology` | Unterbindet Neubildung und Abbau. Gewichtsanpassung und Homöostase bleiben im lernfähigen Modell aktiv |

Der [Vergleich von 52 Konfigurationen](PARTITIONS.md) lässt sich
[ohne laufenden Gast](partition_replay.py) prüfen. Er verwendet
ein archiviertes Eingabebild und vergleicht die durchgehende
Verarbeitung mit drei Wiederaufnahmen. Die
[Bauanleitung](#zeitplan-und-fortschritt) setzt die Programmdatei
für diesen Test.

```bash
python3 -B -m unittest observatory.test_partitions
python3 -B -m observatory.partition_replay --jobs 4 --check
```

Für einen ersten echten Gastversuch braucht man die oben beschriebene
isolierte Umgebung mit vorbereitetem Snapshot `desktop` und einen
neuen Ausgabeordner. Der folgende Aufruf lässt das Modell tatsächlich
im Testgast handeln. Verwende für jede Variante einen eigenen Gast.

```bash
python3 -B -m observatory.live "$STATE" "$OUT/h4-clusters" \
  --independent-desktop --mode desktop --keyboard full --cells 256 \
  --hemispheres 4 --clusters 4 --seed 32024 --resolution 16 \
  --split-desktop-motor --desktop-direction-regulation --desktop-button-regulation \
  --visual-exposure --verify --steps 20 --delay 0.4 --decision-frames-only --checkpoint
python3 -B -m observatory.audit_task "$OUT/h4-clusters"
```

Die Einstellungen stehen in `meta.json` unter `config.hemispheres`,
die Zellkennungen in `header.json.gz` unter `hemispheres.parts`.
Bei einer Wiederaufnahme übernimmt der Beobachter die ursprüngliche
Einteilung aus dem [Modellstand](../../Modell/README.md#neuronalen-zustand-direkt-fortsetzen).
Das gewachsene Netz bleibt bestehen. Eine widersprüchliche Einteilung
wird abgewiesen. Die Geräteprüfung berechnet die erwarteten Gruppen
erneut aus dem Startwert und der verwendeten Sensorkodierung.

## Zeitplan und Fortschritt

Die Entwicklungslinie `free01` wurde im siebten Abschnitt unterbrochen.
Der [Wiederherstellungsbericht](FREE01_RECOVERY.md) unterscheidet den
gemeinsam gespeicherten Stand von Gast und Modell bei 62.853 Fenstern,
den rekonstruierten Modellstand bei 72.890 und die zwei gesonderten
Debian-Fortsetzungen. Wie sich beide Umgebungen entwickeln, zeigt
der [Vergleich der Aktionsfolgen](INTRINSIC_GUESTS.md).

Der [Zeitplaner](longitudinal.py) benötigt für eine reine
Planrechnung nur die Python-Standardbibliothek. Er öffnet keinen Gast
und schreibt keine Dateien. Die Beispiele beginnen im Ordner
`NERVA_Modell/research`.

```bash
python3 -B -S -m observatory.longitudinal --delay 0.4
```

Jede Zeile unter `horizons` nennt den kumulativen Bedarf an Fenstern,
die Anzahl der Standardabschnitte zu 12.000 Fenstern und die seit
der vorigen Schwelle zusätzlich erforderlichen Abschnitte. Bei
400 ms Sollabstand pro Fenster ergeben sich für eine Stunde
neuronaler Zeit 72.000 Fenster und acht Stunden am Host.
`nominal_host_seconds` ist das Produkt aus Sollabstand und Gesamtzahl
der Fenster. Der Parameter `--delay` dient hier nur der Kalkulation.
Ohne Messordner bleiben `observed` und `model_time_reached` leer.

Für den gemessenen Fortschritt benötigt man zusätzlich Pillow,
den ursprünglichen Beobachter und die lokalen Sitzungsdateien.
Über `NERVA_OBSERVER_BINARY` wählt man die exakt zum gespeicherten
Lauf passende Programmdatei. Bewahre sie mit der jeweiligen
Versuchsreihe auf. Für **neue Versuche** lässt sich der Beobachter
separat mit der festgelegten Framework-Version bauen. Das folgende
Beispiel lässt den Standardpfad `target/release/examples/observe`
unverändert und setzt lokal verfügbare Rust-Abhängigkeiten voraus.

```bash
python3 -B -S -m sensory_model.build --offline --test --observer
export NERVA_OBSERVER_BINARY="$PWD/target/desktop-observer/release/examples/observe"
export NERVA_INTERVENE_BINARY="$PWD/target/desktop-observer/release/examples/intervene"
python3 -B -m unittest observatory.test_native observatory.test_longitudinal
```

Die zweite Programmdatei dient Gegenproben auf Kopien. Beim
festgelegten Build vermerken Kopfdatei und Laufprotokoll unter
`framework_revision` den tatsächlich eingebundenen NERVA-Stand.
Der im benachbarten Verzeichnis ausgecheckte Stand kann abweichen.

Gib die Ordner von `observatory.continuous` derselben Linie in
zeitlicher Reihenfolge an. Der erste enthält die erste Stufe,
der zweite setzt deren letzten gemeinsamen Sicherungspunkt fort.

```bash
python3 -B -m observatory.longitudinal "$CAMPAIGN"
python3 -B -m observatory.longitudinal "$CAMPAIGN" "$NEXT_CAMPAIGN"
```

Die Auswertung prüft die Herkunft, Dateien, Fenstergrenzen, Aktionen,
Aktionskopien und gegebenenfalls den Kontrollzwilling je abgeschlossenem
Abschnitt. Vor dem ersten offenen Abschnitt endet die Zählung mit
`unsealed`. Bei einem bestätigten visuellen Halt zählen die tatsächlich
beobachteten Fenster bis zum Halt (`visual_stop`). Wiederholungen nach
unvollständigen Versuchen zählen einmal. Die Auswertung unterbricht
bei widersprüchlicher Herkunft oder einem Sprung der Modelluhr.
`sealed` bezeichnet vollständig protokollierte Abschnitte. Die Prüfung
kann die Wiederherstellbarkeit eines Gast-Snapshots und den Erwerb
einer Fähigkeit nicht bestätigen.

| Feld unter `observed` | Bedeutung |
|---|---|
| `model_elapsed_us` und `model_age_us` | Zusätzlich verarbeitete neuronale Zeit seit der ersten Quelle und Gesamtalter einschließlich Vorgeschichte |
| `host.calendar_span_seconds` | Zeit zwischen Erstellung des ersten und Abschluss des letzten gewerteten Abschnitts einschließlich dazwischenliegender Pausen |
| `host.model_seconds_per_calendar_second` | Quotient aus zusätzlicher Modellzeit und dieser Kalenderspanne, sofern die Spanne positiv ist |
| `host.block_calendar_seconds` | Summe der Kalenderdauern der gewerteten Abschnitte |
| `host.clock_to_last_decision_us` | Summe der monotonen Zeit von Beobachtungsbeginn bis zur letzten Entscheidung je Abschnitt, ohne nachfolgende Geräte- und Speicherarbeit |
| `host.model_compute_us` | Summe der vom Beobachter gemessenen Rechendauern für Aktionsrückmeldung und Modellschritte |
| `guest_seconds` | Bleibt leer, bis die Gastzeit unabhängig erfasst wird |
| `observations` | Ausgabemöglichkeiten, Fenster mit aktiver Ausgabe, Impulse, gebildete und abgebaute Kontakte |

Die Handlungsgelegenheiten im Sinne der Aufgabe müssen separat
bestimmt werden. Ein freier Ausgabekanal belegt weder ein erreichbares
Bedienelement noch eine erfolgreiche Handlung.

## Messungen, Kontrollen und Filme

```bash
python3 -m observatory.compare "$OUT/transfer42" "$OUT/controls42"
python3 -m observatory.probes "$OUT/transfer42" "$OUT/pointer43b" "$OUT/ablation"
python3 -m observatory.scale "$OUT/transfer42" "$OUT/pointer43b" "$OUT/series"
python3 -m observatory.scale "$OUT/transfer42" "$OUT/pointer43b" "$OUT/matched" --matched-rule
python3 -m observatory.gain "$OUT/transfer42" "$OUT/pointer43b" "$OUT/gain"
python3 -m observatory.gain "$OUT/transfer42" "$OUT/pointer43b" "$OUT/contacts" --by-contacts
python3 -m observatory.live "$STATE" "$OUT/million42" --seed 42 --steps 12 \
  --cells 1000000 --rgb --distributed --apps thunar --name Million42
python3 -m observatory.mirror "$OUT/million42" "$OUT/baremillion42"
```

Für den kleinen Vergleich `--cells 256` und einen neuen Ordner verwenden.
Die vorab gewählte Gewichtsskala wird mit `--motor-scale 0.2222222222222222`
explizit eingestellt. Der unabhängige Prozess `mirror` kann schon beim
Vorliegen der Metadaten parallel zum Versuch beginnen. Er benötigt bei
der Million zusätzlichen Arbeitsspeicher für ein zweites Netz. Er erhält
genau dieselben Eingaben. Gemessen wird die Gleichheit der Ausgaben.
Die Zeit des Gastes und die Ressourcennutzung können sich bei
gleichzeitigen Prozessen ändern.

Die Filmproduktion benötigt ein fertig aufgezeichnetes Verzeichnis,
den dazu passenden lokalen Betrachter und Chromium über Playwright.
Für das Beispiel ist der Betrachter von `transfer42` auf Port 8767 aktiv.

```bash
npm install --prefix "$OUT/tools" playwright
"$OUT/tools/node_modules/.bin/playwright" install chromium
NODE_PATH="$OUT/tools/node_modules" node observatory/movie.cjs "$OUT/transfer42" 8767
python3 -m unittest discover -s observatory -t .
node --test observatory/test_movie.cjs
cargo test --locked --release --example observe --example intervene
```

Der Export weist fehlende Kameraabdeckung ganzer Modellfenster zurück.
Ein Drehbuch erzeugt keine neuronale Aktivität. Für den
angezeigten Zeigerbefehl oder die Tastenbezeichnung maßgeblich sind die ausgegebenen
Kanäle. Einzelne Tastenimpulse sind kürzer als das Kameraintervall.
Die exakten Zeitpunkte stehen im Geräteprotokoll. Die visuelle Anzeige
nennt die letzte Ausgabe.

## Lesen der Diagramme

* Direkte Aktivität. Zellen sind nach gemessener Position innerhalb
  der Population projiziert. Acht Kernoktanten sind geometrische
  Partitionen. Die vorhandenen Sensor-, Motor- und Kopiepopulationen
  sind architektonisch vorgegeben. Ein Oktant ist kein Funktionsnachweis.
* Raten. Spikes pro Zelle und Sekunde in jedem 50-ms-Fenster, ohne
  Glättung. Erregende und hemmende Zellen sind eine zweite Aufteilung.
  Die farbigen Balken zeigen zehn 5-ms-Intervalle, begrenzt auf volle
  Deckkraft bei einem Spike pro Zelle und Intervall. Das Verfahren ist
  MEG-inspiriert. Es simuliert weder Felder noch Blutfluss.
* Spektrum. Einseitige Amplitude der mittleren Zellrate nach Abzug
  des Mittelwerts, rechteckiges Fenster, bis zu 120 Messfenster mit
  je zehn Abtastungen. Nyquist-Grenze 100 Hz. Kurze Abschnitte haben
  entsprechend geringe Frequenzauflösung. Ein Maximum allein beweist
  keine anhaltende Oszillation.
* Struktur. Momentaufnahme alle 20 Fenster, oberhalb 10.000 Zellen
  alle 200. Der angegebene Stand kann älter als die aktuelle Gesamtzahl
  sein. Rund 2.048 Zellpositionen plus alle Motorausgänge und Kopien,
  bis zu 1.800 Einzelkanten. Die systematische Stichprobe kann bei
  regelmäßiger Anordnung sichtbare Streifen bilden. Zwischen großen
  Gruppen werden deshalb die vollständigen Kantensummen verwendet.
* Wege. Echte gerichtete Ankünfte im aktuellen Zeitfenster, einschließlich
  Ankünften der Stärke null. Positive und negative Amplituden werden
  getrennt addiert. Daneben stehen Struktur zum Snapshot-Zeitpunkt
  und Pearson-Korrelation der regionalen Spikezahlen im sichtbaren
  Verlauf. Bei konstanter Reihe fehlt der Korrelationswert.
* Einzelereignisse. Bis 32.768 Spikes der ausgewählten Zellstichprobe
  je Fenster. Die Anzahl weiterer ausschließlich aggregierter Spikes
  steht in der Ansicht. Alle regionalen Summen umfassen das gesamte
  Netz. Membranwerte sind Zustände am Fensterende.
* Plastizität. Die gestrichelte Kurve summiert die Beträge der gemessenen
  Gewichtsänderungen. Mehrere Änderungen derselben Kante zählen mehrfach.
  Neubildung, Abbau und Homöostase sind separate Ereignisse.
* Ressourcen. CPU in Prozent eines Kerns und residenter Speicher des
  Modellprozesses. GPU und VRAM beziehen sich auf das ganze abgefragte
  Gerät und werden etwa einmal pro Sekunde nachgeführt. Fehlende Werte
  bleiben leer. Die Versuche rechnen neuronal auf der CPU.

`--motor-homeostasis-current-limit` legt für einen neuen
Versuchsarm eine endliche, nichtnegative Obergrenze des
motorischen Eigenstroms fest. Der Standardwert ist 0.
Desktopjournal, Fortsetzung und Replay übernehmen die
gewählte Grenze. Ein nativer Neustart mit abweichender
Grenze wird abgelehnt. So lassen sich eigene Versuchsarme
mit demselben Ausgangsmodell und unterschiedlichen
Grenzen für den Eigenstrom vergleichen.

Ein einzelnes Desktopbild lässt sich in einem
kontrollierten Replay ersetzen. Beide Varianten verwenden
denselben Modellcheckpoint und dieselben aufgezeichneten
Aktionskopien. Das Ergebnis enthält Bild- und
Checkpoint-Hashes sowie die Fenster mit abweichenden
Motorvektoren und dekodierten Befehlen. `--learning`
wählt eingefrorene Gewichte, STDP oder STDP mit
Metaplastizität. Der alternative Lauf muss dasselbe
Ausgangsmodell und dieselbe Modellkonfiguration verwenden.

```bash
NERVA_OBSERVER_BINARY="$replay_observer" python3 -m observatory.visual_substitution \
  "$reference" "$alternate" "$parent_observer" "$report" \
  --window 2 --horizon 16 --learning adaptive
```

Gepaarte Anschlussblöcke mit und ohne Metaplastizität
lassen sich in gleich langen Modellzeitabschnitten
auswerten. Das Werkzeug prüft gemeinsamen
Modellursprung, Startbild, Versuchsparameter und
Geräteereignisse. Im laufenden Block muss bereits
ein weiteres Beobachtungsfenster aufgezeichnet sein,
damit der Audit das Ende des gewählten Präfixes
abgrenzen kann.

```bash
python3 -m observatory.paired_exploration "$control" "$adaptive" "$report" \
  --through 400 --chunk 200
```

Der Vergleich kann auch auf spätere Anschlussblöcke
angewandt werden. Die Auswertung verfolgt dafür die
versiegelten Vorgängerjournale bis zum gemeinsamen
Modellursprung und prüft die geerbte Regelkonfiguration
und Modellzeit entlang der Kette.

Wenn eine Gast-Sicherung das Monitor-Zeitlimit
überschreitet, kann QEMU die begonnene Sicherung
anschließend fertigschreiben. Ein vollständig
aufgezeichneter Anschlussblock kann dann aus
seinem letzten regulären Checkpoint rekonstruiert
werden. Beide Schritte benötigen denselben
ursprünglichen Observer wie das Journal:

```bash
NERVA_OBSERVER_BINARY="$observer" python3 -m observatory.reconstruct \
  "$parent" "$incomplete_block" "$replay" --windows "$window_count"
python3 -m observatory.recover_checkpoint "$guest" "$incomplete_block" "$replay" "$recovered"
```

Die Wiederherstellung setzt voraus, dass der Gast
noch pausiert ist und QEMU den erwarteten benannten
Snapshot für alle beteiligten Datenträger meldet.
Sie verifiziert das Replay und die Geräteereignisse
und schreibt einen neuen, fortsetzbaren Ordner. Der
ursprüngliche unvollständige Ordner bleibt als
Versuchsnachweis erhalten.

Bei neueren unabhängigen Desktopblöcken bleibt bei
einer Zeitüberschreitung am Ende der Beobachtung der
native Modellstand mit Journal-Hash erhalten. Sobald
QEMU den erwarteten Gast-Snapshot bestätigt, kann
`recover_checkpoint` den Block direkt prüfen. Dafür
wird `"$incomplete_block"` sowohl als zweites als
auch als drittes Argument angegeben. Der Block bleibt
bis zum erfolgreichen Audit als unvollständig markiert.

Für jeden Abschnitt zählt die gepaarte Auswertung
auch, welche unterschiedlichen Aktionskombinationen
schon in einem früheren Anschlussblock vorkamen.
Der kurze Block, der das Modell in die Anwendung
überführt, dient weiterhin als gemeinsamer
Ausgangspunkt. Er wird in diese Zählung nicht
einbezogen. Dieselbe Kombination kann in mehreren
Abschnitten vorkommen. Die Abschnittszahlen lassen
sich daher nicht zu einer Zahl unterschiedlicher
Kombinationen für den Gesamtlauf addieren.

Die Reihenfolge wirksamer Zeigerverschiebungen
lässt sich abschnittsweise gegen zufällig
umgeordnete Verschiebungen prüfen. Die Eingabe
ist ein fortgesetzter Desktopblock. Der
Geräte-Audit prüft vor der Auswertung die
tatsächlich gesendeten Ereignisse.

```bash
python3 -m observatory.motion_order "$block" "$report" \
  --through 600 --chunk 200 --permutations 5000 --seed 54
```

Mehrblockläufe lassen sich während der Ausführung
prüfen. Der Kampagnen-Audit prüft versiegelte
Journale, Modell-Hashes, Vorgänger und
Geräteereignisse und schreibt pro Block einen
Bericht. Ohne `--pid` endet die Prüfung am ersten
noch nicht versiegelten Block. Mit `--pid` verfolgt
sie den angegebenen laufenden Kampagnenprozess.

```bash
NERVA_OBSERVER_BINARY="$observer" python3 -m observatory.campaign_audit \
  "$campaign" "$reports" --pid "$campaign_pid"
```
