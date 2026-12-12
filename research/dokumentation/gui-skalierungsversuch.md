# Linux-GUI-Pilot und Skalierungsversuch

In Debian 13 laufen zwei getrennte Versuche. In Thunar bewegt sich ein
rekurrentes Netz frei durch den Dateimanager. Eine [GTK-Aufgabe](../gui-pilot/navigation-task.py)
prüft zusätzlich, ob eine spezialisierte Schaltung aus sichtbaren
Bewegungen die Wirkung zweier Tasten lernen kann. In beiden Fällen liest
der Host das Gastbild über QMP und sendet Tastendrücke. Die Bewertung
der Aufgabe findet im Gast statt. Der Agent liest weder Gastdaten noch
die numerische Anzeige des Ziels. Alle Befehle beginnen im gemeinsamen
Projektordner, sofern kein anderer Ordner angegeben ist.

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

### Freie Navigation in Thunar

Thunar im persönlichen Ordner öffnen. Das Navigationsprofil erlaubt
Pfeiltasten, Enter, Escape und die Rücktaste. Bei `attach` ist es die
Voreinstellung. Für den historischen Versuch gibt es weiterhin
`--keyboard full --pulse-keys`.

Die Echtzeitaufnahme läuft über eine zweite QMP-Verbindung. In einem
Terminal die Aufnahme vor der Desktop-Interaktion starten.

```bash
python3 NERVA_Modell/research/gui-pilot/record-desktop.py \
  VM/debian13/desktop/record.sock Messungen/GUI-Pilot/debian13-01/desktop.mp4 \
  --seconds 90
```

In einem zweiten Terminal NERVA an die laufende VM anschließen.

```bash
./NERVA_Modell/Modell/run-demo.sh attach \
  "$PWD/VM/debian13/desktop/qmp.sock" --keyboard navigation --sensor-resolution 16 \
  --steps 720 --seed 42 --output Messungen/GUI-Pilot/debian13-01/agent
```

Der erste Desktop-Lauf am 11.12.2026 verwendete Debian 13.8, 256
Verarbeitungsneuronen und 720 Entscheidungen. Die 97,4 Sekunden lange
Aufnahme beginnt auf dem Xfce-Desktop. Thunar wurde zur Vorbereitung
per QMP geöffnet. Während des Modelllaufs erschien ein Kontextmenü,
und Thunar blieb im persönlichen Ordner. Der Lauf prüft die technische
Desktop-Anbindung und beobachtet das Verhalten bei freier Tastenausgabe.

Der frühe Zwischentest vom 11. Dezember mit **sechs Ausgängen**
(`debian13-navigation`) dauerte 69,5 s. Das Motorprotokoll nennt
vier Pfeiltasten, Enter und Escape. Über 720 Entscheidungen ergaben
sich 169 Escape, 88 Pfeil abwärts, 47 Enter und 416 Ruhefenster.
Nach dem externen Start von Thunar öffnete sich Music. Der Ordner
blieb bis zum Ende sichtbar. Diese Zwischenfassung ist im späteren
Sieben-Tasten-Profil nicht exakt enthalten. Aus einem Vergleich der
beiden Verläufe lässt sich kein isolierter Effekt der Rücktaste
bestimmen. Der Lean-Abgleich unten gilt nur für sieben Kanäle.
Die lokalen SHA-256-Werte sind
`749f7030746da6c273e626f4f95891bdce9086c27c9f85ce7289ee911e475487`
für die Entscheidungen und
`bf56c3a814d02cba4ba0e7e5be61fec31952c6749a73a4a1c4a01ef8a69912db`
für die Motorzählungen.

Mit dem Navigationsprofil öffnete das Modell bei Seed 42 und 16×16
Bildkanälen die Ordner Music und Templates und kehrte jeweils zurück.
Thunar wurde vor dem Start des Modells geöffnet. Im Lauf entfielen
133 Impulse auf die Rücktaste, 33 auf Escape, 30 auf Pfeil abwärts und
24 auf Enter. In 500 Schritten wurde keine Taste gedrückt. Die starke
Bevorzugung der Rücktaste und drei ungenutzte Pfeilrichtungen begrenzen
die Aussagekraft. Der Lauf hatte kein vorgegebenes Suchziel.

Die Aufnahme unter `Messungen/GUI-Pilot/debian13-navigation-parent/desktop.mp4`
zeigt 69,1 Sekunden am Stück. Alle 720 Entscheidungen wurden mit dem
Lean-Decoder aus den sieben Spikezahlen pro Zeitschritt nachgerechnet.
Der Abgleich lässt sich in `NERVA_Math` erneut ausführen.

```bash
lake build Research
lake env lean --run research/validation/CheckGuiTrace.lean \
  ../Messungen/GUI-Pilot/debian13-navigation-parent/agent
```

### A/D-Aufgabe im GTK-Fenster

Das Startskript installiert `nerva-task` bei der Erstanlage einer eigenen
Gastplatte. Beim nächsten Start desselben Gasts entfällt die Option
`--navigation-task`. Bestehende Gastplatten bleiben dabei unverändert.

```bash
./NERVA_Modell/research/gui-pilot/debian-desktop.sh \
  VM/debian13/debian-live-13.8.0-amd64-xfce.iso VM/debian13/aufgabe --navigation-task
```

Im Gast über Alt+F2 `nerva-task` starten. Das Fenster muss vollständig
sichtbar und fokussiert sein, mit der Standard-Skalierung von Xfce.
Der [Host](../examples/desktop_navigation.rs) findet das Fenster an den
drei orangefarbenen Balken und liest ein 64×64-Raster. Der Mauszeiger
im Aufgabenfenster ist ausgeblendet, da er bei den ersten Versuchen
eine zweite helle Markierung auf der Zielzeile erzeugte. Bei uneindeutigen
Markierungen bricht die Messung ab.

```bash
cargo run --locked --release --manifest-path NERVA_Modell/research/Cargo.toml \
  --example desktop_navigation -- VM/debian13/aufgabe/qmp.sock \
  Messungen/GUI-Pilot/aufgabe-01/normal
```

Für den zweiten Durchgang mit Escape schließen, `nerva-task --reversed`
starten und den Host mit einem neuen Ausgabeordner starten. Der Host
erhält keine Information über die Belegung. R setzt die Aufgabe zurück,
die Leertaste wechselt zwischen Episoden. Beide Befehle gehören zur
Versuchssteuerung. Die erste Phase führt AAA, DDD, AAA, DDD aus. Danach
wählt das eingefrorene Modell die A/D-Tasten jeweils selbst. Eine neue
Kopie desselben trainierten Zustands beginnt jede der acht Testaufgaben.
`trace.csv` und die 64×64-Bilder dokumentieren die Entscheidungen.

Für die Filmaufnahme den obigen Recorder am Socket `VM/debian13/aufgabe/record.sock`
starten. Mit `--seconds 10 --stop-file /tmp/nerva-aufnahme-fertig` läuft
er ab zehn Sekunden weiter, bis die zuvor fehlende Datei angelegt wird.
Das dokumentierte Video `Messungen/GUI-Pilot/debian13-lerntest/desktop.mp4`
zeigt beide Durchgänge in einer einzigen Aufnahme von 101,8 Sekunden
bei 1280×800 Pixeln und zehn Bildern pro Sekunde.

| Tastatur im Gast | Erreichte Testziele | Tasten bis zum Ziel in Testreihenfolge |
|---|---:|---|
| A links, D rechts | 8/8 | DD, A, D, A, AA, D, A, D |
| A rechts, D links | 8/8 | AA, D, A, D, DD, A, D, A |

Die aufgezeichneten Bilder bestätigen in allen 16 Fällen den kürzesten
Weg. Die Schaltung kennt die Geometrie der Aufgabe. Gelernt wird die
Zuordnung der Bewegung zu den beiden Tasten. Das Ergebnis gilt für diese
eindimensionale Aufgabe.

## Vorversuch im Linux-Framebuffer und weitere Aufgaben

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

Der Runner wartet nach der Bereitschaftsmeldung des Gasts auf ein Bild
mit genau einer grünen und einer gelben Markierung. Bei `simpledrm` war
das erste Bild gelegentlich noch schwarz. Die Prüfung über eine eigene
QMP-Verbindung verbraucht keinen Entscheidungsschritt. Seit der
Stabilitätsmessung verwendet `gui-pilot/run.py` für A/D standardmäßig
`--homeostasis-scope core`. Für frühere Läufe `--projection local` und je nach
Versuchsreihe `--homeostasis-scope all` oder `--homeostasis-scope core`
setzen. Der direkte Aufruf von `nerva-vm` und die übrigen Tastaturlayouts
behalten `all`.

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
- **Lernlänge.** Bei 0, 4, 16, 64 und 256 Übungsepisoden denselben Anfang der Trainingsfolge nutzen. Jede Testaufgabe startet aus einer eigenen eingefrorenen Kopie.

Zuerst die Faktoren einzeln bei festen Werten der anderen drei variieren.
Danach um einen gefundenen Übergang herum gezielt kreuzen, um etwa zu prüfen,
ob eine höhere Bildauflösung erst bei größerem Netz hilft. Für die spätere
Bestätigungsserie zusätzlich Zufallsaktionen aus demselben Aktionssatz testen.

Vor der Bestätigungsserie auf neuen Seeds den betrachteten Größenbereich, die Stufen und die Schwellen festlegen. Ein erster Vorschlag sind höchstens drei Prozentpunkte Änderung über je zwei benachbarte Schritte vor der Schwelle, danach mindestens 15 Prozentpunkte Gewinn gegenüber der letzten Stufe des Plateaus, gehalten bis mindestens zur nächsten Stufe. Die konkreten Werte anhand des Piloten festlegen und anschließend registrieren. Die Schätzung und ihre Unsicherheit über gepaarte Seeds berichten. Mit einer glatten Sättigungskurve als Vergleich und feineren Stufen in der Übergangsregion prüfen, ob die Daten eine lokal steile Entwicklung tragen.

Die Lean-Definition `Research.GuiScaling.PlateauThenJump` beschreibt dieses
endliche Muster. `ControlledSweep` erfasst steigende Werte eines Faktors
bei festen Werten der anderen drei. `no_constant_gain` beweist, dass bei
erfülltem Muster ein konstanter nichtnegativer Zuwachs pro Stufe ausgeschlossen
ist. Die Eingabewerte für Lean können aus reproduzierbaren Versuchsdaten erzeugt
werden. Die empirische Bestätigung, die Konfidenzintervalle und der Vergleich
mit glatten Kurven bleiben Aufgaben der Versuchsauswertung.

## Diagnose der Tastenausgabe

Im ursprünglichen Debian-Lauf enthielten alle 720 Entscheidungen mindestens
eine Zusatztaste. In 481 Schritten waren alle acht gleichzeitig aktiv.
146 Entscheidungen bestanden ausschließlich aus Zusatztasten.
`Research.GuiNavigation.desktop_iff` präzisiert die jetzt verwendete
Regel. Eine der sieben Navigationstasten benötigt mindestens drei Spikes
und mehr Spikes als jede andere. `no_modifier` schließt Zusatztasten
in diesem Profil aus. Der Host lässt nach jedem Impuls nur die gedrückte
Taste los. Die vollständige Freigabe aller 105 Tasten bleibt für die
abschließende Bereinigung erhalten.

Eine separate A/D-Größenprobe nutzte Seed 42, dieselben Start- und Zielzellen
(3 → 1 und 3 → 5) sowie zwölf Entscheidungen pro Versuch. Aufgeführt ist die
erste ausgegebene Taste und der erreichte Zielstatus.

| Verarbeitungsneuronen | Linkes Ziel | Rechtes Ziel |
| --- | --- | --- |
| 64 | D, erreicht | A, verfehlt |
| 256 | A, erreicht | A, verfehlt |
| 1024 | D, verfehlt | D, erreicht |

Alle drei Größen erzielten einen von zwei möglichen Treffern. Der erste
Tastendruck war bei keiner Größe in beiden Versuchshälften korrekt.
Die einzelnen Entscheidungen können vom sichtbaren Ziel abhängen und dennoch
falsch gerichtet sein, wie bei 64 Zellen. Die Probe mit einem Seed dient zur
Diagnose. Weitere gepaarte Seeds sind nötig, um einen Größeneffekt abzuschätzen.

Lean beweist die bedingte Grenze für deterministische Richtungswahl. Werden die
beiden Fälle am Eingang der Entscheidung tatsächlich gleich repräsentiert,
kann keine Netzgröße beide ersten Aktionen korrekt wählen. Die Probe misst
keine Gleichheit interner Beobachtungen. Die Referenz mit bereits extrahierter
Ziel- und Cursorposition verkürzt in Lean in jedem korrekten Schritt den
Abstand um genau eine Zelle.

## Gepaarte Versuche zu Lernlänge, Netzgröße und Sensorik

Für die Messreihen rendert `MiniWorld` dieselbe Sieben-Felder-Aufgabe
als 64×64-Graustufenbild. Diese Versuche laufen ohne VM. Die Filme oben
zeigen dagegen den Gast. Die [Konfiguration der Lernreihe](../config/gui_navigation.toml)
und der [Projektionsvergleich](../config/gui_projection.toml) nutzen die
Seeds 42, 43, 101, 102, 211, 212, 307 und 308.

```bash
./NERVA_Modell/research/run.sh run NERVA_Modell/research/config/gui_navigation.toml \
  --output Messungen/GUI-Pilot/lernreihe-01
./NERVA_Modell/research/run.sh run NERVA_Modell/research/config/gui_projection.toml \
  --output Messungen/GUI-Pilot/projektion-01
```

In jedem Viererblock werden ab Zelle 3 beide Folgen AAA und DDD mit beiden
Zielen 0 und 6 kombiniert. Die Seed-Parität bestimmt die Reihenfolge der
Tasten. Pro Episode gibt es drei ausgeführte Befehle und vier Bilder zu
je 50 ms simulierter Zeit. Bei 256 Episoden sind das 768 Tastendrücke und
51,2 Sekunden Modellzeit. Die eingefrorene Kontrolle erhält dieselbe
Exposition bei ausgeschalteten Lern- und Entwicklungsregeln.

Für jeden Trainingsstand prüft der Auswerter vier Start-Abstands-Paare
(3,2), (2,1), (4,1) und (3,1), jeweils mit Ziel links und rechts. Pro
Probe sind zwölf Entscheidungen erlaubt. Eine Pause beim ersten Schritt
zählt als verfehlte Richtungswahl. Der Auswerter prüft unveränderte
gelernte Parameter im Test und wiederholt jeden Lauf deterministisch.
`Research.GuiScaling.successesAt`, `matched_prefix` und `probe_order`
beschreiben die Auswertung unabhängiger Kopien desselben Trainingsstands.

### Erreichte Ziele von 64 pro Trainingsstand

Das rekurrente Netz verwendet die lokale Anfangsverdrahtung und zwei
Motorausgänge. Die Spalten geben die Anzahl der Übungsepisoden an.

| Raster | Verarbeitungszellen | 0 | 4 | 16 | 64 | 256 |
|---|---:|---:|---:|---:|---:|---:|
| 16×16 | 64 | 35 | 35 | 29 | 22 | 14 |
| 16×16 | 128 | 31 | 27 | 17 | 14 | 9 |
| 16×16 | 256 | 11 | 13 | 5 | 3 | 2 |
| 16×16 | 512 | 7 | 7 | 3 | 2 | 2 |
| 16×16 | 1024 | 11 | 9 | 5 | 2 | 4 |
| 8×8 | 256 | 2 | 1 | 1 | 0 | 1 |
| 64×64 | 256 | 28 | 31 | 28 | 28 | 25 |

Bei 256 Verarbeitungszellen, 16×16 und 256 Übungsepisoden bleibt der
erste Schritt 62-mal stumm. Die eingefrorene Kontrolle erreicht 13 Ziele
und bleibt 50-mal zu Beginn stumm. Bei 64×64 bleibt das aktive Modell
nur zwölfmal zu Beginn stumm. Dennoch hat es in keinem der 32 Testpaare
beide ersten Aktionen richtig gewählt. Höhere Auflösung verändert auch
das Spike-Budget und die Zahl der visuellen Verbindungen.

### Verteilung der visuellen Eingänge

Jeder der 256 Bildkanäle projiziert bei 16×16 anfangs auf vier Zellen.
Die mittlere Zahl direkter Eingänge sinkt bei 64 bis 1024 Zellen von
16 auf 1. Zwei Motorzellen lesen jeweils acht erregende Zellen aus.
Der Schalter `ModelConfig.balanced_visual_inputs` verteilt dieselben
1024 Kontakte über zwei gesondert gemischte Reihenfolgen gleichmäßig.
Gewichte und übrige Verdrahtung bleiben bei gleichem Seed identisch.
Die räumliche Lokalität der Bildverbindungen ändert sich dabei.

| Zellen | Anfangs ohne direkten Bildeingang, lokal | Gleichmäßig verteilt | Zieltreffer gleichmäßig bei 0 / 4 / 16 / 64 / 256 Episoden |
|---:|---:|---:|---|
| 64 | 49,8 % | 0 % | 44 / 34 / 20 / 18 / 18 |
| 128 | 53,8 % | 0 % | 22 / 11 / 8 / 4 / 1 |
| 256 | 73,1 % | 0 % | 6 / 6 / 6 / 2 / 2 |
| 512 | 84,7 % | 0 % | 2 / 1 / 0 / 0 / 0 |
| 1024 | 88,2 % | 0 % | 0 / 0 / 0 / 0 / 0 |

Zellen ohne direkten Bildkontakt können über rekurrente Pfade aktiv
werden. `Research.GuiScaling.balanced_covers` beweist die Abdeckung
bei ausreichendem Kontaktbudget. `balanced_distinct` sichert vier
verschiedene Ziele pro Sensor bei mindestens vier Verarbeitungszellen.
Die vollständige Abdeckung allein löst die Richtungsaufgabe nicht.
Die lokale Projektion bleibt deshalb die Voreinstellung.

### Gelerntes Verhältnis zwischen Bewegung und Taste

Die [spezialisierte Schaltung](../src/scenarios/gui_navigation/effect.rs)
hat 62 Zellen insgesamt. Sie tastet zwei feste Zeilen an sieben Positionen
ab. Die Auswertung der sichtbaren Markierungen und der Vergleich ihrer
Positionen sind vorgegeben. Während der Erkundung vergleicht sie die alte
mit der neuen Cursorposition. Über die Kopie der tatsächlich ausgeführten
Taste wachsen Verbindungen zwischen erkannter Bewegung und Motorzellen.
Im Test vergleicht dieselbe Schaltung Cursor und Ziel im aktuellen Bild.
Die neuronale Zuordnung wählt die Taste aus. `Research.GuiNavigation.calibrated_reaches`
beweist den kürzesten Weg unter der Annahme korrekter Wahrnehmung und
gelernter Zuordnung für beide Tastaturbelegungen.

| Bedingung | 0 | 4 | 16 | 64 | 256 |
|---|---:|---:|---:|---:|---:|
| Normal | 0 | 64 | 64 | 64 | 64 |
| Ab Beginn vertauscht | 0 | 64 | 64 | 64 | 64 |
| Erst zum Test vertauscht | 0 | 0 | 0 | 0 | 0 |
| Von Beginn an eingefroren | 0 | 0 | 0 | 0 | 0 |

Die 64 Proben enthalten acht Aufgaben mit acht Seeds. Bei der spezialisierten
Schaltung variiert nur die Reihenfolge der Exploration in zwei Varianten.
Die 64 Treffer sind daher keine 64 unabhängigen Bestätigungen.
Die Schaltung hat ein anderes Eingabeformat und eine andere Architektur.
Der Vergleich mit dem rekurrenten Netz isoliert keinen Effekt der Zellzahl.

### Aussage zur Schwellenhypothese

Die zehn Größenreihen bei 16×16 (fünf Lernlängen und zwei Projektionen)
erfüllen das oben beschriebene Muster mit 3 und 15 Prozentpunkten
in keinem Fall. `lake env lean research/validation/CheckGuiScaling.lean`
prüft in `NERVA_Math` diese Aussage für die angegebenen Trefferzahlen.
Der Erfolg der spezialisierten Schaltung ist bereits bei der ersten
positiven Lernlänge vollständig. Der genaue Übergang innerhalb der
ersten vier Episoden ist offen. Die Ergebnisse erlauben keine allgemeine
Aussage über Intelligenzschwellen. Die Zahl der möglichen Ausgaben ist
in den gepaarten Versuchen auf zwei festgelegt.

Die lokale Datei `Messungen/GUI-Pilot/navigation-gesamt.csv` enthält
die aggregierten Treffer, erste Aktionen, Pausen, paarweise korrekte
Richtungen und Gewichtsänderungen. Die Rohdaten der lokalen und
gleichmäßigen Projektion liegen unter `projektion-16/<Seed>/`, die der
beiden weiteren Auflösungen unter `ad-n256-r8/` und
`ad-n256-r64-je-seed/<Seed>/`, die der spezialisierten Schaltung
unter `lerndauer-ad/`. Jedes Laufverzeichnis enthält die jeweilige
`source.toml` und die Entscheidungen der Einzelversuche in `records/`.

## Lernstabilität

Bei längerem Training schwächt die Regulierung der visuellen Zellen die
Weitergabe der Bildsignale. Im [Pilotversuch](../config/gui_stability.toml)
blieb der Rückgang auch bei einzeln ausgeschalteter Gewichtsanpassung
oder Strukturentwicklung bestehen. Bei 256 Übungsepisoden gaben die
Sensorzellen in allen drei Fällen 846 Impulse in den ersten Testfenstern
weiter. Mit Regulierung nur im Verarbeitungskern waren es 1569.
Das passt zum [früheren Populationsvergleich](../HOMEOSTASIS_POPULATIONS_RESULTS_20261106.md)
mit einem anderen Sensorformat.

### Prüfung mit 24 weiteren Seeds

Die [zweite Reihe](../config/gui_stability_check.toml) nutzt 16×16
Bildkanäle, 256 Verarbeitungszellen, zwei Tasten und acht Testaufgaben
je Seed. Verglichen wird je Probe das erste 50-ms-Fenster, da sich das
Bild danach mit den gewählten Tasten verändert. Die Fingerabdrücke der
erzeugten Eingangsimpulse stimmen je Seed, Lernlänge und Aufgabe über
alle Varianten überein. Nach 256 Episoden waren das insgesamt 5174
Eingangsimpulse pro Variante. Die folgenden Werte stammen aus
`MiniWorld`. Die Zieltreffer berücksichtigen alle zwölf möglichen Schritte.

| Regulierung beim Training | Sensorimpulse | Motorimpulse | Erster Schritt ohne Taste | Ziele erreicht |
|---|---:|---:|---:|---:|
| Alle Zellen | 2761 | 2 | 191/192 | 17/192 |
| Verarbeitung und Bildsensoren | 2761 | 6 | 187/192 | 20/192 |
| Nur Verarbeitung | 4988 | 64 | 145/192 | 55/192 |
| Regulierung aus | 4988 | 94 | 118/192 | 64/192 |
| Alle Lernregeln von Beginn an aus | 4988 | 68 | 138/192 | 49/192 |

Der primäre Vergleich zwischen Verarbeitung allein und Verarbeitung mit
Bildsensoren isoliert die zusätzliche Regulierung der Sensorzellen. Alle
24 Seeds zeigen mehr weitergegebene Sensorimpulse bei alleiniger
Regulierung der Verarbeitung. Im Mittel sind es 92,8 mehr pro Seed
über acht Aufgaben. Das deskriptive 95-%-Bootstrapintervall reicht von
86,4 bis 99,2. Der zweiseitige Vorzeichentest ergibt p ≈ 1,19 × 10⁻⁷.
Die [Auswertung](gui-stabilitaet-20261211.json) enthält alle Seed-Differenzen.

Die Variante `core` erhält die Regulierung im Verarbeitungskern und
vermeidet die zusätzliche Dämpfung der Bildsensoren. Sie dient im
A/D-Gast als Ausgangspunkt für weitere Lernversuche. Ohne Regulierung
war die Trefferzahl in dieser Reihe höher. Vor dem Training erreichten
alle Varianten 52 von 192 Zielen. Nach dem Training traf `core` bei
keinem der 96 Paare beide ersten Richtungsentscheidungen korrekt.
Die Daten belegen die verbesserte Signalweiterleitung. Zielgerichtetes
Lernen bleibt offen.

`Research.GuiHomeostasis.missing_input_run` in Lean zeigt, dass der
intrinsische Strom bei durchgehend unterschrittenem Eingangssoll und
nichtnegativer Anpassungsrate höchstens gleich bleibt. Die Messung
enthält keine vollständige Folge der lokalen Eingangsschätzungen.
Der Satz beschreibt daher eine mögliche Dynamik der Regel.

### Reproduktion

```bash
./NERVA_Modell/research/run.sh run NERVA_Modell/research/config/gui_stability_check.toml \
  --output Messungen/GUI-Pilot/stabilitaet-neu
python3 NERVA_Modell/research/gui_stability.py \
  NERVA_Modell/research/config/gui_stability_check.toml Messungen/GUI-Pilot/stabilitaet-neu
```

Die Auswertung unterstützt auch je Seed separat ausgeführte Läufe im
Unterordner mit der jeweiligen Seed-Nummer. Lokal liegen die 320
Pilotläufe unter `Messungen/GUI-Pilot/stabilitaet-pilot` und die 240
weiteren Läufe unter `Messungen/GUI-Pilot/stabilitaet-test`. Alle
Läufe wurden mit deterministischer Wiederholung geprüft.

## Verteilte Projektion für größere Netze

Der Framebuffer-Runner wählt bei A/D ab vier Verarbeitungszellen die
verteilte Projektion. Bei direktem Aufruf von `nerva-vm` aktiviert
`--distributed-io` dieses Profil. Die bisherigen Versuchsarme bleiben
unverändert. Für jeden Bildkanal gibt es mindestens vier Kontakte,
für jede Kernzelle mindestens einen Bildeingang. Die Länge der
Distanzdämpfung wächst mit dem Netzradius. Die beiden Motoren erhalten
disjunkte Gruppen erregender Quellen. Es gibt keine direkte Verbindung
vom Sensor zum Motor. Die Abbaufrist beginnt erst mit beobachteter
Aktivität und einer Nutzwertmessung.

Der Kontrollversuch vergleicht bei gleicher Kernregulierung und
identischen ersten Bildimpulsen die lokale Projektion, das neue Profil
und dessen eingefrorene Variante. Im letzten Arm sind Lernen,
Strukturentwicklung und Homöostase ausgeschaltet. Aufruf aus dem
Ordner `NERVA_Modell/research` mit einem freien Zielpfad

```bash
./run.sh run config/gui_routing.toml --output results/routing
python3 gui_routing_analysis.py results/routing
```

Entscheidend für die Richtungswahl ist `both_correct`. Dafür müssen für
denselben Start beide entgegengesetzten Ziele schon beim ersten Schritt
die richtige Aktion auslösen. Häufigere Bewegung allein kann viele
Treffer innerhalb des Budgets von zwölf Schritten erklären.
