# LR-0086 · Daten, Reproduktion und laufende Beobachtung

[Bericht](../NDM-1.md) · [Primärplan](PLAN.md) ·
[Ersetzungsversuch](TRANSFER.md) · [Desktop](DESKTOP.md) ·
[Bedienung](../baby0/README.md) · [Größenpilot](../ndm_scale/README.md)

## Prüfung ohne Gast

Arbeitsverzeichnis ist `NERVA_Modell/research`. Rust mit lokalem
Cargo-Cache, Python mit NumPy und Pillow. Die Prüfung startet keine
VM und bedient keinen laufenden Gast. Bei benachbartem NERVA_Math
werden auch die aus den Einzelverläufen rekonstruierten Lean-Eingaben
verglichen und mit der vorhandenen Lake-Umgebung geprüft.

```bash
bash ndm_choice/verify.sh
FULL=1 WORKERS=8 bash ndm_choice/verify.sh
bash ndm_scale/verify.sh
bash ndm_desktop/verify.sh
```

Der zweite Aufruf simuliert die vollständige Rasterserie und die
Ersetzung erneut. Ein eigenes Ziel kann als erstes Argument angegeben
werden. Ohne Ziel nutzt er einen neuen temporären Ordner. Der Vergleich
schließt die neuronalen Zustandsprüfsummen ein. CPU-Zeit, RAM und
Wanduhr müssen nicht identisch sein. Die archivierten Debian-Eingaben
sind Messjournale mit Bildprüfsummen. Eine vollständige Wiedergabe
jedes Einzelbilds ist für den Tageslauf nicht vorgesehen.

## Belege

* [Messkonfiguration](results/manifest.json.gz) mit Versionen, Seeds,
  Programmen, Prüfsummen, CPU und Limits. Die Referenz-Commits bezeichnen
  die Elternstände. Der exakte Entwicklungsstand ist zusätzlich durch
  die Quell- und Binärhashes gebunden. Die beim Erstlauf verwendeten
  [Python-Startskripte](results/orchestration.json.gz) sind vor der
  Formatierung separat gesichert.
* [Technische Kalibrierung](results/pilot.json.gz) mit den drei im
  Vorabplan getrennten Stufen. Kein Anteil am Primärtest.
* [192 Einzelverläufe](results/trials.json.gz) mit Konfiguration,
  CPU- und Wandzeit in µs, Spitzen-RAM in KiB, Rohantworten und
  Ergebnis-SHA-256. Jeder Eintrag von `steps` enthält in Reihenfolge
  nächste Aktion, eingetroffene Wirkung, Bildbits, geänderte Pixel,
  aktive Zellen, Spikes, Gewichtsmeldungen, Wachstum, Spike-Prüfsumme,
  fehlende und neue Rezeptorsumme sowie Zusatzstrom des Kopiepols.
  −1 kennzeichnet keine Aktion bzw. keine Wirkung. Die Wirkung am
  Anfang eines Takts stammt von der vorherigen Aktion. Die letzte
  neue Aktion ist noch offen. Die drei möglichen Rückmeldungen an
  jeden Prüffork werden jeweils intakt, mit leerer und mit versetzter
  Erwartung durchgespielt. Die langsame Spur bleibt erhalten.
* [Sitzungen](results/sessions.csv), [Summen](results/summary.csv),
  [gepaarte Effekte](results/effects.csv), [Eingriffe](results/forks.csv)
  und [Entscheidung](results/gates.csv). `per_tick` ist der Anteil je
  400 Takte, `per_action` je tatsächlich abgegebenem Befehl und
  `free_states` eine Zahl verschiedener Bilder. `recovery_ticks` summiert
  nur beobachtete Wartezeiten bis zum nächsten anderen wirksamen Befehl.
  `censored` zählt abgebrochene Beobachtungen an der Phasengrenze.
  Für den Bootstrap werden je Serie die vier Netz- und drei
  Belegungsindizes separat gezogen, gemeinsam für alle Arme.
* [Ersetzung](results/transfer.json.gz) mit 36 gemeinsamen Anfängen
  und jeweils zwei Fortsetzungen. Rohzeilen enthalten Wahl, Wirkung,
  geänderte Pixel, Spike-Prüfsumme und Bild-SHA-256.
  [Fenster](results/transfer.csv) und [Effekte](results/transfer_effects.csv).
* [Gastjournale der Vergleichsfenster](results/desktop.json.gz)
  und [Zählungen](results/desktop.csv) aus zwölf getrennten Gästen.
  Je Start, Arm und Schritt sind die angewandte Aktion, echte
  GTK-Bestätigung, motorische Begrenzung, Uhr, neuronale Antwort und
  Bildprüfsummen beobachtbar. Neue Bilder sind bisher ungesehene
  Folgebilder. Die Spalte `functions` zählt verschiedene genutzte
  Kacheln. `use` zählt auch Wiederbenutzung derselben Kachel.

## Den laufenden Versuch beobachten

Die am 15. Dezember gestartete lokale Kampagne nutzt die private Kopie
`../../Messungen/Baby-0/desktop/ndm1`. Linux-Benutzerdienste begrenzen
die drei Hauptläufe jeweils auf 6 GiB und drei CPU-Kerne, mit einem
Zeitlimit von 40 Stunden auf der Hostuhr. Der Gast hat keine
Netzwerkkarte, die Hostprozesse des Hauptversuchs können nur lokale
Unix- und Netlink-Sockets anlegen. Der Rechner und die Benutzersitzung
müssen aktiv bleiben. Abmeldung oder Neustart können den Versuch
unterbrechen. Der Prozess startet nicht eigenmächtig erneut.

```bash
ROOT="$(realpath ../../Messungen/Baby-0/desktop)"
cat "$ROOT/../Verlauf.md"
systemctl --user status nerva-baby0-lr0086-joint
python3 -m baby0.view "$ROOT/joint"
python3 -m baby0.audit "$ROOT/joint"
```

Die Forschungsansicht ist rein lesend. Der Audit gilt dem jüngsten
vollständigen Paar und meldet neuere ungesicherte Journalbytes
getrennt. Der [Verlaufsbericht](report.py) aktualisiert sich alle
30 Sekunden. Die [Kopietests](observe.py) lesen jeden neu gesicherten
Modellstand in einen eigenen Prozess. Sie verwenden die übernommenen
Kontrollschnitte aus `ndm_probe`, ohne am Gast etwas auszuführen.
Die Datei `observations/responses.csv` vergleicht jeden Abzug mit der
ersten Aufnahme. Bildschirmtexte und Dateien im Gast sind Testdaten.
Alle manuellen Eingriffe unterbrechen die Vergleichbarkeit.

## Eigene isolierte Kampagne

Voraussetzungen und Betriebsgrenzen wie in [Baby-0](../baby0/README.md).
Für neue Läufe ein frisches, privates Verzeichnis auf einem Datenträger
mit Platz für die VM-Zustände verwenden. Der direkte Aufruf läuft im
Vordergrund. Die Referenzen und Leser können in getrennten Sitzungen
arbeiten. Die Archivierung der Vergleichsfenster erfolgt unmittelbar
nach dem jeweils ersten vollständigen Sicherungspunkt, bevor er rotiert.

```bash
umask 077
cargo build --offline --locked --release --example ndm1 --example ndm_probe
ROOT=$(mktemp -d "$(realpath ../../Messungen)/Baby-0.XXXXXXXX")
install -m 700 target/release/examples/{ndm1,ndm_probe} "$ROOT/"
bash ndm_choice/desktop.sh "$ROOT" joint
```

In weiteren Terminals mit demselben ROOT die beiden Wiederholungen
mit `frozen` und `random` anstelle von `joint` starten. Die getrennten
Kurzläufe werden mit `bash ndm_choice/replicate.sh "$ROOT"` ausgelöst.
`python3 -m ndm_choice.observe "$ROOT/joint" "$ROOT/ndm_probe" "$ROOT/observations"`
startet die Beobachtung nach dem ersten Modellschritt.
`python3 -m ndm_choice.report "$ROOT" "$ROOT/Verlauf.md" --watch`
setzt drei bereits gestartete Hauptarme voraus. Nach kontrollierter
Unterbrechung kann `bash ndm_choice/desktop.sh "$ROOT" joint --resume`
das jüngste geprüfte Paar bis zum ursprünglichen absoluten Ziel
fortsetzen. Bedienung und Sicherheitssperren sind in der
[Anleitung](../baby0/README.md) beschrieben.

## Erste Sicherungen auswerten

Nach Abschluss der neun Kurzläufe und dem ersten gemeinsamen
Sicherungspunkt aller drei Hauptgäste erfassen diese Befehle
die Journale und prüfen die gespeicherten Kopieantworten für eine
neue Kampagne. Das erste Paar muss noch aktuell sein. Bei der
laufenden Hauptkampagne ist die Erfassung bereits erfolgt.

```bash
mkdir "$ROOT/exports"
python3 -m ndm_choice.desktop --capture "$ROOT" --output "$ROOT/exports"
python3 -m ndm_choice.diagnosis --capture "$ROOT" --output "$ROOT/exports"
```

Die [isolierten Antworten](results/graph_probes.json.gz) tragen die
SHA-256-Werte der Modellzustände und Journale. Die Funktion
`ndm_choice.observe.inner` entnimmt dem geprüften NDM1-Zustand den
eingebetteten NDM0-Datensatz und übergibt ihn an den bestehenden
Rust-Prozess `ndm_probe`. [Rückmeldungen](results/residuals.csv) sind
dem vorherigen Befehl zugeordnet. Vollständige Gastspeicherabbilder,
Modellzustände und etwaige Bedienernachrichten bleiben lokal.

## Gegenprüfung des historischen Stands

Nach Auslagerung des gemeinsamen Gewebecodes stimmten alle 147
ursprünglichen nativen NDM-0-Verläufe einschließlich der Stundenstufe
erneut mit dem LR-0085-Archiv überein. Das alte Desktop-Replay
reproduzierte alle 200 Antworten sowie beide Modellzustände. Beim
neuen Aufbau wurden alle 192 Sitzungen, 36 Aufnahmezustände und
72 Fortsetzungen mit identischem deterministischem Ergebnis wiederholt.
Der [Größenpilot](../ndm_scale/README.md) hat eine eigene Prüfung.

```bash
LONG=1 bash ndm0/verify.sh
bash ndm_desktop/verify.sh
bash ndm_scale/verify.sh --full
```

Der normale Clippy-Lauf übersetzt die Beispiele. Eine strikte
Prüfung mit `-D warnings` scheitert an bestehenden Warnungen aus den
älteren Szenarien und der übernommenen RGB-Umwandlung. An diesen
Stellen wurden keine Simulationseigenschaften geändert.
