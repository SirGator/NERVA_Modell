# Linux-GUI-Pilot und Skalierungsversuch

Der erste Meilenstein ist eine wiederholbare Navigation in einer echten Linux-Desktop-VM. Der vorhandene QEMU-Adapter liest das Bildschirmbild und sendet Tastendrücke. Eine kleine Vollbildanwendung im Gast stellt Aufgaben dar und protokolliert ihren Erfolg. NERVA erhält ausschließlich Pixel und, je nach Modellkonfiguration, die Rückmeldung seiner eigenen Aktionen. Zielposition, Aufgabenstatus und Bewertung bleiben im Gast.

## Debian 13 mit Xfce

Der Desktop-Versuch verwendet das offizielle Debian-13-Xfce-Live-Image
mit einer eigenen persistenten Gastplatte. Xfce, Thunar und die übrigen
Desktop-Anwendungen laufen im Gast. QEMU zeigt das Gastfenster an und
stellt einen lokalen QMP-Socket für NERVA bereit. Die VM hat für den
Offline-Versuch keine Netzwerkkarte.

```bash
./NERVA_Modell/research/gui-pilot/debian-desktop.sh \
  /pfad/zur/debian-live-amd64-xfce.iso VM/debian13/desktop
```

Für den ersten nativen Desktop-Versuch wird Thunar im persönlichen
Ordner vorbereitet. NERVA erhält das sichtbare Gastbild und wählt Tasten
aus dem ISO-105-Layout. Gastaktionen werden über den QMP-Socket ausgeführt.
Für die Auswertung zählen die sichtbare Zielposition im Dateimanager,
Tastenspur und Entscheidungsbudget. Die vorherige A/D-Aufgabe dient als
technische Referenz für Pixelaufnahme, Tastensignale und Videoexport.

Die Echtzeitaufnahme läuft über eine zweite QMP-Verbindung. In einem
Terminal die Aufnahme vor der Desktop-Interaktion starten:

```bash
python3 NERVA_Modell/research/gui-pilot/record-desktop.py \
  VM/debian13/desktop/record.sock Messungen/GUI-Pilot/debian13-01/desktop.mp4 \
  --seconds 90
```

In einem zweiten Terminal NERVA an die laufende VM anschließen:

```bash
./NERVA_Modell/Modell/target/release/nerva-vm attach \
  "$PWD/VM/debian13/desktop/qmp.sock" --keyboard full --pulse-keys \
  --steps 720 --seed 42 --output Messungen/GUI-Pilot/debian13-01/agent
```

Der erste Desktop-Lauf am 11.12.2026 verwendete Debian 13.8, 256
Verarbeitungsneuronen und 720 Entscheidungen. Die 97,4 Sekunden lange
Aufnahme beginnt auf dem Xfce-Desktop. Thunar wurde zur Vorbereitung
per QMP geöffnet. Während des Modelllaufs erschien ein Kontextmenü,
und Thunar blieb im persönlichen Ordner. Der Lauf prüft die technische
Desktop-Anbindung und beobachtet das Verhalten bei freier Tastenausgabe.

## Pilot mit Video

1. **Ein Ziel auswählen.** Eine Leiste zeigt das sichtbare Ziel. A und D bewegen einen Cursor jeweils um eine Position. Die Aufgabe endet, sobald der Cursor auf dem Ziel landet. Start und Ziel wechseln zwischen Versuchen.
2. **Um ein Hindernis navigieren.** Ein Raster ergänzt W und S. Ziel und Hindernisse sind sichtbar. Das Raster beginnt mit kurzen Wegen und wird auf neuen Layouts ausgewertet.
3. **Zwei Schritte ausführen.** Erst ein markiertes Feld betreten, danach ein zweites. Der Gast signalisiert den Phasenwechsel sichtbar. Die Reihenfolge zählt zur Erfolgsbedingung.

Für Aufgabe 1 beginnt der Pilot mit einem festen Fenster, einer festen Auflösung und einem vorab festgelegten Budget von Entscheidungsschritten. Der Gast zählt eingegangene Tastenereignisse und schreibt Startzustand, Zustandswechsel und Erfolg mit. Eine manuelle Referenz prüft Aufgabe und Ereignislog; ein Lauf ohne Tasten muss bei voneinander getrennten Start- und Zielpositionen scheitern.

### Ausführen und aufnehmen

Der [Pilot-Runner](../gui-pilot/run.py) bootet einen isolierten Linux-Gast
mit einer grafischen Vollbildaufgabe direkt im Framebuffer. Er benötigt
einen bootfähigen x86-64-Linux-Kernel mit VESA-Framebuffer, devtmpfs und
evdev-Tastatur, außerdem QEMU, einen statisch linkbaren C-Compiler, cpio
und FFmpeg. Optional lässt sich QEMU mit `--accel tcg` ohne KVM starten.
Vom gemeinsamen Projektordner aus:

```bash
cargo build --locked --release --manifest-path NERVA_Modell/Modell/Cargo.toml
python3 NERVA_Modell/research/gui-pilot/run.py \
  --kernel /boot/vmlinuz-linux-garuda \
  --output Messungen/GUI-Pilot/versuch-01 --seed 42 --start 3 --target 5
```

Der Kernelpfad entspricht der hier verwendeten Garuda-Installation.
`episode.mp4` zeigt das Gastbild in Entscheidungsreihenfolge bei 20 Bildern
je Sekunde. Es ist eine Wiedergabe der Modellframes. `guest.log` protokolliert
die empfangenen Tastendrücke, `episode.json` den Erfolg, und
`agent/trace.csv` die Entscheidungen. Gelb markiert den Cursor, Grün
das Ziel. Die Ergebnisdateien pro Lauf getrennt halten.

Der A/D-Gast zählt je Tastendruck genau eine Bewegung. Der Runner nutzt
`--pulse-keys`, damit auch zwei aufeinanderfolgende identische Modellaktionen
als zwei Gastbefehle ankommen. Der Gast bleibt beim ersten Treffer stehen,
während der Host das Entscheidungsbudget für die Aufnahme zu Ende abläuft.

### Erste Pilotläufe

Mit 256 Verarbeitungsneuronen, Seed 42 und einem Budget von 40 Entscheidungen
erreichte der Agent von Zelle 3 aus das linke Ziel auf Zelle 1 mit zwei
A-Befehlen. Das rechte Ziel auf Zelle 5 verfehlte er. In diesem Lauf sendete
er 38-mal A und zweimal D. Die ersten beiden Aktionen waren in beiden
Läufen A. Daher wird im nächsten Vergleich neben dem Erfolg auch die
Richtung der ersten Aktion relativ zum sichtbaren Ziel ausgewertet.
Eine QMP-Referenz mit zwei D-Befehlen erreichte das rechte Ziel.
Ohne Tasten blieb der Cursor am Start.

## Messung der Schwellenhypothese
Der [vorhandene Sensomotorik-Harness](../SENSORIMOTOR.md) liefert eine Referenz
für gepaarte Größenvergleiche und eingefrorene Messphasen. Seine
Vorhersagegenauigkeit bei vorgeschriebener Exploration ist ein eigener Endpunkt.
Im GUI-Versuch bestimmt NERVAs Motorik den weiteren Aufgabenverlauf.

**Primäre Kennzahl** ist der Anteil erfolgreich abgeschlossener Episoden innerhalb eines festen Entscheidungsbudgets auf vorab zurückgehaltenen Aufgabeninstanzen. Pro Aufgabe separat auswerten. Entscheidungszahl bis zum Erfolg, ungültige Aktionen, aktive Synapsen, Spike-Zahl und reale Zeit werden separat erfasst. Eine höhere Erfolgsrate misst hier die Leistung auf diesen Aufgaben.

- **Sensorik.** Dasselbe Gastbild in unterschiedlichen Rasterauflösungen kodieren. Aktive Kanäle, Spike-Budget und Sichtbarkeit des Ziels dokumentieren. Der Runner unterstützt `--sensor-resolution 8|16|64`. Dies ergibt in der Pilotkodierung 64, 256 oder 4096 Pixelkanäle.
- **Motorik.** Auf derselben Aufgabe zwischen dem notwendigen Aktionssatz und demselben Satz mit zusätzlichen, im Gast wirkungslosen Tasten vergleichen. Der Runner unterstützt `--keyboard ad|wasd|full`. Im A/D-Gast bleibt die Zielbewegung dabei dieselbe. Die vorhandenen Modi bilden nur drei, ungleich verteilte Stufen. Für einen Schwellentest mit mehreren Stufen sind feinere, vorab festgelegte Aktionsmasken nötig.
- **Netzgröße.** 64, 128, 256, 512 und 1024 Processing-Neuronen als erste Stufen verwenden. Eingabe und Aktionssatz konstant halten. Die Verbindungsregel und das Nachbarschaftsbudget festlegen, tatsächliche Synapsenzahl und Aktivität je Lauf mitprotokollieren.

Zuerst die Faktoren einzeln bei festen Werten der anderen beiden variieren. Danach um einen gefundenen Übergang herum gezielt kreuzen, um etwa zu prüfen, ob eine höhere Bildauflösung erst bei größerem Netz hilft. Innerhalb eines Vergleichs dieselben Modell- und Aufgabenseeds verwenden. Trainings- und Testinstanzen vorab trennen und während der Testepisoden Lernen und Wachstum einfrieren. Zufallsaktionen aus demselben Aktionssatz dienen als Kontrolle. Eine Variante mit von Beginn an eingefrorener Plastizität und Topologie misst die Leistung der Initialisierung.

Vor der Bestätigungsserie auf neuen Seeds den betrachteten Größenbereich, die Stufen und die Schwellen festlegen. Ein erster Vorschlag sind höchstens drei Prozentpunkte Änderung über je zwei benachbarte Schritte vor der Schwelle, danach mindestens 15 Prozentpunkte Gewinn gegenüber der letzten Stufe des Plateaus, gehalten bis mindestens zur nächsten Stufe. Die konkreten Werte anhand des Piloten festlegen und anschließend registrieren. Die Schätzung und ihre Unsicherheit über gepaarte Seeds berichten. Mit einer glatten Sättigungskurve als Vergleich und feineren Stufen in der Übergangsregion prüfen, ob die Daten eine lokal steile Entwicklung tragen.

Die Lean-Definition `Research.GuiScaling.PlateauThenJump` beschreibt dieses
endliche Muster. `ControlledSweep` erfasst steigende Werte eines Faktors
bei festen Werten der anderen beiden. `no_constant_gain` beweist, dass bei
erfülltem Muster ein konstanter nichtnegativer Zuwachs pro Stufe ausgeschlossen
ist. Die Eingabewerte für Lean können aus reproduzierbaren Versuchsdaten erzeugt
werden. Die empirische Bestätigung, die Konfidenzintervalle und der Vergleich
mit glatten Kurven bleiben Aufgaben der Versuchsauswertung.
