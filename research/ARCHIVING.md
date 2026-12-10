# Ablage und Reproduktion

| Inhalt | Ort |
| --- | --- |
| Aktuelle Library und lokale Mechanismen | `main/NERVA/` |
| Modell und Adapter | `main/NERVA_Modell/` |
| Versuchsprotokolle und feste Konfigurationen | `research/*.md`, `research/config/` |
| Neue Harness-Ergebnisse | `research/results/<eindeutiger-laufname>/` |
| Neue VM-/Modellprotokolle | `main/Messungen/Modell/<laufname>/` |
| Historische Messreihen | `main/Messungen/Experimente/` |
| Ergebnisberichte | `main/Doku/` |

`main/` ist der aktive Arbeitsstand. Befehle aus den Projektanleitungen werden
von dort gestartet. Die benachbarten Arbeitskopien `test/` und `test copy/`
werden durch die laufende Entwicklung nicht verändert.

## Ergebnissicherung

`research/results/` ist absichtlich von Git ausgeschlossen. Ein Quellcode-Commit
sichert diese Daten nicht. Vor dem Entfernen einer Arbeitskopie muss der gesamte
benötigte Laufordner einschließlich Rohdaten, Manifest, Konfiguration,
Quellenarchiv und Prüfbelegen separat gesichert werden. Die Sicherung muss mit
den abgelegten SHA-256-Werten überprüft werden.
Für native Harness-Läufe gehört `resource-usage/` zur Sicherung,
soweit der Lauf Messdateien erzeugt hat. Jede Datei beschreibt einen
Aufruf und bindet sich über Manifest- und Binärhash an den Versuch.

Neue Versuche verwenden eigene Laufnamen. Abgebrochene Versuche und reine
Planungsstände bleiben als solche gekennzeichnet; vorhandene Ergebnisse werden
nicht überschrieben. Für quellengebundene Läufe werden vor dem Versuch die
Quellen und der Binärhash erfasst. Nachträgliche Auswertungen erhalten einen
eigenen Prüfbeleg und benennen ihren Bezug zum ursprünglichen Lauf.

Historische Quellen-, Daten- und Verifikationshashes bleiben unverändert.
Ein neuer Quellstand muss nicht mehr mit `--current` eines alten Prüfers
übereinstimmen. Die Gewichtsdiagnose erlaubt ohne diesen Schalter die erneute
Prüfung ihrer Archive und Rohdaten, unabhängig vom gegenwärtigen Build.

`Messungen/PRUEFSUMMEN.sha256` beschreibt die aktuelle Paketablage und ist von
historischen Verifikationslisten in den Laufordnern getrennt. Nur die aktuelle
Paketliste wird bei einer bewussten Änderung dieser Ablage aktualisiert.

## Videoaufnahmen von Spiel-Benchmarks

Schläger-Ball-Aufnahmen liegen lokal unter
`research/results/recordings/<laufname>/`. Die WebM-Datei zeigt die
gespeicherten Bilder, ausgeführten Motoraktionen und Ballkontakte.
Ein gepaarter Lauf mit demselben Seed und denselben Ballstarts kann
daneben dargestellt werden. Der Export baut jedes Bild aus dem
protokollierten Zustand auf und prüft den Fingerabdruck des
16 × 16 Pixel großen Sensorbildes. Beschriftungen erscheinen im
Video außerhalb dieses Felds. Die Begleitdatei hält Bildrate,
Angaben und SHA-256 der verwendeten Trial-Dateien fest.

Beispiel aus `NERVA_Modell/` mit dem gespeicherten Prüflauf zu LR-0053.

```bash
lauf=research/results/recordings/lr0053_seed16267
daten="$lauf/spielprotokoll/records"
python3 research/record_paddle_ball.py "$daten/v00000-s16267-i000.json" \
  --compare "$daten/v00000-s16267-i002.json" \
  --output "$lauf/kompletter-prueflauf.webm"
```

`--serve 16 --fps 8` zeigt die 16. Angabe als Zeitlupe.
Ohne Angabenauswahl exportiert das Werkzeug die ganze Prüfphase.
Es verwendet Python 3 mit GdkPixbuf und SVG-Lader sowie FFmpeg mit
VP9-Encoder. `--ffmpeg` kann auf ein vorhandenes lokales
FFmpeg-Binary zeigen. Das Video lässt sich im Browser als
lokale WebM-Datei abspielen.

Das Vorhersagevideo aus LR-0055 zeigt die beiden
Vorgeschichten, das gleiche aktuelle Bild, den
nativen Frühspike und das Abfangen über den
A/D-Prüfcontroller. Das Werkzeug speichert
zusätzlich ein Standbild der Vorhersagephase.

```bash
lauf=research/results/recordings/lr0055_seed16547
python3 research/record_paddle_forecast.py "$lauf/v00000-s16547-i000.json" \
  --lane 6 --output "$lauf/gleiche-bilder-andere-vorhersage.webm"
```

Das Motorvideo aus LR-0056 zeigt für beide Flugrichtungen
denselben Ball vor und nach dem Umlernen der Portbelegung.
Die Bildspur enthält getrennte Angaben für den nativen Port
und die physische Schlägerbewegung.

```bash
lauf=research/results/recordings/lr0056_seed16631
python3 research/record_paddle_motor.py "$lauf/v00000-s16631-i002.json" \
  --lane 6 --output "$lauf/umlernen-vertauschter-motorports.webm"
```

## Build-Dateien

Rust-Builds liegen in den vier jeweiligen `target/`-Ordnern und sind von Git
ausgeschlossen. Sie lassen sich mit `cargo clean --manifest-path <paket>/Cargo.toml`
entfernen und werden beim nächsten Build neu erzeugt. Abhängigkeiten im globalen
Cargo-Cache und Messdaten sind davon getrennt. Während eines laufenden Builds
wird der betreffende Buildordner nicht bereinigt.

[Projektstartseite](../../README.md) · [Architektur](../../ARCHITECTURE.md)
