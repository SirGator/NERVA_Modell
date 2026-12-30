# NERVA Sensory auf dem Debian-Desktop

Der [Goal-Prompt für die Langzeitforschung](SENSORY_LANGZEITFORSCHUNG_GOAL.md)
verbindet die Desktopversuche mit einer fortlaufenden Entwicklung
über sechs Messpunkte von einer Stunde bis zu 30 Tagen Modellzeit.

NERVA soll in einer fortlaufenden Debian-Sitzung selbstständig Erfahrungen
sammeln, daraus Wissen behalten und es in anderen Anwendungen nutzen.
Die primäre Umgebung ist der vollständige Desktop mit echten Anwendungen.
Baby-1 dient als kontrollierte Umgebung zur Reproduktion und Analyse
beobachteter Engpässe. Beide Umgebungen verwenden den gemeinsamen neuronalen
Kern und lokale Lernregeln. Der Transfer zwischen ihren Schaltungen ist eine
eigene Forschungsfrage.

## Entwicklungsreihenfolge und Bewertung

| Phase | Fähigkeit | Beobachtbarer Nachweis |
| --- | --- | --- |
| 1 | Spontan handeln | Aktionen entstehen ohne vorgegebene Folge. Unterschiedliche und neu auftretende Handlungsmuster werden gezählt. |
| 2 | Veränderungen wahrnehmen | Sensor- und Folgereaktionen unterscheiden eine tatsächlich veränderte Szene von kontrolliertem Stillstand. |
| 3 | Handlung und Wirkung assoziieren | Bei gleicher Ausgangslage reagieren erfahrene Zustände anders als eingefrorene oder zeitlich vertauschte Kontrollen. |
| 4 | Erfahrungen speichern | Die erworbene Reaktion bleibt nach einer Unterbrechung und zwischen anderen Erfahrungen reproduzierbar. |
| 5 | Bekannte Wirkungen erneut hervorrufen | Das Modell löst eine bereits erkundete Wirkung bei neuer Gelegenheit wieder aus. |
| 6 | Zwischen Handlungen unterscheiden | Die Auswahl ändert sich zuverlässig mit Situation und erwarteter Wirkung. |
| 7 | Zielgerichtet handeln | Das Modell erreicht ein extern prüfbares Ziel auch unter zurückgehaltenen Bedingungen. |
| 8 | Planen und begründen | Mehrere eigene Schritte führen in neuer Kombination zum Ziel. Ausgaben oder überprüfbare Entscheidungen legen den Zusammenhang offen. |

Die aktuelle Explorationsserie misst vor allem Phase 1 bis 3.
Ein eigener Firefox-Start ist zunächst eine beobachtete
Interaktion mit sichtbarer Wirkung. Vorhandene Aufgaben geben
dem Gast Material und später einen Vergleich zum Kompetenzaufbau.
Die primären Maße sind Vielfalt, neue und wiederkehrende
Handlungsmuster, gemessene Umweltveränderungen und der Erhalt
von Effekten über längere Zeitabschnitte. Spätere Aussagen über
Lernen erfordern gepaarte Wirkungskontrollen oder eine
Überlegenheit gegenüber eingefrorenen und zufälligen
Vergleichsverläufen bei gleichem Interaktionsbudget.

Die fensterweise Auswertung erfasst Tasten- und Mausmuster
gemeinsam, trennt positionierende von blockierten Bewegungen
und berechnet wirksame Vielfalt aus der Verteilung der
aktiven Muster. Wiederkehrende Muster werden gegen frühere
Intervalle und gegen das erste Intervall ausgewiesen.
Die Mauskanäle werden zusätzlich einzeln gezählt. Eine
Zweierzyklus-Rückkehr liegt vor, wenn eine wirksame
Bewegung an den Ausgangspunkt der letzten wirksamen Bewegung
zurückführt. Tastaturaktionen und blockierte Bewegungen
unterbrechen diese Positionsfolge nicht.
Ein Bildhash-Wechsel bleibt eine externe Näherung. Uhren,
Zeiger und fremde Aktivitäten können den Bildhash ebenfalls
ändern. Sensorisches Erkennen und kausale Zuordnung brauchen
deshalb eigene Gegenproben.

```bash
python3 -m observatory.exploration "$RUN" --block-windows 128
python3 -m observatory.exploration "$RUN" "$CONTINUED" --block-windows 128 --live
```

## Laufzeit und Wissenserwerb

Die Schleife verwendet den sichtbaren Bildschirm als Eingang und
Maus- und Tastaturereignisse als Ausgang. Das Modell darf selbst entscheiden,
welche Anwendung oder Quelle es öffnet. Die Versuchsleitung darf Ressourcen,
eine Aufgabenstellung und eine Ausgangssituation vorbereiten. Sie prüft
Wirkungen und Ergebnisse getrennt vom Modell. Geräteeinstellungen und
Quittungen bilden die physische Schnittstelle. Anwendungsnamen, DOM, Dateipfade,
Ergebniswerte und Lösungsfolgen werden dem Modell nur zugänglich, wenn sie
über den Bildschirm in der Umgebung sichtbar werden.

Beginne mit lokalen Büchern, Dokumentationen, Tutorials, Codebeispielen,
Webseiten und Lernvideos. Wissenschaftliche Texte nutzen dieselbe
Quellenschnittstelle. Der spätere Internetzugang ist ein eigener,
kontrollierter Ausbau der Gastumgebung. Die erste Runde läuft mit bereits
vorhandenen Offline-Quellen. Prüfe getrennt, ob das Modell eine Quelle
findet, ihren Inhalt bei späterer Verwendung berücksichtigt und das
Gelernte auf eine andere Oberfläche oder ein neues Dokument überträgt.

Modellzustand, lokale Lernspuren und Gastzustand werden zusammen gesichert.
Ein Neustart setzt dieselbe Sitzung fort. Kurze Integrationsprüfungen prüfen
den Anschluss, reale Lernphasen steigern sich über Stunden und Tage bis zu
Wochen. Protokolliere Hostzeit, Modellzeit, Gelegenheiten und Speicherbedarf
getrennt. Der [Zeitplaner](observatory/README.md#zeitplan-und-fortschritt)
prüft mehrere Fortsetzungen und zieht bei der Bilanz die Vorgeschichte
des ersten geladenen Netzes ab.
Im [Wiederaufnahmetest für 52 Konfigurationen](observatory/PARTITIONS.md)
stimmten die Endstände nach drei Prozessneustarts bytegenau überein.
Der Test verwendete ein aufgezeichnetes Bild. Die Prüfung einschließlich
laufender Gastprogramme bleibt ein gesonderter Schritt.

## Aufgaben in echten Anwendungen

| Umgebung | Forschungsziel und prüfbares Ergebnis |
| --- | --- |
| Debian-Xfce | Fenster, Symbole und Menüs finden. Bewegungszyklen, Fehlklicks und die Zeit bis zur ersten nützlichen Handlung messen. |
| Dateimanager | Lokale Quellen in wechselnden Ordnern finden und ordnen. Zielordner und Dateiänderungen extern verifizieren. |
| Texteditor | Einen sichtbaren Auftrag öffnen und später einen eigenständig erzeugten Text speichern. Sichtbaren Puffer und gespeicherte Datei getrennt prüfen. |
| Firefox | Informationen aus lokalen HTML-Quellen auswählen und bei unbekannter Navigation wiederfinden. Relevante Stellen in einer zweiten Aufgabe anwenden. |
| GIMP | Farben, Formen und Ebenen in einer neuen Bilddatei bearbeiten. Export und Bildeigenschaften separat prüfen. |
| Blender | Objekt und Perspektive aktiv erkunden. Erlernte räumliche Beziehungen in einer anderen Szene verwenden. |
| LibreOffice | Information aus mehreren Quellen in ein strukturiertes Dokument übertragen. Inhalt und gespeicherte Struktur prüfen. |
| VS Code | Lokale Beispiele und Dokumentation nutzen, eine harmlose Programmieraufgabe bearbeiten und das Ergebnis durch externe Tests bewerten. |
| Videoschnitt | Zeitliche Beziehungen erkennen, zusammengehörige Abschnitte auswählen und die Reihenfolge im exportierten Ergebnis prüfen. |

Die erste integrierte Aufgabe kombiniert Dateimanager und Texteditor. Ein
lokales Dokument wird aus dem Desktop heraus gefunden, geöffnet und in einem
späteren Arbeitsschritt verwendet. Die Referenz beginnt mit geschlossenem
Dokument. Ein vorbereiteter Editor dient bei Bedarf als getrennte
Diagnosebedingung. Die erste freie Ausführung prüft, wie weit das Modell mit
dem heutigen Wahrnehmungs- und Motorpfad kommt.

## Komplexitätsausbau und Vergleich

Steigere Neuronen- und Synapsenzahl, lokale Zustände und Plastizität,
sensorische Auflösung und Reizvielfalt, Kurz- und Langzeitgedächtnis,
motorische Präzision, Aufgabentiefe, Transfer sowie selbstständige
Exploration. Bis zu 100 Mio. Neuronen sind ein Forschungsziel. Vor jeder
Größenstufe messen wir Modellzeit pro realer Sekunde, Speicher pro Synapse,
Lernstabilität und den nachweisbaren Nutzen bei gleicher Aufgabe.

Verwende mehrere gepaarte Seeds, eingefrorene Netze und eine budgetgleiche
Zufallsreferenz. Halte unbekannte Layouts, Quellen und Aufgabenformulierungen
für die Prüfung zurück. Protokolliere eigene Programmstarts, tatsächliche
Wirkungen, erfolgreiche Wiederverwendung, nachträglich verifizierte Artefakte,
vergessene Fähigkeiten und Zeit bis zu einer nützlichen Handlung. Unterscheide
reine Programmbedienung, Reaktion auf sichtbare Inhalte und Wissenstransfer.
Nutze Lean bei konkreten Problemen wie Unerreichbarkeit durch den
Motorpfad, ununterscheidbaren Beobachtungen, Speicherinterferenz oder
Schranken der Ressourcen. Die tatsächliche Nutzung misst der Gastversuch.

## Vorhandene Versuchspfade

Die [Desktop-Beobachtung](observatory/README.md) verbindet einen laufenden
NERVA-Prozess mit dem realen Debian-Bildschirm. Sie protokolliert Eingaben
und speichert Gast und Modell gemeinsam. Der vorhandene
[Dateiauftrag](observatory/DOCUMENT.md) belegte sichtbare Teilhandlungen.
Eine selbstständige Öffnung mit anschließender Lösung blieb dort offen.
Die [Blender-Versuche](action_effect/active_blender/debian_viewport/README.md)
zeigen reale Kamerawirkungen und einen lokal lernenden Motorpfad in der
Anwendung. Die [Baby-1-Arbeitsfläche](baby1_workbench/README.md) bleibt
eine reproduzierbare Diagnose für Quorumzeiten, wirkungslose Bewegungen,
Zweierzyklen und Wiederverwendung nach einem Positionswechsel.

## Erste freie Beobachtung mit geschlossenem Auftrag

Im gewöhnlichen Xfce-Gast legte die Versuchsleitung eine geschlossene
`Aufgabe.txt` auf dem Desktop ab. Der Auftrag fordert ein neues
Dokument mit dem Wort BLUE. Nach der Übergabe verarbeitet der
256-Neuronen-Lauf RGB-Bilder mit dem vorhandenen Helligkeitssensor
und dem vollständigen Tastaturprofil `desktop-peak`. Der Modus
`--independent-desktop` lässt die Auswahl von Anwendungen beim Modell.

In den ersten 40 Beobachtungen entstanden 37 aktive Ausgaben. Die
häufigste Ausgabe war Num Lock mit sieben Auslösungen. Es gab null
absolute Zeigerbewegungen und null maustastenauslösende Modellkanäle.
Das private Bildarchiv reproduzierte Motorvektoren, ausgegebene Tasten
und Modellzeitschritte in 40 von 40 Fenstern. Der Lernlauf bildete
768 Kontakte. Die aufgezeichneten Beobachtungen zeigten den Desktop
und gelegentliche Markierungen. Eine Aufgabenöffnung durch das Modell
ist darin nicht belegt.

Die Aufnahme dokumentiert den ersten Engpass im realen Desktop.
Die Fallzahl entspricht einer technischen Integrationsprobe.
Zufalls- und Gefrierkontrollen für längere Sitzungen sowie die
Verwendung einer gelesenen Quelle gehören zur weiteren Messung.
Private Daten und Aufrufparameter liegen unter
`nerva-independent-desktop-beY1Uzwz`.

Der Lauf setzte nach dem gemeinsamen VM- und Modellcheckpoint mit
24 weiteren Fenstern fort. Die Simulationsuhr lief von 2,000001
bis 3,200000 Sekunden weiter. Im nativen Replay stimmten alle
24 Entscheidungen mit der Aufnahme überein. Das Modell verwendete
die letzte tatsächlich gesendete Aktion als Rückmeldung. In der
Fortsetzung traten eine Zeigerbewegung und eine Radausgabe auf.
Ein Mausklick wurde weiterhin nicht ausgegeben.

## Maus, Tastatur und lokale Quellen

Eine getrennte Geräteauslese ließ bei pixelgleichem Start in 64
Fenstern 24 tatsächliche Positionsänderungen und zwei
Linksklicks zu. Die gemeinsame Geräteauslese erreichte null
Positionsänderungen. Die eingefrorene Variante mit getrennten
Geräten bewegte den Zeiger zwölfmal und löste 18 Rechtsklicks aus.
Der Aufgabenabschluss blieb in allen Kurzläufen offen.
[Native Auslese und physischer Vergleich](observatory/DESKTOP_MOTOR.md)

Lokale Lernquellen lassen sich als schreibgeschütztes Medium
an den gewöhnlichen Debian-Gast anschließen. Im technischen
Funktionstest öffnete die Versuchsleitung dasselbe Medium in
Thunar, einen Text in LibreOffice Writer und eine lokale Seite
in Firefox. Der QEMU-Gerätebericht bestätigte den Nur-Lese-Status.
Die Medienprüfung legt fest, welche Dateien im Gast tatsächlich
zur Verfügung stehen. Eigenständiges Auffinden und Wiederverwenden
sind eigene Verhaltensmessungen.
[Start und Wiederherstellung mit Quellenmedium](observatory/README.md#reproduktion)

## Freie Erkundung mit lokaler Bibliothek

Der Lauf mit Seed 54 begann auf dem vollständigen Debian-Desktop
mit geschlossenem Aufgabenblatt und bereitgestelltem Quellenmedium.
Die Aufgabe bestand darin, die lokale Bibliothek zu öffnen und den
Titel ihrer Textnotiz zu finden. Nach der Übergabe kamen alle
Maus- und Tastatureingaben vom Modell mit getrennter Geräteauslese.
Der Lernlauf sah 512 Modellfenster beziehungsweise 25,6 Sekunden
Modellzeit.

Die Aufnahme zeigt eigene Starts von Thunar und Firefox über das
Desktop-Panel. Thunar zeigte das Benutzerverzeichnis und Firefox
seine Begrüßungsseite. Der Abruf der Textnotiz ist in der gesichteten
Aufnahme nicht belegt. Von 210 absoluten Bewegungsbefehlen änderten
51 den Zeigerort. Alle 159 Befehle ohne Ortsänderung zeigten nach
unten und trafen bereits den unteren Rand. Das Gerät erfasste sechs
Links- und acht Rechtsklicks sowie 288 Radereignisse.
Im unabhängigen nativen Replay stimmten alle 512 Motorentscheidungen,
Zeitschritte, Spikezählungen pro Motor und gesendeten Kanäle überein.
Die Quellenkennung im Laufjournal entsprach der Prüfsumme des
schreibgeschützten Mediums.

Private Journale, Aufnahmen und Quellenkennung liegen unter
`nerva-desktop-library-V0eEt8Wj`. Die [Randversuche](observatory/DESKTOP_MOTOR.md)
prüfen davon ausgehend eine optionale lokale Rückmeldung bei
blockierter Bewegung.

## Gegenprobe zur frühen Wahrnehmung

Zwei Wiederholungen erhielten dieselben 512 archivierten Bilder
und ausgeführten Aktionskopien aus dem Bibliothekslauf mit Seed 54.
Eine Wiederholung lernte lokal, die andere blieb vom Start an
eingefroren. Die plastische Wiederholung reproduzierte in allen
512 Fenstern die archivierten Spikezählungen der Motorkanäle
und die ausgewählten Tasten. Nach 0, 128, 384 und 512 Fenstern wurden Kopien
beider Zustände eingefroren und dieselben zwei Archivbilder aus
dem Desktop und Thunar für je vier Fenster vorgelegt. Jede
Bildprobe begann mit einer frischen Kopie desselben Zustands.
Ein Kontrolllauf ohne Eingriff stimmte an allen acht Verzweigungen
mit der intakten Probe überein.

| Vorgeschichte (Modellzeit) | Abweichende Ausgaben zwischen den Bildern, plastische Vorgeschichte | Abweichende Ausgaben zwischen den Bildern, eingefrorene Vorgeschichte | Abweichende Ausgaben zwischen beiden Vorgeschichten |
| ---: | ---: | ---: | ---: |
| 0 s | 4/4 | 4/4 | 0/8 |
| 6,4 s | 3/4 | 3/4 | 8/8 |
| 19,2 s | 3/4 | 4/4 | 8/8 |
| 25,6 s | 4/4 | 3/4 | 8/8 |

Die Sensorbilder änderten die Motorausgabe bereits im Ausgangsnetz.
Die Ausgaben am Ende unterschieden sich sowohl mit als auch ohne
Lernen von den Ausgaben am Anfang. Die plastische Vorgeschichte
änderte die Antwort auf dieselben Bilder gegenüber der zeitgleichen
eingefrorenen Kontrolle. In diesem Arm entstanden 768 Kontakte.
Das zeigt einen Einfluss der Plastizität unter identischer
Vorgeschichte. Eine erlernte Zuordnung zu einer bestimmten Wirkung,
gezielte Wiederverwendung und Gedächtniserhalt nach längerer
Unterbrechung bleiben offen. Der Versuch umfasst einen Seed, zwei
Bilder und 25,6 Sekunden Vorgeschichte.

Die privaten Pläne und Ergebnisse liegen in
`nerva-blocked-desktop-FunkJbJR/sensory-forks`.
Die Offline-Pläne lassen sich mit
`cargo run --release --example intervene < plan.json` wiederholen.

### Zeitliche Zuordnung von Aktionskopien

Ein Offline-Vergleich verschob in den ersten 128 Fenstern
die Aktionskopien zyklisch um 17 Fenster. Das Startfenster
blieb gleich. Dadurch änderte sich die Aktionskopie in 126
der übrigen 127 Fenster. Die Bilder, die Häufigkeiten der ausgeführten
Aktionen und alle folgenden 384 Eingaben blieben unverändert.
Beide Varianten liefen einmal mit lokalen Lernregeln und
einmal mit vom Start an eingefrorenen Gewichten und Kontakten.
Für jede Messung wurden die verglichenen Zustände eingefroren
und dieselben zwei Archivbilder aus der vorigen Gegenprobe
für je vier Modellfenster präsentiert.

| Seed | Vorgeschichte (Modellzeit) | Gemeinsame Zeit nach der Verschiebung | Abweichende Mausausgaben mit Plastizität | Abweichende Mausausgaben bei eingefrorenem Netz |
| ---: | ---: | ---: | ---: | ---: |
| 54 | 0 s | 0 s | 0/8 | 0/8 |
| 54 | 6,4 s | 0 s | 6/8 | 7/8 |
| 54 | 19,2 s | 12,8 s | 5/8 | 5/8 |
| 54 | 25,6 s | 19,2 s | 7/8 | 8/8 |
| 55 | 0 s | 0 s | 0/8 | 0/8 |
| 55 | 3,2 s | 0 s | 7/8 | 6/8 |
| 55 | 6,4 s | 3,2 s | 5/8 | 7/8 |
| 55 | 9,6 s | 6,4 s | 4/8 | 8/8 |

Die Replikation mit Seed 55 verwendete die 192 Fenster
des pixelgleich gestarteten Basisarms der Randprobe. Die
Verschiebung endete nach 64 Fenstern und änderte 61 Kopien.
Die korrekt ausgerichteten plastischen Wiederholungen
reproduzierten alle 704 archivierten Entscheidungen und
Motorzählungen. Der veränderte Verlauf blieb in beiden
Aufnahmen auch bei eingefrorenem Netz über die gesamte
gemeinsame Folge sichtbar. Damit muss eine gemessene
Handlung-Wirkungs-Zuordnung über die beobachtete Abweichung
der Ausgabe hinausgehen. Für einen Wirkungstest braucht es vergleichbare
Starts mit gezielt variierten Aktionen und beobachtetem
Wiederabruf. Bei derselben Beobachtungsfolge können tatsächliche
Wirkungen und gemeinsame Ursachen dieselben Paare erzeugen.
[Formale Beobachtungsgrenze](https://github.com/SirGator/NERVA_Math/blob/de6db9a/research/lean/Research/ActionChoice/ActionCopy.lean)

```bash
python3 -B -m observatory.action_timing "$RUN" "$OUT/action-timing" \
  --exposure 128 --shift 17 --checkpoints 0 128 384 512 --stimuli 3 128
python3 -B -m observatory.action_timing "$MATCHED_BASELINE" "$OUT/action-timing-55" \
  --exposure 64 --shift 17 --checkpoints 0 64 128 192 --stimuli 3 128
```

Die nativen Replays und Berichte mit den Motorzählungen
liegen in `study` und `replication` unter
`nerva-action-timing-IBUNpeiY`.

## Fortlaufende freie Erkundung

Die einstündige Erkundung setzt den Bibliothekslauf im selben
Debian-Gast mit demselben Netz fort. Sechs Abschnitte mit je
12.000 Beobachtungsfenstern ergeben eine Stunde zusätzliche
Modellzeit. Die lokale Randrückmeldung ist in dieser Reihe
deaktiviert. Das erste Ziel sind beobachtbare spontane Interaktionen
und Veränderungen der ausgeführten Handlungsmuster. Der Vergleich
späterer Erinnerungsproben mit eingefrorenen Kontrollen prüft
die Dauerhaftigkeit solcher Veränderungen.

Der erste Fortsetzungsversuch verlor die QEMU-Verbindung
nach 3.005 vollständigen Beobachtungsfenstern. Zu diesem
Zeitpunkt war noch kein neuer gemeinsamer Checkpoint
abgeschlossen. Die Fenster und Geräteaktionen bleiben
in `nerva-library-continuous-95tIVN94` archiviert.
Der Gast wurde vom letzten gemeinsamen Checkpoint nach
512 Fenstern wiederhergestellt. Die neue Serie verwendet
30 Abschnitte mit je 2.400 Fenstern. Damit bleibt das
Ziel eine Stunde zusätzliche Modellzeit, während Gast
und Netz alle zwei Minuten Modellzeit gesichert werden.
Die Wiederaufnahme läuft unter
`nerva-action-timing-IBUNpeiY/desktop-recovered-hour`.
Das [Beobachtungsprotokoll](observatory/README.md) beschreibt den
Fortsetzungstreiber und die intervallweise Auswertung.

Für einen gezielten Wahrnehmungsversuch wurde aus dem
abgebrochenen Abschnitt ein Modellzustand bei Fenster 1.664
rekonstruiert. Vom letzten gemeinsamen Checkpoint aus
stimmten alle 1.152 geprüften Fenster in Modellausgabe,
Spikezählungen der Motorkanäle und Modellzeit mit dem
Archiv überein. In den folgenden 128 archivierten Fenstern
blieb der Zeigerort unverändert. Es gab 32 blockierte
Bewegungsbefehle und 30 Klicks. Damit lassen sich am
selben Modellzustand alternative sensorische Eingaben
für die Randblockade prüfen. Der rekonstruierte
Modellzustand liegt unter
`nerva-action-timing-IBUNpeiY/debian-stationary-1664`.

Der erste vollständige Abschnitt nach der Wiederaufnahme
endete bei Fenster 2.912 und 145,6 Sekunden kumulierter
Modellzeit. Er enthielt 2.400 neue Beobachtungsfenster.
Das Geräte-Audit bestätigte 418 Ortsänderungen, 542
blockierte Bewegungen und 420 Klicks. Alle 2.400
aufgezeichneten Entscheidungen stimmten mit dem nativen
zweiten Modellprozess überein. Der gemeinsame Checkpoint
ist der Ausgangspunkt für Abschnitt zwei.

Die folgende Auswertung beginnt mit dem 512 Fenster langen
Bibliothekslauf und setzt dessen Handlungshistorie bei der
Wiederaufnahme fort. Ein Muster ist die geordnete Liste der
in einem Fenster tatsächlich zugestellten Tasten und
Mausbefehle. Neu bedeutet erstmals im beobachteten Verlauf
aufgetreten. Die letzte Zeile umfasst 352 Fenster.

| Ende in Modellsekunden | Neue Muster | Wiederkehrende Muster | Ortsänderungen | Rückkehr zur vorletzten Position | Blockierte Bewegungen | Klicks |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 25,6 | 96 | 0 | 51 | 10 | 159 | 14 |
| 51,2 | 253 | 65 | 222 | 37 | 5 | 141 |
| 76,8 | 162 | 160 | 163 | 54 | 37 | 134 |
| 102,4 | 52 | 176 | 13 | 13 | 185 | 78 |
| 128,0 | 4 | 133 | 15 | 15 | 174 | 54 |
| 145,6 | 3 | 98 | 5 | 4 | 141 | 13 |

Die Zahl neuer Kombinationen nahm nach der anfänglichen
Zunahme ab. Zwischen 76,8 und 128 Modellsekunden kehrte
jede wirksame Bewegung zur vorletzten Zeigerposition
zurück. Hier sind wirksame Bewegungen, Vielfalt und
Wiederholung als frühe Verhaltensmaße erfasst. Eine
gelernte Handlung-Wirkungs-Zuordnung bleibt offen.

```bash
python3 -B -m observatory.exploration "$LIBRARY/acquisition" \
  "$RECOVERED/block-01" --block-windows 512
```

### Wiederkehrender Firefox-Dialog

Eine nachträgliche Auswertung suchte in den verifizierten
Kamerabildern nach der Überschrift und dem Text des Firefox-Dialogs
zur Tastaturnavigation. Der Marker musste mindestens zwei
Beobachtungsfenster lang exakt sichtbar sein. Seine Position
durfte sich ändern. Bild und Text wurden ausschließlich zur
Auswertung verwendet.

Im 512-Fenster-Bibliothekslauf war das Muster nie sichtbar.
Im folgenden Abschnitt gab es 13 zusammenhängende Trefferfolgen.
Zwölf begannen ein oder zwei Fenster nach einer tatsächlich
gesendeten F7-Taste. Insgesamt sendete das Modell in diesem
Abschnitt 25-mal F7. Beim Beginn der übrigen Trefferfolge
war der Dialog bereits geöffnet und zuvor teilweise verdeckt.
Die erste F7-bezogene Folge begann bei 35,35 Modellsekunden,
die letzte bei 136,75 Modellsekunden. In einem der zwölf Fälle
wurde zugleich die rechte Meta-Taste gesendet. Mausereignisse
begleiteten die F7-Ausgaben. Die Wiederholungen zeigen eine
wiederholt beobachtete Wirkung während der Exploration. Eine
gelernte Auswahl lässt sich erst mit einer passenden Kontrolle
des neuronalen Zustands und der Handlungsmöglichkeiten prüfen.
[Zeitpunkte und Prüfsummen](observatory/desktop-firefox-caret.csv)

```bash
python3 -B -m observatory.visual_events \
  "$LIBRARY/acquisition" "$RECOVERED/block-01" \
  --marker firefox-caret "$RECOVERED/block-01" 480 455 125 816 234
```

### Weniger Motoraktivität während eines Dialogs

Im zweiten Fortsetzungsblock gab das Modell bei 189,75
Modellsekunden F7 aus. In der nächsten Beobachtung war der
Dialog sichtbar und der Firefox-Hintergrund abgedunkelt.
Der sichtbare Dialog blieb bis zur Escape-Ausgabe bei 199,90
Modellsekunden bestehen. Das erste folgende Bild zeigte
den aufgehellten Hintergrund. Ab dem zweiten folgenden
Fenster war das Modell in allen nächsten 64 Fenstern aktiv.

| Fenster im zweiten Block, ab null | Zustand | Aktive Fenster | Median der Motorspikes pro Fenster | Fenster mit Richtungsbefehl |
| --- | --- | ---: | ---: | ---: |
| 820–883 | Vor dem Dialog | 64 | 9 | 6 |
| 884–947 | Dialog sichtbar | 18 | 0 | 0 |
| 948–1.011 | Dialog sichtbar | 18 | 0 | 1 |
| 1.012–1.075 | Dialog sichtbar | 18 | 0 | 1 |
| 1.088–1.151 | Nach Escape und Bildwechsel | 64 | 7 | 9 |

Die geöffneten und geschlossenen Ansichten hatten einen mittleren
RGB-Kanalwert von 134,38 beziehungsweise 249,52 auf der Skala von
0 bis 255. Der Geräte-Audit bestätigt die bis dahin protokollierten
Aktionen. Laut Live-Vergleich stimmten alle 1.152 Entscheidungen
mit dem parallel mitgeführten Modell überein. Die Sequenz zeigt,
wie ein selbst ausgelöster Bildwechsel
die weitere Exploration begleiten kann. Eine kontrollierte
Rekonstruktion prüft, welchen Anteil die Abdunkelung daran hat.

```bash
python3 -B -m observatory.audit_task "$RECOVERED/block-02" --through 1152
```

#### Gegenprobe zur Abdunkelung

Ein nativer Replay rekonstruierte den Zustand nach den
ersten 884 Fenstern des zweiten Blocks. Er reproduzierte
Motorausgaben, Spikezählungen und Modellzeit einschließlich
der F7-Ausgabe unmittelbar vor der Dialogbeobachtung.
Vier Replays starteten vom gleichen Checkpoint. In den
folgenden je 128 Fenstern blieben die aufgezeichneten
Aktionskopien in allen Armen gleich. Die unveränderten
Bilder reproduzierten den protokollierten Verlauf exakt.

| Eingabefolge | Mittlerer RGB-Wert im ersten Bild | Fenster mit Ausgabe | Motorspikes | Fenster mit Richtungsbefehl |
| --- | ---: | ---: | ---: | ---: |
| Aufgezeichneter Dialog mit dunklem Hintergrund | 134,38 | 36 | 51 | 1 |
| Dasselbe Bild vor dem Dialog, durchgehend hell | 249,16 | 125 | 797 | 23 |
| Dasselbe Bild vor dem Dialog, RGB-Werte halbiert | 124,10 | 23 | 24 | 0 |
| Aufgezeichnete Dialogbilder mit aufgehelltem Hintergrund | 247,89 | 127 | 877 | 28 |

Der Vergleich mit konstantem Bild vor dem Dialog änderte
ausschließlich die Helligkeit. Im Arm mit aufgehelltem
Hintergrund blieben pro Bild die Pixel in der Dialogzone
`[447,835) × [2,230)` erhalten. Außerhalb dieser Zone
wurden die RGB-Werte verdoppelt und bei 255 begrenzt.
In diesem Modellzustand konnte die Abdunkelung die
Motoraktivität auch ohne sichtbaren Dialog unterdrücken.
Die Richtungsbefehle der Gegenproben stammen aus dem
Offline-Modell. Ihre physischen Wirkungen bleiben offen.

```bash
python3 -B -m observatory.reconstruct "$RECOVERED/block-01" \
  "$RECOVERED/block-02" "$OUT/reconstructed" --windows 884
```

Die Rohdaten, der Replay-Treiber und die Protokolle der
vier Arme liegen im privaten Archiv
`nerva-action-timing-IBUNpeiY/desktop-02-modal-884`.
Der rekonstruierte Modellcheckpoint hat SHA-256
`d991144084f66f12fb8bce25b1742c404750e613fcf0b4a5eeab4981a5f886e0`.
Die verwendete Programmdatei hat SHA-256
`48fda6a5bc9cbfc7ab5886bc6b066d8bed69b9a92641d376e4c9dc088076e2cd`.

#### Neuronale Reaktion auf die sichtbare Änderung

Eine zweite Replay-Probe verglich vier tatsächliche
Bildpaare vor und nach einer F7-Ausgabe. Zwei Netze
erhielten dieselben archivierten Bilder und Aktionskopien
während der Vorgeschichte. Ein Netz lernte lokal, das
andere lief mit eingefrorener Plastizität. Bei jedem
Prüfpunkt wurden beide Zustände eingefroren und je
Bildpaar über drei Fenster verglichen. Die gepaarten
Prüfzweige erhielten keine neuen Aktionskopien. Die
Vorgeschichte des lernenden Netzes reproduzierte
alle 2.075 archivierten Entscheidungen und Motorvektoren.

| Prüfpunkt nach Fenstern | Abweichende Ausgabefenster nach plastischer Vorgeschichte | Abweichende Ausgabefenster nach eingefrorener Vorgeschichte |
| ---: | ---: | ---: |
| 512 | 9 von 12 | 8 von 12 |
| 1.069 | 12 von 12 | 9 von 12 |
| 2.075 | 11 von 12 | 8 von 12 |

Die Simulation mit unterbrochenen Sehsynapsen ergab an
allen drei Prüfpunkten in beiden Vorgeschichten gleiche
Ausgaben und Spikezählungen innerhalb jedes Bildpaares.
Am letzten Prüfpunkt erzeugte das Modell nach plastischer
Vorgeschichte bei vier Bildern vor der Öffnung und bei
einem Bild mit Dialog F7. Nach eingefrorener Vorgeschichte
trat F7 einmal vor der Öffnung auf. Die Bilder wurden aus
bereits beobachteten Dialogöffnungen ausgewählt. Die
Auswertung belegt eine visuell vermittelte Änderung der
Motorausgabe. Die Deutung als gelernte Zuordnung erfordert
Vergleiche bei gleicher Helligkeit und Gegenproben mit
anderen Firefox-Ansichten.

Die Bildpaare stammen aus dem ersten Fortsetzungsblock
und haben die nullbasierten Indizes `(557,558)`,
`(916,917)`, `(1563,1564)` und `(2107,2109)`.
Daten und Replay-Treiber liegen unter
`nerva-action-timing-IBUNpeiY/firefox-visual-forks`.

#### Lokale Helligkeitsanpassung im Wahrnehmungspfad

Der visuelle Encoder kann das Rezeptorgitter in 16
Felder aufteilen und pro Feld eine Helligkeitsreferenz
führen. Helle Beobachtungen heben die lokale Referenz
direkt an. Bei einer Abnahme nähert sich die Referenz mit
einer Zeitkonstante von 60 Modellsekunden dem Feldmittel.
Die Verstärkung liegt zwischen eins und zwei. Der Encoder
begrenzt die angepassten Rezeptorraten auf seine
konfigurierte Höchstrate, bevor die Raten in Spikes
umgewandelt werden. Ein anfänglich schwarzer Rezeptor
bleibt bei null. Bei RGB teilen sich die drei Farbkanäle
eines Felds dieselbe Verstärkung. Der Encoder erhält
ausschließlich Bilddaten.

Mit `--visual-exposure` lässt sich diese Versuchseinstellung
im Debian-Lauf für Graustufen- oder RGB-Helligkeitskodierung
aktivieren. Native Checkpoints sichern die 16 Referenzen in
Version 3. Für einen Offline-Fork eines vorhandenen Modells
kann die erste Referenz aus der zuletzt beobachteten
Helligkeit übernommen werden.

In 128 Fenstern ab der rekonstruierten F7-Ausgabe sahen
beide Modelle die exakt aufgezeichneten Kamerabilder
und erhielten dieselben Aktionskopien. Die ursprüngliche
Auslese reproduzierte alle 128 archivierten Entscheidungen.

| Sensor | Fenster mit Ausgabe | Motorspikes | Fenster mit Richtungsbefehl |
| --- | ---: | ---: | ---: |
| Bisherige Helligkeitskodierung | 36 | 51 | 1 |
| Lokale Helligkeitsanpassung | 125 | 707 | 23 |

Der Neustart der angepassten Variante nach Fenster 64
erzeugte dieselben Ausgaben und denselben finalen
Checkpoint wie die ununterbrochene Ausführung. In der
Gegenprobe blieben alle Bilder unverändert. Die neuen
Richtungsbefehle sind Modellausgaben aus dem Replay. Ihr
Effekt im physischen Regelkreis und ihre Robustheit bei
deutlich dunkleren Szenen werden separat geprüft.

```bash
NERVA_OBSERVER_BINARY="$OBSERVER" python3 -B -m observatory.exposure_replay \
  "$RECONSTRUCTED" "$OUT/exposure" --windows 128 --split 64
```

Das Startmodell entspricht der Rekonstruktion aus der
Gegenprobe zur Abdunkelung. Bericht und Checkpoints liegen
unter `nerva-action-timing-IBUNpeiY/visual-exposure-modal-live-archive`.
Der Endcheckpoint der angepassten Variante hat SHA-256
`5ae0c186e917540af865912a5932704df46c61b31667dbd2957ce69649cf3650`.
Die formale Schranke für die Verstärkung gilt in reeller
Arithmetik. [Lean-Beweis](https://github.com/SirGator/NERVA_Math/commit/a24ae8f)

#### Zweiter gemeinsamer Fortsetzungscheckpoint

Der zweite vollständige Fortsetzungsblock endete bei
Fenster 5.312 und 265,6 Sekunden kumulierter Modellzeit.
Der Geräte-Audit bestätigte in 2.400 Fenstern 71
Ortsänderungen, 164 blockierte Bewegungen und 52 Klicks.
1.049 Fenster enthielten eine tatsächlich ausgeführte
Aktion. Alle Entscheidungen stimmten im Live-Vergleich
mit dem zweiten Modellprozess überein.

Nach 211,3 Modellsekunden gab das Modell zum letzten Mal
einen Radbefehl aus. Danach sah es überwiegend den
gewöhnlichen dunkleren Xfce-Desktop. In den letzten
1.085 Fenstern gab es keine Ausgabe. Dieser Verlauf
liefert neben der Abdunkelung im Firefox-Dialog einen
zweiten Fall für die Gegenprobe zur lokalen
Helligkeitsanpassung. Der Stundenlauf hat den nächsten
Block vom gemeinsamen Gast- und Modellcheckpoint aus
begonnen. Der CPU-Checkpoint hat SHA-256
`8725d501f6310dd99302c0dc32e5dba83c203ea2492ef78fd3f537e96ecfcc88`.

#### Wechsel zurück zum dunklen Desktop

Ein weiterer Replay startete vor dem Szenenwechsel im
zweiten Block, nach 1.198 exakt rekonstruierten Fenstern.
Die nächsten 200 Originalbilder und Aktionskopien blieben
in beiden Armen gleich. Die Basisauslese reproduzierte
sämtliche archivierten Entscheidungen. Der Neustart nach
100 angepassten Fenstern führte zum gleichen finalen
CPU-Modell wie die ununterbrochene Ausführung.

| Fenster im zweiten Block, ab null | Zustand | Aktive Fenster bisher | Aktive Fenster mit Anpassung | Richtungsfenster bisher → angepasst |
| --- | --- | ---: | ---: | ---: |
| 1.198–1.315 | Wechsel von Firefox, anschließend Desktop mit Fenstern | 14 | 61 | 1 → 9 |
| 1.316–1.397 | Dunkler Xfce-Desktop ohne überdeckende Fenster | 0 | 1 | 0 → 0 |

Der mittlere RGB-Kanalwert fiel von etwa 243 im
hellen Firefox-Bild auf etwa 63 im Xfce-Desktop.
In der dunklen Folge blieben die Richtungsbefehle
in beiden Armen aus. Der Versuch begrenzt den beobachteten Nutzen
auf den Übergang in diesem Modellzustand.
Das private Archiv liegt unter
`nerva-action-timing-IBUNpeiY/visual-exposure-desktop-return`.
Der angepasste Endcheckpoint hat SHA-256
`8a4a40b3ad5f0ad580d61ed2d1e274967a39a07ec208a6fd737668aa0798db91`.

#### Vollständig schwarzes Kamerabild im Leerlauf

Bei 280,1 Modellsekunden zeigte das dritte Fortsetzungssegment
erstmals ein vollständig schwarzes Bild. Seit der ersten
Aufnahme dieses Blocks waren 124,37 Hostsekunden vergangen.
Vorher enthielten die ruhenden Desktopbilder knapp 4.900
Spikes insgesamt je Beobachtung. Mit dem schwarzen Bild
fiel deren Anzahl auf null. Die PNG-Aufnahme bestätigte
überall RGB null.

Der dritte Kontrollblock wurde bis 385,6 Modellsekunden
gesichert. In seinen 2.400 Fenstern gab es keine
Geräteaktion. Der reguläre Erkundungslauf setzt in dem
vorbereiteten neuen Gast vom letzten sichtbaren
gemeinsamen Kontrollcheckpoint fort. Der Kontrollblock
mit der schwarzen Bildfolge bleibt separat erhalten. Sein
finales CPU-Modell hat SHA-256
`759ef7957d07fbe5a80c991e012aedd5110b35e2b251e6f844b0c4629ca17a8d`.

Auf Grundlage des isolierten Baby-1-Gasts gibt es nun das
reguläre Debian-Bootprofil `--keep-display-awake`. Es setzt
die X11-Leerlaufzeiten auf null und deaktiviert die
automatischen Starts von Light Locker und Xfce Power Manager
im privaten Gast. Das Profil wird vor der Übergabe an das
Modell festgelegt und per Prüfsumme an die gemeinsame
Checkpoint-Kette gebunden. Ein separater regulärer Gast
lieferte nach 600 und 640 Hostsekunden ohne Eingaben
weiterhin ein sichtbares Bild mit 1.280 × 800 Pixeln.
Die Stichprobe reicht damit über die zuvor im Gast
erfasste Leerlaufgrenze von 600 Sekunden hinaus.
[Gastprofil](observatory/README.md#reproduktion)

#### Freie Erkundung nach dem Gastwechsel

Ein neuer Gast mit derselben Debian-ISO, demselben
schreibgeschützten Quellenmedium und dem geprüften
Anzeigeprofil übernahm den neuronalen Zustand aus
Fenster 5.312. Vor der Übergabe wurde Thunar maximiert.
Während der Beobachtung gab es keine Aufgabe und die
Geräteaktionen stammten ausschließlich vom Modell.
Die lokale Helligkeitsanpassung wurde beim Laden
aktiviert. Das gespeicherte Modell behielt dabei seine
gesamten 2.990.963 bisherigen Nutzdatenbytes. In der
neuen Version kamen 65 Bytes für den optionalen Zustand
hinzu. Der erste neue Beobachtungsschritt setzte bei
265,6 Modellsekunden an.

Der Geräte-Audit bestätigte in 256 Fenstern 230 aktive
Ausgaben, 30 Ortsänderungen, drei Klicks und 20
Radereignisse. In den Bildern waren der Suchpuffer
in Thunar sowie der Bildschirmfoto- und der
Speicherdialog sichtbar. Ein unabhängiger Replay
reproduzierte alle 256 Entscheidungen einschließlich
der Motorvektoren. Der Neustart nach 128 Fenstern
lieferte denselben finalen CPU-Checkpoint bytegenau. Der neue
gemeinsame Gast- und Modellcheckpoint liegt bei Fenster
5.568 beziehungsweise 278,4 Modellsekunden. Von dort
läuft die freie Erkundung mit dem Anzeigeprofil weiter.

Das Modell sandte viermal die Drucktaste, erstmals bei
Journalindex 148. Ab Index 150 war der
Bildschirmfoto-Dialog in 22 aufeinanderfolgenden
Beobachtungen sichtbar. Der spätere Speicherdialog
zeigte ab Index 230 einen neuen PNG-Eintrag mit einer
angezeigten Größe von 78,8 kB. Die Sichtprüfung erfasst
das Ergebnis im Gastdateidialog. Dateiinhalte und
zielgerichtete Wiederholung bleiben eigene Prüfungen.

Die Wiederaufnahme kombinierte eine hellere sichtbare
Szene und die Helligkeitsanpassung. Die physisch
ausgeführten Aktionen belegen die wieder verfügbare
Handlungsausgabe in dieser Umgebung. Der gepaarte
Gastvergleich untersucht die Anpassung separat.

Das private Archiv liegt unter
`nerva-action-timing-IBUNpeiY/desktop-keep-awake-carried`.
Der gemeinsam gesicherte CPU-Zustand hat SHA-256
`10a7d43181cd30df5e4040ee8cd12c35113e0993b381b7aaecb271ea58d65bf2`.

#### Firefox-Start und Aktivitätseinbruch im fortgesetzten Gast

Der erste Fortsetzungsblock begann bei 278,4 Modellsekunden
mit dem unveränderten Gast- und Modellcheckpoint. Bis zum
XFCE-Abmeldedialog traten 121 verschiedene Handlungsmuster
in 310 aktiven Fenstern auf. In der Aufzeichnung folgte
auf einen Linksklick bei Index 445 zunächst das Firefox-
Willkommensfenster, das bei Index 460 sichtbar war. Die
Firefox-Startseite war bei Index 470 sichtbar. Alle
Geräteaktionen nach der Übergabe kamen vom Modell.

Der Abmeldedialog erschien bei Index 586 beziehungsweise
307,7 Modellsekunden über dem bereits abgedunkelten
Firefox-Fenster. Der mittlere RGB-Kanalwert sank von
135,3 auf 82,5. Im ersten Dialogfenster gab das Modell
noch eine Taste aus. Für den geprüften Folgeabschnitt
blieben sämtliche Geräteausgaben aus. Die Bildfolge
enthielt weiter sichtbare Fenster und im Mittel rund
9.823 Spikes je Beobachtung nach Öffnung des Dialogs.
Der Ausfall unterscheidet sich damit vom vollständig
schwarzen Kontrolllauf, in dem das Modell keine visuellen
Spikes erhielt.

In je 128 Fenstern direkt vor und nach dem Übergang
sank die mittlere Zahl der Rezeptorspikes pro Fenster
von 13.592 auf 7.498. Im neuronalen Kern ging derselbe
Wert von 2.446 auf 2.361 zurück. Die protokollierten
Motorspikes sanken von 66 auf fünf über das jeweilige
Intervall. Eine fortbestehende Aktivität im Kern ging
hier mit einem starken Einbruch am Motorausgang einher.

| Fenster, Index ab null | Aktive Ausgaben | Ortsänderungen | Klicks |
| --- | ---: | ---: | ---: |
| 0–585 | 310 | 25 | 14 |
| 586–895 | 1 | 0 | 0 |

Der Geräte-Audit prüfte alle 896 Fenster einschließlich
der Übereinstimmung mit dem zweiten Modellprozess.
Ein gezieltes Wiederöffnen des Browsers oder eine gelernte
Zuordnung zum Klick geht aus diesem Lauf noch nicht hervor.
Die Marker und der geprüfte Ausschnitt liegen unter
`desktop-keep-awake-carried/logout-dialog-586/early-observation.json`
im selben privaten Archiv.

```bash
python3 -B -m observatory.audit_task "$BLOCK" --through 896
NERVA_OBSERVER_BINARY="$OBSERVER" python3 -B -m observatory.reconstruct \
  "$CARRIED" "$BLOCK" "$OUT/reconstructed" --windows 586
```

#### Helligkeitsgegenprobe am Abmeldedialog

Der native Replay stellte den CPU-Zustand unmittelbar
vor Index 586 mit bereits aktiver lokaler Helligkeitsanpassung
wieder her. In den folgenden 128 Fenstern reproduzierten
die Originalbilder die beobachteten Entscheidungen,
Motorvektoren, Spikezahlen und Modellzeiten exakt. Alle
Gegenproben erhielten denselben Ausgangszustand und dieselben
aufgezeichneten Geräterückmeldungen. Die Varianten spielten
entweder die Dialogfolge ab oder wiederholten das letzte
Bild vor dem Abmeldedialog. Bei den Helligkeitsvarianten
wurde der jeweilige Faktor auf jeden RGB-Kanal angewandt,
auf ganze Werte abgerundet und bei 255 begrenzt.

| Bildfolge | Mittlerer RGB-Wert im ersten Bild | Aktive Fenster | Richtungsfenster | Motorspikes |
| --- | ---: | ---: | ---: | ---: |
| Aufgezeichneter Abmeldedialog | 82,5 | 1 | 0 | 5 |
| Abmeldedialog mit Faktor 5/3 | 123,5 | 11 | 0 | 15 |
| Abmeldedialog mit Faktor 1905/1024 | 135,3 | 18 | 1 | 23 |
| Vorheriges Bild mit Faktor 3/5 | 80,9 | 3 | 0 | 5 |
| Vorheriges Bild unverändert | 135,3 | 31 | 2 | 38 |

Der Faktor 1905/1024 wurde so gewählt, dass der mittlere
RGB-Wert des ersten Dialogbilds bis auf 0,002 dem vorherigen
Bild entspricht. Er blieb für alle 128 Fenster konstant.
Die Aufhellung stellte einen Teil der Handlungsausgaben
wieder her. Bei nahezu gleichem RGB-Mittel blieben
Unterschiede zwischen der Dialogfolge und dem wiederholten
vorherigen Bild. Die Gegenprobe variiert die globale
Helligkeit und lässt Unterschiede im lokalen Kontrast,
Bildinhalt und zeitlichen Verlauf bestehen.
Die Ergebnisse stammen aus dem Replay. Die laufende
Gastsequenz und ihre Ausgaben blieben davon unberührt.

Die prüfbare Rekonstruktion hat SHA-256
`ef8a484be8ea9c2dbe5224aab631a2a70439ec1c442c271a6ce6b5b109779b9d`.
Der Modellstand, die Transformationen und die Einzelantworten
liegen im privaten Archiv unter `logout-dialog-586`.

#### Motorprojektion in zwei gesicherten Zuständen

Die Gegenprobe hält den neuronalen Zustand fest und
vergleicht jedes Gewicht der Projektion vom Kern zu einer
Motorzelle mit demselben Kontakt im untrainierten Netz.
Der Gast nutzt 105 Motorzellen mit je einem erregenden
Kontakt aus dem Kern. Der Scheineingriff schreibt dieselben
Gewichte zurück und reproduziert alle Ausgaben der
unveränderten eingefrorenen Kopie. Die vier Bildproben
stammen aus derselben Gastfolge. Jede wird für acht Fenster
einzeln vom jeweiligen Checkpoint abgespielt. Alle Arme
erhalten dieselbe leere Geräterückmeldung.

| Modellzeit | Summe der Motorgewichte | Anfangssumme | Motorzellen unter dem lokalen Eingangs-Sollwert 50 |
| ---: | ---: | ---: | ---: |
| 278,4 s | 29,70 | 125,76 | 103 von 105 |
| 307,7 s | 29,55 | 125,76 | 103 von 105 |

Alle 105 Kontakte lagen an beiden Prüfpunkten unter
ihrem Anfangsgewicht. Damit war die Projektion bereits
vor dem Abmeldedialog stark abgeschwächt. Die lokale
Homöostase behandelt Zellen unter dem Eingangs-Sollwert
als schwach versorgt. Bei geringer eigener Aktivität
erhöht sie dort den Strukturtrieb und lässt die Erhöhung
des intrinsischen Stroms aus.

| Bild | Aktive Fenster bei 278,4 s | Aktive Fenster bei 307,7 s | Nach vollständiger Wiederherstellung |
| --- | ---: | ---: | ---: |
| Thunar und Speicherdialog | 6 | 1 | 8 von 8 |
| Helle Firefox-Startseite | 5 | 6 | 8 von 8 |
| Firefox-Tastaturnavigationsdialog | 4 | 2 | 8 von 8 |
| XFCE-Abmeldedialog | 0 | 1 | 8 von 8 |

Beim Abmeldedialog am zweiten Prüfpunkt führte die volle
Wiederherstellung von einem auf 3.329 Motorspikes über
acht Fenster. Die Überaktivierung spricht gegen die
Übernahme des vollständigen Zurücksetzens in den Gastlauf.
Die proportionalen und die gleichmäßigen
Eingriffe ergeben mit einem Kontakt pro Zelle dieselben
Gewichte wie das Rücksetzen der Einzelkontakte. Die
Gegenprobe belegt, dass die Projektion die Ausgaben auf
diesen Bildern begrenzt. Sie belegt keine gelernte
Zuordnung einer Handlung zu einer Wirkung.

Das [Diagnoseprogramm](examples/motor_mass.rs) verwendet
die gleiche gerätespezifische Auslese wie der
aufgezeichnete Beobachter. Die vier Bildindizes sind
`0`, `470`, `585` und `586` aus dem ersten Block nach
278,4 Modellsekunden. Die Eingaben, CPU-Fingerabdrücke
und Einzelantworten liegen unter
`nerva-action-timing-IBUNpeiY/motor-projection.PIrXMuId`.

In einer separaten physischen Gegenprobe wird die vorhandene
lokale STDP-Ratenkorrektur ab dem Netzstart eingeschaltet.
Die Netzstarts 54 und 55 erhalten je 1.200 Fenster. Als
Referenzen dienen die gesicherten plastischen Minutenläufe
mit derselben Programmdatei, identischer Ausgangsansicht
und derselben Motorrichtungsauswahl. Neben den ausgeführten
Handlungen werden die Motorgewichte am Blockende gemessen.
Der fortlaufende Bibliotheksgast bleibt ein eigener Lauf.

#### Vollständiger 120-Sekunden-Block und dosierte Motorprobe

Der erste Fortsetzungsblock erreichte 398,4 Sekunden
kumulierte Modellzeit. Der Geräte-Audit bestätigte alle
2.400 Fenster und die Übereinstimmung mit dem zweiten
Modellprozess. Nach der Ausgabe bei Index 586 folgten
1.178 Fenster ohne Aktion. Bei Index 1.765 und 1.851
gab das Modell noch F4 beziehungsweise einen Schrägstrich
aus. Ortsänderungen und Klicks traten ab Index 586
über den gesamten verbleibenden Block nicht mehr auf.
Der Folgelauf lädt denselben abgeschlossenen Gast- und
CPU-Checkpoint. Das CPU-Modell hat SHA-256
`d2050cd9bddc3e0d59d844baa86b64a60d389f29df30a610bc6e2151dd83856f`.

In je 128 Fenstern direkt vor und nach dem Abmeldedialog
sanken die gemessenen Ankünfte vom Kern an den Motorzellen
von im Mittel 1.003 auf 969 je Fenster. Die mittlere Summe
der positiven Ankunftsamplituden sank von 246,40 auf 237,89.
Die Summe der Motorgewichte lag in beiden Intervallen nahe
29,55. Die Zahl der Motorspikes sank im selben Vergleich
von 66 auf fünf über das jeweilige Intervall. Der
Übergang traf also eine bereits schwache Projektion und
bewirkte einen wesentlich stärkeren Ausfall am Ausgang
als in der Summe der motorischen Ankünfte.

Für eine weitere eingefrorene Gegenprobe wurde jedes
Gewicht um einen Anteil seines Abstands zum eigenen
Anfangswert angehoben. Der kleinere Anteil von 1,1 Prozent
orientierte sich am beobachteten Abfall der positiven
Ankunftsamplitude um rund 3,5 Prozent relativ zum dunklen
Intervall. Als Näherung diente die repräsentative
Gewichtssumme der ganzen Motorprojektion. Abweichende
Ankunftszeiten und Anteile einzelner Verbindungen sind
in dieser Kalibrierung nicht modelliert.

| Checkpoint | Motorspikes im Abmeldedialog ohne Eingriff | 1,1 % des Abstands | 12,5 % des Abstands | Ganze Anfangsgewichte |
| ---: | ---: | ---: | ---: | ---: |
| 278,4 s | 0 | 219 | 1.235 | 3.315 |
| 307,7 s | 1 | 183 | 1.242 | 3.329 |
| 398,4 s | 0 | 87 | 1.189 | 3.257 |

Jede Bildprobe umfasst acht Fenster. Mit 1,1 Prozent
gab jede der vier Szenen an allen drei Prüfpunkten in
jedem Fenster einen Befehl aus. Am späten Prüfpunkt
entstand im Abmeldedialog dabei kein Richtungsbefehl.
Eine quantitative Erholung der Ausgaben lässt damit
offen, ob das Modell den Dialog durch eigene Aktion
verlassen kann.

Die Rohdaten des Geräte-Audits liegen unter
`desktop-keep-awake-carried/first-complete-block-audit.json`.
Die Routenstatistik und die dosierten Gegenproben liegen
unter `motor-projection.PIrXMuId` im selben privaten Archiv.
Das Diagnoseprogramm nimmt die zusätzlichen Anteile als
JSON-Feld `"recovery": [0.011, 0.125]` entgegen.

Der nächste gemeinsame Checkpoint ist bei 518,4
Modellsekunden gesichert. Der Geräte-Audit bestätigte
alle 2.400 Fenster des zweiten Blocks. In diesem Block
gab es keine Gerätebefehle und keine Motorspikes. Die
Stichproben des sichtbaren Abmeldedialogs lagen bei
einem mittleren RGB-Kanalwert von 82,5. Der dritte
Block führt den gespeicherten Gast- und Modellzustand
weiter. Der zweite CPU-Checkpoint hat SHA-256
`6efb92516da2e2d5445fe53f70149b5f31077b4e7f2e20c6e99c540c3e2e9d44`.

#### Erste physische Modellminute mit lokaler Ratenkorrektur

Für Seed 54 waren der Startbildschirm und die ausführbare
Beobachterdatei in beiden Armen identisch. Beide Arme
verwendeten die lokale Richtungswahl, eigene Aktionen und
deren tatsächlich ausgeführte Rückmeldungen. Alle 1.200
Fenster beider Arme sind geprüft. Die 105 motorischen
Gewichte hatten zu Beginn dieselbe Summe von 125,76.

| Maß nach einer Modellminute | Bisherige lokale Lernregel | Mit lokaler Ratenkorrektur |
| --- | ---: | ---: |
| Summe der Motorgewichte im CPU-Checkpoint | 90,54 | 130,93 |
| Fenster mit Geräteausgabe | 1.200 | 1.200 |
| Wirksame Zeigerbewegungen | 1.185 | 1.165 |
| Rückkehr zur vorletzten Zeigerposition | 387 | 374 |
| Verschiedene Handlungsmuster im gesamten Block | 547 | 341 |
| Links- und Rechtsklicks insgesamt | 380 | 142 |
| Radereignisse abwärts | 644 | 977 |

Die lokale Ratenkorrektur erhielt in diesem Netzstart die
erregende Projektion. Die Handlungsvielfalt sank und
Radereignisse abwärts wurden häufiger. Die Übertragung
auf längere freie Sitzungen bleibt offen. Der native Vergleich
liegt unter
`motor-projection.PIrXMuId/physical-rate-minute/projection-report.json`
im selben privaten Archiv. Der erste Lauf ist mit dem
früheren [plastischen Kontrolllauf](observatory/DESKTOP_MOTOR.md#gepaarter-minutenvergleich-der-lernregime)
gepaart.

Die Wiederholung mit Seed 55 bestätigte den Erhalt der
Motorgewichte und den Rückgang der Handlungsmuster. Der
Eingriff verschob die Ausgaben diesmal auf Rechtsklicks
und Aufwärtsrollen. Der Geräte-Audit prüfte erneut alle
1.200 Fenster je Arm.

| Maß für Seed 55 | Bisherige lokale Lernregel | Mit lokaler Ratenkorrektur |
| --- | ---: | ---: |
| Summe der Motorgewichte im CPU-Checkpoint | 92,25 | 132,72 |
| Verschiedene Handlungsmuster | 583 | 356 |
| Wirksame Zeigerbewegungen | 1.166 | 881 |
| Blockierte Bewegungen | 34 | 319 |

#### Getrennte Plastizität für motorische Verstärkung und Abschwächung

Die lokale STDP-Regel kann die vorgeschlagene positive
Gewichtsänderung und die vorgeschlagene negative Änderung
einer motorischen Afferenz getrennt skalieren. Die Faktoren
liegen zwischen null und eins. Die Skalierung findet vor
der Gewichtsbegrenzung und dem numerischen Übertrag statt.
Die lokale Regel für intrinsischen Strom und Strukturtrieb
bleibt separat. Die synaptische Übertragung verwendet
weiterhin das tatsächlich gespeicherte Gewicht.

```bash
python3 -B -m observatory.live "$STATE" "$OUT" "${OPTIONS[@]}" \
  --motor-ltp-scale 1.0 --motor-ltd-scale 0.5
```

Der erste Vergleich hält nur die Abschwächung an motorischen
Afferenzen auf dem halben Ausgangsniveau. Für beide Netzstarts
bleiben die aufgezeichneten Bilder und Geräteausgaben im
Replay gleich. Geprüft werden die Gesamtstärke der Projektion,
die Ausgaben und die Vielfalt der Handlungsmuster. Der
Beobachter speichert beide Faktoren in der nativen Lernregel
und prüft sie beim Wiederanlauf. Die Faktorwerte sind
Versuchseinstellungen.

Das Framework kann Faktoren pro Vorzeichen multiplizieren.
Damit ist die Rechenregel für kombinierte synaptische,
zelluläre und regionale Einflüsse vorhanden. Der erste
Versuch setzt einen festen Faktor am motorischen Ziel.
Wie einzelne Synapsen, Zellen und Regionen ihre Faktoren
aus lokaler Erfahrung anpassen, bleibt die nächste
Forschungsfrage. Lean prüft den Einheitsbereich des
Produkts und die Schranken der Änderung bei festem
Lernvorschlag. [Formale Plastizitätsschranken](https://github.com/SirGator/NERVA_Math/commit/57f8523)

Nach den ersten 320 Fenstern reproduzierte der Kontrollarm
in beiden Seeds die aufgezeichneten Befehle, Motorvektoren
und Modellzeiten exakt. Beide Kandidaten behielten mit der
abgeschwächten motorischen LTD eine höhere Gewichtssumme.
Die Zahl verschiedener Ausgaben stieg bei Seed 54 und
sank bei Seed 55. Die Zahl der vorhergesagten Klickfenster
stieg in beiden Fällen.

| Seed | Summe der Motorgewichte bisher → LTD 0,5 | Verschiedene Muster bisher → LTD 0,5 | Klickfenster bisher → LTD 0,5 |
| ---: | ---: | ---: | ---: |
| 54 | 118,50 → 127,21 | 150 → 181 | 43 → 58 |
| 55 | 120,11 → 129,57 | 199 → 187 | 144 → 185 |

Die Vorschläge aus dem Replay wurden nicht an den Gast
gesendet. Die Daten und CPU-Zwischenstände liegen privat
unter `nerva-action-timing-IBUNpeiY/motor-metaplasticity.h2uuy7MO`.
Der Vergleich bis Fenster 1.200 bestätigte bei beiden Seeds
den Erhalt der Motorgewichte. Die Vielfalt der Vorschläge
war über die ganze Modellminute geringer. Die Klickzahl
nahm bei Seed 54 ab und bei Seed 55 zu.

| Seed | Summe der Motorgewichte bisher → LTD 0,5 | Verschiedene Muster bisher → LTD 0,5 | Klickfenster bisher → LTD 0,5 |
| ---: | ---: | ---: | ---: |
| 54 | 90,54 → 130,00 | 525 → 227 | 380 → 79 |
| 55 | 92,25 → 133,17 | 558 → 254 | 467 → 655 |

Der Kontrollarm reproduzierte in beiden Fällen alle 1.200
Entscheidungen, Motorvektoren und Zeitgrenzen. Seine CPU-
Endzustände waren bytegleich mit den physischen Referenzen.

Dass der bisherige Pfad lesbar bleibt, wurde am privaten
CPU-Checkpoint des Bibliotheksgasts geprüft. Der neue
Beobachter speicherte das vorhandene Modell der Version 3
bytegenau und reproduzierte danach 128 Beobachtungen
einschließlich der Motorvektoren, Spikezahlen und
Modellzeiten. Der Vollbild-Gastlauf verwendet weiterhin
seine eigene Checkpoint-Kette.

#### Lokale Anpassung der motorischen Lernempfindlichkeit

Mit `--motor-metaplasticity` führt die unmittelbare
Pair-STDP-Regel für jede aktive motorische Afferenz je eine
Spur für positive und negative Änderungen. Jede Spur
speichert den geglätteten Betrag des bisherigen Vorschlags
und die aktuelle Lernempfindlichkeit. Der aktuelle Vorschlag
verwendet zunächst die gespeicherten Faktoren. Danach
bewegt der beobachtete Unterschied zum Erwartungswert die
Empfindlichkeit innerhalb ihres Bereichs. Wiederholte
gleichartige Vorschläge senken sie zur Untergrenze.
Abweichende Vorschläge können sie wieder anheben.

Der effektive Faktor ist das Produkt aus Synapsenfaktor,
Zellfaktor und dem Grundfaktor der motorischen Region.
Die Zelle bildet ihre lokale Feuerrate mit einer
Zeitkonstante von zwei Modellsekunden. Über dem
experimentellen Zielwert von 80 Hz dämpft sie positive
und negative Gewichtsänderungen gemeinsam. Die
Homöostase des intrinsischen Stroms und des Strukturtriebs
folgt ihrer eigenen Regel. Die neuronale Dämpfung
übersteigt den Faktor eins nie.

| Faktor | LTP | LTD |
| --- | ---: | ---: |
| Synapse bei erster Beobachtung | 1 | 0,625 |
| Untergrenze bei wiederholten Vorschlägen | 0,6 | 0,125 |
| Motorischer Grundfaktor | 1 | 0,8 |

Je Lernvorschlag wird die zuständige Spur mit einem
Anteil von 1/256 aktualisiert. Der Vorschlagsbetrag wird
mit 0,00012 normiert und bei eins begrenzt. Die Parameter
dienen dem Vergleich mit der festen LTD-Skalierung und
sind Forschungswerte.

```bash
python3 -B -m observatory.live "$STATE" "$OUT" "${OPTIONS[@]}" \
  --motor-metaplasticity
```

Die nativen Checkpoints sichern beide Synapsenspuren
und die Feuerratenspuren. Beim Entfernen einer Synapse
oder Zelle werden ihre Spuren entfernt. Der Neustarttest
erhält bereits angepasste Faktoren und die folgenden
Motorimpulse. Lean prüft den Einheitsbereich einer
Mischung und die Abnahme eines gewichteten Fehlers bei
konstantem Vorschlag in exakter reeller Arithmetik. Die
Kontraktion bezieht sich auf die Lernspur unter dieser
Bedingung. Die Stabilität des rückgekoppelten Netzes ist
eine eigene empirische Frage. [Formale Kontraktionsschranke](https://github.com/SirGator/NERVA_Math/commit/9a2ef4c)

Im ersten Replay-Abschnitt veränderten sich die
Synapsenfaktoren an allen 105 motorischen Afferenzen
beider Seeds. Der Median der effektiven LTD-Skala lag
nach 320 Fenstern bei 0,150 für Seed 54 und bei 0,147
für Seed 55. Der zelluläre Faktor lag im Median bei
eins. Bei Seed 55 dämpften einzelne Motorzellen mit
höherer Feuerrate ihre Updates geringfügig.

| Seed | Summe der Motorgewichte Basis / feste LTD / adaptiv | Verschiedene Muster Basis / feste LTD / adaptiv | Klickfenster Basis / feste LTD / adaptiv |
| ---: | ---: | ---: | ---: |
| 54 | 118,50 / 127,21 / 129,68 | 150 / 181 / 188 | 43 / 58 / 51 |
| 55 | 120,11 / 129,57 / 132,21 | 199 / 187 / 195 | 144 / 185 / 174 |

Die Eingabebilder und rückgemeldeten Geräteaktionen sind
in allen drei Bedingungen aufgezeichnete Referenzen.
Die adaptive Variante sendete ihre Vorschläge im Replay
nicht an den Gast. Die neuen Beobachter laden zudem
reale CPU-Checkpoints der Versionen 1 bis 4 und
speichern sie bytegenau erneut. Die Replays und die
Kompatibilitätsprüfung liegen privat unter
`nerva-action-timing-IBUNpeiY/adaptive-motor-gains.BklWSTHR`.

Nach 1.200 Fenstern erzeugte die adaptive Regel in beiden
Seeds mehr Handlungsmuster als die feste LTD-Variante.
Der bisherige Kontrollarm erreichte die größte Vielfalt.
Die Motorgewichtssumme lag in beiden adaptiven Armen über
ihrem jeweiligen Ausgangswert von 125,76 und 128,00.

| Seed | Summe der Motorgewichte Basis / feste LTD / adaptiv | Verschiedene Muster Basis / feste LTD / adaptiv | Klickfenster Basis / feste LTD / adaptiv |
| ---: | ---: | ---: | ---: |
| 54 | 90,54 / 130,00 / 141,13 | 525 / 227 / 343 | 380 / 79 / 89 |
| 55 | 92,25 / 133,17 / 143,90 | 558 / 254 / 345 | 467 / 655 / 628 |

Der Median der effektiven LTD-Skala betrug am Ende 0,128
beziehungsweise 0,122. Der zelluläre Faktor lag dann im
Median bei 0,928 und 0,890. In beiden Seeds wurde der
adaptive Replay nach Fenster 320 aus dem gespeicherten
Zustand fortgesetzt. Die physische Prüfung beider Seeds
ist für den freigegebenen Vergleichsgast eingeplant.

#### Szenenwechsel und motorische Erregbarkeit nach längerer Stille

Die Gegenprobe kreuzte zwei CPU-Checkpoints desselben
Gasts mit zwei archivierten Kamerafolgen. Jeder Zweig
erhielt 64 Bilder ohne neue Aktionskopien. Die helle
Firefox-Folge stammte aus dem ersten Block, die dunkle
Abmeldefolge aus dem Anfang des dritten Blocks. Der
späte Checkpoint mit der zugehörigen dunklen Folge
reproduzierte alle 64 aufgezeichneten Befehle,
Motorvektoren, Spikezahlen und Zeitgrenzen exakt.

| Modellzeit am Start | Heller Firefox, aktive Fenster / Richtungsfenster | Dunkler Abmeldedialog, aktive Fenster / Richtungsfenster |
| ---: | ---: | ---: |
| 278,4 s | 55 / 6 | 0 / 0 |
| 518,4 s | 18 / 0 | 0 / 0 |

Eine helle Szene reaktivierte Teile der Ausgabe auch
im späteren Zustand. Die mittlere Zahl der Sehrezeptor-
und Kernspikes im hellen Arm blieb zwischen den
Checkpoints ähnlich. Die Motorausgabe blieb dennoch
schwächer. Die beobachtete Helligkeit und der
fortgeschriebene Modellzustand tragen damit beide
zum Aktivitätsausfall bei.

Beim Checkpoint nach 518,4 Modellsekunden war der
intrinsische Strom aller 105 Motorzellen negativ. Der
Median lag bei −5,07 Potenzialeinheiten pro Sekunde.
Die lokale Schätzung der Eingangsrate lag zwischen
39,88 und 47,53. Bei geringer Ausgangsaktivität
und einem Eingangs-Sollwert von 50 reagiert die
vorhandene Homöostase auf diesen Bereich vor allem mit
Strukturtrieb. Die Gegenprobe verschob nur den negativen
Motorstrom in eingefrorenen Kopien in Richtung null.

| Anteil des Stromabstands zu null | Heller Firefox, aktive Fenster / Richtungsfenster | Dunkler Abmeldedialog, aktive Fenster / Richtungsfenster |
| ---: | ---: | ---: |
| 0 % | 7 / 0 | 0 / 0 |
| 12,5 % | 22 / 7 | 0 / 0 |
| 50 % | 24 / 10 | 23 / 3 |
| 100 % | 24 / 9 | 24 / 12 |

Jeder Bildzweig lief über 24 Fenster. In einem zusätzlichen
Zweig mit 24 schwarzen Kamerabildern blieb die
Motorausgabe bei allen Stromeingriffen aus. Die Bilder
wurden im Replay gehalten, die Gewichte blieben erhalten.
Die getrennte motorische Homöostase kann mit denselben
lokalen Uhren im eingefrorenen Modell auf einen
niedrigeren Eingangs-Sollwert eingestellt werden. Eine
Stromgrenze bei null begrenzt die Erholung auf den Abbau
der Hemmung. Je Bedingung wurden 72 Fenster mit einem
gehaltenen Dialogbild und separat 72 Fenster mit einem
schwarzen Kontrollbild verarbeitet. Die lokalen Uhren
liefen alle 100 ms. Der Feuerraten-Sollwert betrug 8 Hz.

| Eingangs-Sollwert | Dialog, aktive Fenster / Richtungsfenster | Dialog, mittlerer Eigenstrom am Ende | Schwarz, aktive Fenster |
| ---: | ---: | ---: | ---: |
| 50 | 0 / 0 | −5,080 | 0 |
| 35 | 62 / 21 | −0,483 | 0 |

Bei 35 kam der erste Befehl im zehnten Fenster. Die
Motorgewichtssumme blieb in beiden Armen bei 29,5494.
Der Vergleich mit demselben Dialogbild wurde an allen drei
gesicherten Blockgrenzen wiederholt. Bei 50 und mit schwarzem
Kontrollbild blieb die Ausgabe an jeder Blockgrenze aus.

| Modellsekunden am Start | Sollwert 35, aktive Dialogfenster / Richtungsfenster |
| ---: | ---: |
| 398,4 | 66 / 34 |
| 518,4 | 62 / 21 |
| 638,4 | 63 / 26 |

Alle drei Checkpoints stammen aus derselben Trajektorie.
Die Replays messen die Reaktion auf gehaltene Bilder. Die
ausgegebenen Befehle wurden im Gast nicht ausgeführt.
Der unveränderte physische Lauf blieb im zweiten und dritten
Block über insgesamt 4.800 geprüfte Fenster stumm. Nach
638,4 Modellsekunden wurde der dritte Gast- und Modellstand
gemeinsam gesichert und der vierte Block gestartet.

Die Kamera- und CPU-Fingerabdrücke sowie die
Einzelantworten liegen unter
`nerva-action-timing-IBUNpeiY/late-motor-recovery.859wlxli`.
Aus diesem Verzeichnis lassen sich die archivierten
JSON-Anfragen für die Gewichts- und Stromprobe direkt an
`cargo run --locked --release --example motor_mass` im
Verzeichnis `research` übergeben. Die Pfade in den Anfragen
zeigen auf die erhaltenen lokalen Checkpoints und Bilder.

#### Feste motorische LTD in zwei gepaarten Gastläufen

Beide Paare begannen jeweils mit identischen Startpixeln.
Der Geräte-Audit bestätigte in jedem der vier Arme alle 1.200 Fenster.
Die Variante halbierte LTD an Afferenzen zu Motorzellen.
Die lokale LTP-Skala betrug eins.

| Maß | Seed 54, Basis | Seed 54, LTD halbiert | Seed 55, Basis | Seed 55, LTD halbiert |
| --- | ---: | ---: | ---: | ---: |
| Motorgewichtssumme am Ende | 90,544 | 130,004 | 92,248 | 133,019 |
| Verschiedene Handlungsmuster | 547 | 280 | 583 | 342 |
| Linke und rechte Klicks | 380 | 106 | 467 | 636 |
| Abwärtsrollen | 644 | 1.039 | 206 | 0 |
| Wirksame Zeigerbewegungen | 1.185 | 990 | 1.166 | 1.056 |
| Blockierte Bewegungen | 15 | 210 | 34 | 144 |

In beiden Seeds erhielt der Eingriff mehr Motorgewicht und
verringerte die beobachtete Handlungsvielfalt. Bei Seed 54
nahm Abwärtsrollen zu. Bei Seed 55 stieg die Klickzahl.
Der direkte physische Vergleich mit der adaptiven Regel läuft.
Journale und CPU-Fingerabdrücke liegen unter
`nerva-action-timing-IBUNpeiY/motor-metaplasticity.h2uuy7MO/physical`.

#### Motorische Homöostase mit realer Desktop-Rückkopplung

Ein separater Offline-Gast startete in beiden Armen aus
demselben Xfce-Abmeldedialog mit Firefox im Hintergrund.
Der erste Bildfingerabdruck war identisch. Das CPU-Modell
stammte aus dem ununterbrochenen Lauf nach 638,4
Modellsekunden. Die Arme liefen über je 160 Fenster oder
acht Modellsekunden. Mit dem Beispiel im Observatorium
lässt sich das Protokoll wiederholen.

| Maß | Sollwert 50 | Sollwert 35 |
| --- | ---: | ---: |
| Fenster mit gesendetem Befehl | 1 | 146 |
| Verschiedene Handlungsmuster | 1 | 123 |
| Wirksame Zeigerbewegungen | 0 | 73 |
| Linke und rechte Klicks | 0 | 29 |
| Motorische Wartungsaktualisierungen | 0 | 8.380 |

Bei 35 wurde zuerst im siebten Fenster die Eingabetaste
gesendet. Im folgenden Kamerabild war der Dialog verschwunden.
Damit änderte eine Motorausgabe bereits früh die folgenden
Eingaben. In beiden Armen bestätigte der Geräte-Audit
jedes Fenster. Ein unabhängiger Replay aus den archivierten
Kamerabildern und Aktionskopien ergab für beide Arme einen
bytegleichen finalen CPU-Checkpoint. Die Wartungsaktualisierungen
betrafen nur Motorzellen. Der Audit registrierte keine
Änderungen an Gewichten oder Topologie. Der Vergleich
misst kurzfristige motorische Reaktivierung in einem Gast
mit einem Netzstart. Er prüft keinen Lernerfolg über Stunden.

Die Startszene war eine neue Gastkopie mit einem anderen
Firefox-Bild als in der archivierten Dialogfolge. Journale,
Startbild, Originalbefehle und Fingerabdrücke liegen unter
`nerva-action-timing-IBUNpeiY/motor-homeostasis-physical.uI1UoUNR`.

Im ersten Arm des Minutenvergleichs wurde derselbe
Sollwert 35 über 1.200 Fenster mit eingefrorenen Gewichten
angewandt. Die Ausgabe blieb über alle sechs Abschnitte
zu je zehn Modellsekunden erhalten. Sie trat pro Abschnitt
in 187, 199, 200, 200, 199 und 199 Fenstern auf. Über die
ganze Minute wurden 582 Handlungsmuster, 499 wirksame
Zeigerbewegungen und 262 Klicks erfasst. Der Geräte-Audit
bestätigte alle Fenster. Der gepaarte Arm mit Sollwert 50
gab in 1.200 Fenstern einen Gerätebefehl aus.

Eine nachträgliche Prüfung mit einem stabilen Bildmerkmal
ordnete die beiden Trajektorien bei 35 der Debian-Anmeldung
zu. Im Acht-Sekunden-Arm war sie ab Fenster 12 bis zum Ende
sichtbar, darunter in 145 der 146 aktiven Fenster. Im
Minutenarm entfielen 1.182 der 1.184 aktiven Fenster auf
die Anmeldung. Die Ausgabestatistik misst damit nahezu
vollständig motorische Aktivität außerhalb der laufenden
Desktop-Anwendungen. Der erneute Versuch startet aus einer
geöffneten Mousepad-Sitzung. Eine Kameragrenze für Abmeldung
und Anmeldung beendet die Sitzung vor der nächsten Ausgabe.
Ein physischer Vorversuch hielt bereits am Abmeldedialog
vor dem ersten Modellfenster an.

#### Motorische Homöostase mit aktivem lokalem Lernen

Die Variante übernimmt die aktive Pair-STDP-Regel samt
Spuren aus dem Quellcheckpoint. Sie aktiviert die begrenzte
motorische Homöostase bei festgehaltener Topologie. Mit
denselben 160 archivierten Bildern und tatsächlich gesendeten
Aktionskopien aus dem Gastversuch wurde die Wirkung der
Lernregel zunächst im Replay geprüft.

| Bedingung | Fenster mit Modellbefehl | Motorische Spikes | Gewichtserhöhungen / Abschwächungen |
| --- | ---: | ---: | ---: |
| Sollwert 35, Gewichte eingefroren | 147 | 6.039 | 0 / 0 |
| Sollwert 35, lokale STDP aktiv | 147 | 5.063 | 13.126.598 / 5.879.133 |
| Sollwert 50, lokale STDP aktiv | 0 | 0 | 13.121.536 / 5.793.074 |

Die Gewichtszähler erfassen Aktualisierungen einschließlich
mehrfacher Änderungen derselben Synapse. Bei 35 blieb die
Motorausgabe mit und ohne Lernen über gleich viele Fenster
aktiv. Die Befehlslisten unterschieden sich in 137 Fenstern.
Der Replay verwendet dieselbe archivierte Rückkopplung in
allen Armen. Diese wechselt nach dem Abmeldedialog zur
Anmeldung. Ein Vorteil beim Erwerb oder Abruf von Fähigkeiten
erfordert einen neuen Gastversuch in einer Anwendung.

Im Lernarm mit Sollwert 35 waren Befehle, Motorvektoren,
gemessene Lern- und Wartungswerte und Endcheckpoint nach einem
Neustart bei Fenster 80 identisch mit dem durchgehenden Replay.
Die Endzustände und Rohdaten sind unter
`nerva-action-timing-IBUNpeiY/motor-homeostasis-learning.C432tVDH`
gesichert.

Im ersten physischen Arm mit adaptiver Motorplastizität und
Seed 54 ergaben sich nach einer Modellminute 435
Handlungsmuster bei einer Motorgewichtssumme von 141,590.
Der feste LTD-Arm hatte 280 Muster und eine Summe von
130,004. Der Basisarm hatte 547 Muster und eine Summe von
90,544. Es handelt sich hier um den separaten Versuch zur
Metaplastizität. Der kombinierte Versuch schaltet die
adaptiven Faktoren am vorhandenen CPU-Checkpoint zu und
hält die bisherige Pair-STDP-Regel samt Lernspuren aktiv.

Im Basisarm, bei fester LTD und bei adaptiver Plastizität
war bei Seed 54 über jeweils 1.200 Fenster kein anhaltender
Treffer des Bildmerkmals der Debian-Anmeldung sichtbar.
Die Gegenprüfung verwendete denselben RGB-Ausschnitt, der
im vorherigen Minutenarm den Sitzungswechsel erkannte.
Die drei Prüfberichte liegen unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/metaplastic-greeter-audit.json`.

Die separate Mousepad-Probe lädt ihren eigenen Gast-Snapshot.
Ihr Vorversuch stoppte am Abmeldedialog ohne Modellfenster
und ohne Gerätebefehl. Beim Replay ergab der so gespeicherte
CPU-Zustand bytegenau denselben Checkpoint wie die Quelle.

Im ersten Mousepad-Arm mit aktiver STDP und Sollwert 50
bestätigte der Geräte-Audit alle 160 Fenster. In 55 Fenstern
gingen Befehle an den Gast. Die Kamerafolge zeigt, dass
Tastendrücke Inhalt in das zunächst leere Dokument einfügten.
Der Gegenarm mit Sollwert 35 lud denselben Modellstand und
hatte denselben Fingerabdruck des ersten Kamerabilds. Die
Aufzeichnungen liegen unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi`.

Im ersten Vierfachvergleich erhielten alle Arme dasselbe
gehaltene Bild aus einer offenen Mousepad-Sitzung, denselben
Checkpoint nach 638,4 Modellsekunden und keine neuen
Aktionskopien. Die synaptische Lernregel war aktiv, die
Topologie fest. Die Ausgaben wurden nur aufgezeichnet.

| Eingangs-Sollwert | Motorische Metaplastizität | Fenster mit Modellbefehl | Motorische Spikes |
| ---: | --- | ---: | ---: |
| 35 | aus | 158 / 160 | 6.308 |
| 35 | an | 159 / 160 | 6.918 |
| 50 | aus | 48 / 160 | 68 |
| 50 | an | 62 / 160 | 83 |

Die Kombination mit Sollwert 35 reproduzierte nach einem
Neustart bei Fenster 80 alle Messreihen und einen bytegleichen
Endcheckpoint. Der Vergleich misst Reaktionen auf ein statisches
Anwendungsbild. Die Prüfung mit echten Rückwirkungen im Gast
folgt aus demselben Mousepad-Startsnapshot. Rohdaten, Versionen
und Checkpoint-Fingerabdrücke liegen unter
`nerva-action-timing-IBUNpeiY/motor-rule-interaction.8Fw5kB1N`.

Die Kameraprüfung des Sollwert-50-Arms fand drei wiederholte
Einfügungen derselben Ziffer. Auf den einzelnen Tastenbefehl
`0` in den nullbasierten Fenstern 20, 27 und 57 folgte im
jeweils nächsten Bild ein zusätzliches Nullzeichen im
Mousepad-Dokument. Die Beispiele wurden nachträglich aus
den archivierten Bildern bestimmt. Sie zeigen eine
wiederholbare Wirkung des Tastendrucks. Ob das Modell die
Wirkung gelernt hat, bleibt mit diesen Beobachtungen offen.

Ein unabhängiger Replay des Sollwert-50-Arms reproduzierte
alle 160 Fenster und nach einem Neustart bei Fenster 80 den
CPU-Endcheckpoint bytegenau. Im Sollwert-35-Arm waren 158
der ersten 159 durch das Gerätejournal bestätigten Fenster
aktiv. Die beiden Läufe begannen pixelgleich. Der
abschließende gemeinsame Gast- und Modellcheckpoint des
zweiten Arms wurde zum Zeitpunkt dieser Auswertung noch
geschrieben.

Ein zusätzlicher Replay verwendete alle 160 aufgezeichneten
Mousepad-Bilder und dieselben gesendeten Aktionskopien des
35er-Arms. Ohne Metaplastizität reproduzierte er sämtliche
Befehle, Motorvektoren und Zeitgrenzen. Mit Metaplastizität
blieben ebenfalls 159 Fenster aktiv. Die Zahl der
Motorspikes stieg von 6.351 auf 6.822. In 151 Fenstern
unterschieden sich die Befehlslisten. Beide Replay-Arme
erhielten dieselbe aufgezeichnete Rückkopplung, auch wenn
ihre Ausgaben abwichen. Der Versuch prüft deshalb die
motorische Reaktion auf dieselbe Eingabefolge.
Das Protokoll liegt unter
`nerva-action-timing-IBUNpeiY/motor-rule-interaction.8Fw5kB1N/recorded-mousepad-report.json`.

Die Ortsprüfung der jeweils 160 Kamerabilder verwendete einen
exakten RGB-Ausschnitt der Mousepad-Menüleiste. Bei Sollwert 50
war er in 84 Bildern sichtbar, davon 33 mit gesendetem Befehl.
Bei Sollwert 35 war er in 158 Bildern sichtbar, davon 157 mit
gesendetem Befehl. In beiden Journals fehlten die beiden
Bildmerkmale für Abmeldedialog und Anmeldung. Damit blieb der
Großteil der Befehle des 35er-Arms mit sichtbarer Menüleiste
verbunden. Die Kategorisierung erfasst die Sichtbarkeit dieses
Ausschnitts und prüft bei verdeckter Leiste nicht, welche
Anwendung fokussiert war. Die Bildprüfung ist in
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/application-visibility.json`
gesichert.

Der zweite physische Netzstart der separaten Plastizitätsprobe
ergab nach je einer Modellminute 583 Handlungsmuster im
Basisarm, 342 mit halbierter LTD und 395 mit adaptiver
Metaplastizität. Die Motorgewichtssumme betrug im festen Arm
133,019 und im adaptiven Arm 144,095. Der Geräte-Audit
bestätigte je Arm alle 1.200 Fenster. Die Kameraprüfung
fand in keinem der drei Journale von Seed 55 einen
anhaltenden Treffer des Anmeldemerkmals. Das Muster aus
Seed 54 wiederholte sich damit im zweiten Netzstart. Der
adaptive Arm lag bei der Handlungsvielfalt zwischen
festem LTD-Eingriff und Basisarm.

Die beiden 160-Fenster-Journale aus dem Mousepad-Vergleich
weisen bei Sollwert 50 rund 34,87 Millionen und bei Sollwert
35 rund 35,18 Millionen synaptische Aktualisierungen aus.
Die Zahl der Synapsen betrug durchgehend 18.911. Die
motorischen Wartungsänderungen stiegen von 121 auf 8.400.
Die Zahl eingegangener Aktionskopien stieg von 168 auf 885.
Die unterschiedlichen Ausgaben lieferten der Lernregel
damit auch unterschiedliche Rückkopplungen. Der
Gastvergleich misst das Verhalten mit diesen
Rückkopplungen. Die Zahl der Gewichtsänderungen allein
belegt keinen Lernvorteil.

Im gekreuzten Replay mit aktiver STDP erhielt jeder Sollwert
beide aufgezeichneten Folgen aus je 160 Bildern und
Aktionskopien. Alle vier Arme begannen am selben
Modellcheckpoint. Die beiden Replays mit ursprünglichem
Sollwert reproduzierten Befehle, Motorvektoren und Zeitgrenzen
ihrer Gastläufe. Bei gekreuztem Sollwert wurden die
aufgezeichneten Aktionskopien weiter eingespielt.

| Aufgezeichnete Folge | Aktive Fenster bei Sollwert 50 | Aktive Fenster bei Sollwert 35 |
| --- | ---: | ---: |
| Gastlauf mit Sollwert 50 | 55 | 159 |
| Gastlauf mit Sollwert 35 | 52 | 159 |

Der Unterschied der Motorausgabe blieb bei jeweils gleicher
Eingabefolge erhalten. Dieser Vergleich prüft die Reaktion
auf die aufgezeichnete Folge ohne neue Gastinteraktion.
Das Protokoll liegt unter
`nerva-action-timing-IBUNpeiY/motor-rule-interaction.8Fw5kB1N/crossed-mousepad-feedback.json`.

Im unveränderten Langzeitgast blieb die Motorausgabe auch im
fünften Block stumm. Der Geräte-Audit bestätigte dies für die
ersten 2.399 Fenster. Alle 2.400 Fenster des vorliegenden
Journals enthalten null Motorspikes. Die Kernpopulationen
erzeugten dagegen in den Blöcken 2 bis 5 jeweils rund 5,42,
5,30, 5,28 und 5,28 Millionen Spikes. Die motorische Stille
bestand somit bei weiterhin aktiver zentraler Verarbeitung.
Der gemeinsame Gast- und Modellcheckpoint des fünften Blocks
war zum Messzeitpunkt noch nicht abgeschlossen.

Die Probe mit gehaltenen Bildern wurde am vierten gesicherten
Checkpoint nach 758,4 Modellsekunden wiederholt. Beim
archivierten Abmeldedialog ergab Sollwert 35 in 62 von
72 Fenstern eine Ausgabe, davon 23 mit Richtung. Bei
Sollwert 50 sowie in der unveränderten Kopie blieb die
Ausgabe aus. Auch das schwarze Kontrollbild erzeugte in
keinem Arm einen Motorspike. Die Motorgewichte blieben in
allen drei Armen erhalten. Das Ergebnis erweitert den
Vergleich um eine spätere Blockgrenze derselben Trajektorie.

Der Vierfachvergleich mit gehaltenem Mousepad-Bild wurde
am vierten Langzeitcheckpoint nach 758,4 Modellsekunden
wiederholt. Alle Arme nutzten dieselbe aktive STDP-Regel
und erhielten keine neuen Aktionskopien.

| Sollwert | Aktive Fenster ohne Metaplastizität | Aktive Fenster mit Metaplastizität |
| ---: | ---: | ---: |
| 50 | 53 / 160 | 63 / 160 |
| 35 | 158 / 160 | 158 / 160 |

Bei Sollwert 35 stieg die Zahl der Motorspikes mit
Metaplastizität von 6.281 auf 6.844. Damit blieb der
Sollwert auch am späteren Checkpoint der größere
Einflussfaktor für die Anzahl aktiver Fenster.
Die Rohdaten liegen im Unterverzeichnis `block04` von
`nerva-action-timing-IBUNpeiY/motor-rule-interaction.8Fw5kB1N`.

Im STDP-Vergleich mit den 160 aufgezeichneten Bildern und
Aktionskopien des 35er-Gastarms blieb die Homöostase in
beiden Varianten aktiv. Mit und ohne Gewichtslernen
entstanden je 159 aktive Fenster und 8.400 motorische
Wartungsänderungen. Die Variante mit STDP erzeugte 6.351
Motorspikes, die Variante mit eingefrorenen Gewichten
6.861. Die Befehlslisten unterschieden sich in 153 Fenstern,
erstmals im sechsten Fenster. Die lernende Variante
reproduzierte den Gastlauf. Beide Replay-Arme erhielten
fest aufgezeichnete Aktionskopien. Die Probe erfasst den
Einfluss der eingeschalteten synaptischen Regel auf die
Motorausgabe bei gleicher Eingabe.

Der vierte Langzeitcheckpoint wurde zusätzlich mit den ersten
160 Kamerafenstern des folgenden stummen Blocks abgespielt.
Die Folge enthielt 127 unterschiedliche Bilder und keine
ausgeführten Aktionen. Bei eingefrorenen Gewichten erzeugte
Sollwert 35 in 148 Fenstern Befehle und insgesamt 5.105
Motorspikes. Bei Sollwert 50 blieben Befehle und Motorspikes
aus. Die Reaktivierung war somit auch mit der tatsächlich
aufgezeichneten Bildfolge sichtbar. Die Befehle wurden im
Replay aufgezeichnet. Das Protokoll liegt unter
`nerva-action-timing-IBUNpeiY/motor-rule-interaction.8Fw5kB1N/block05-camera-recovery.json`.

Der Geräte-Audit des abgeschlossenen Mousepad-Arms mit
Sollwert 35 bestätigte 159 aktive Fenster von 160. Der
Gast- und Modellcheckpoint dieses Arms wurde gemeinsam
gesichert.

Die ersten 80 Fenster der Fortsetzung ab 646,4
Modellsekunden wurden unabhängig aus dem CPU-Checkpoint
wiederholt. Der Replay reproduzierte Befehle, Motorvektoren
und Zeitgrenzen bis 650,4 Modellsekunden. Der Geräte-Audit
bestätigte 77 aktive Fenster und 39 wirksame
Zeigerbewegungen. Im selben Ausschnitt wurden 17.624.046
Gewichtsänderungen und 4.200 motorische Wartungsänderungen,
aber keine Strukturänderungen registriert. Die Zähler
umfassen wiederholte Änderungen derselben Synapsen.
Das Prüfprotokoll liegt unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/continuation-prefix-replay.json`.

Die Motorzustände an den gesicherten Blockgrenzen 1, 3 und 4
zeigen einen Stillstand des Eigenstroms. Für jede der 105
Motorzellen war ihr jeweiliger Wert an allen drei Grenzen
bitgenau gleich. Der Median betrug −5,072. Auch die Summe
der geprüften Motorgewichte blieb je Zelle gleich. Die
lokalen Eingangsraten variierten und lagen durchgehend
unter Sollwert 50. Am Ende des ersten Blocks hatten 5
Motorzellen die Obergrenze des Strukturtriebs erreicht,
am Ende der Blöcke 3 und 4 alle 105. Der unveränderte
Gastlauf zeigt damit einen motorischen Zustand, in dem
der Strukturtrieb weiter anstieg und der Eigenstrom
über die gemessenen Blockgrenzen gleich blieb.

Im ersten längeren Mousepad-Abschnitt nach dem Neustart
sanken die Motorspikes über sechs aufeinanderfolgende
40-Fenster-Intervalle von 1.248 über 598, 260, 127 und 76
auf 51. Die Zahl aktiver Fenster betrug dabei 38, 39,
36, 25, 20 und 16. Ab dem nullbasierten Fenster 190
erschien im geprüften Präfix der Speicherdialog des
Screenshot-Programms. Der Rückgang der Motorspikes hatte
bereits vorher eingesetzt. Die ersten 240 Fenster zeigen
somit erhöhte Aktivität nach dem Neustart mit anschließendem
Abfall und einem Wechsel des sichtbaren Anwendungskontexts.

Im auditierten Präfix von 280 Fenstern ging die Motorausgabe
weiter zurück. In den letzten 40 Fenstern wurden 29
Motorspikes gezählt, gegenüber 1.248 in den ersten 40.
Die Kernpopulationen erzeugten in jedem der sieben
Abschnitte zwischen 98.032 und 98.116 Spikes. In jedem
Abschnitt wurden 2.100 motorische Wartungsänderungen
registriert, und die STDP-Gewichtszähler blieben aktiv.
Damit lässt sich der Rückgang in diesem Präfix weder
durch einen Einbruch der gesamten Kernaktivität noch
durch ausgefallene motorische Wartungsaktualisierungen
erklären. Die Messung lässt offen, wie sich die Eingänge
einzelner Motorzellen und ihre Eigenströme verändert haben.

Die Zell- und Routenmessungen des laufenden Blocks zeigen,
dass der negative Eigenstrom während des erneuten
Aktivitätsrückgangs weiter abgebaut wurde. In den ersten 40
Fenstern lagen 2.267 von 4.200 Motorzellmesswerten bei null,
in den Fenstern 321 bis 360 waren es 4.167. Der niedrigste
Eigenstrom stieg dabei von −1,843 auf −0,490. Die Zahl der
synaptischen Ankünfte an den Motorzellen blieb mit 40.228
und 40.218 ähnlich. Ihre aufsummierte positive Amplitude
sank von 9.177 auf 8.997. Ankünfte mit negativer Amplitude
wurden auf diesen Routen nicht registriert. Die Aggregate
zeigen weiter abnehmende Hemmung und eine schwächere
positive Eingangssumme. Sie geben noch keinen Aufschluss
darüber, wie die Ankünfte zeitlich auf einzelne Motorzellen
verteilt waren.

Der Rückgang im laufenden Mousepad-Gast betraf viele
Motorzellen. Zwischen dem Ende des ersten und des
40. Fensters feuerten alle 105 Motorzellen. Zwischen
dem Ende von Fenster 241 und 280 feuerten 23, zwischen
321 und 360 feuerten 26. Die Schwellen aller Motorzellen
waren an den Stichproben nach Fenster 1, 40, 240, 360
und 400 unverändert. Damit lässt sich der Rückgang in
diesen Abschnitten auf eine kleinere aktive Population
eingrenzen. Die Stichproben bestimmen nicht die
Membranspannungen unmittelbar vor der Spikeentscheidung.

Der fünfte Block des unveränderten Langzeitgasts ist
inzwischen bei 878,4 Modellsekunden gesichert und für alle
2.400 Fenster auditiert. Im anschließenden Replay des
gehaltenen Abmeldedialogs erzeugte Sollwert 35 in 60 von
72 Fenstern Befehle, davon 24 mit Richtung. Die unveränderte
Kopie und Sollwert 50 blieben stumm. Das schwarze
Kontrollbild erzeugte bei beiden Sollwerten keine
Motorspikes.

Die Spannungsmessungen an den Fensterenden zeigen einen
Unterschied zwischen mittlerer Schwellennähe und den
Messwerten unmittelbar unter der Schwelle. In den ersten
80 Fenstern lagen 1.156 von 8.400 Motorzellmesswerten
weniger als 0,01 unter der jeweiligen Feuerschwelle.
In den Fenstern 321 bis 400 waren es 510. Der Median
des Schwellenabstands war im späteren Abschnitt dennoch
kleiner, 0,02541 gegenüber 0,03044. Gleichzeitig sanken
die Motorspikes pro Abschnitt von 1.846 auf 50. Diese
Endmessungen zeigen, dass der Median allein den Rückgang
der Motorausgabe nicht abbildet. Sie erfassen keine
kurzzeitigen Spannungsspitzen innerhalb eines Fensters.

Der Replay mit zielzellgenauer Ankunftsmessung reproduzierte
die Befehle, Motorvektoren und Zeitgrenzen der ersten 360
Fenster. In den ersten 40 Fenstern und den Fenstern 321
bis 360 trafen 40.228 beziehungsweise 40.218 synaptische
Ereignisse an den Motorzellen ein. In beiden Ausschnitten
gab es keine zwei Ankünfte zur selben Mikrosekunde an
derselben Zielzelle. Die Zahl der Motorspikes sank von
1.248 auf 26. Der Unterschied lässt sich damit nicht
durch wegfallende exakt gleichzeitige Ankünfte erklären.
Zeitliche Summation über mehrere Mikrosekunden bleibt
eine offene Erklärung.

Die zielzellgenaue Diagnose wurde auf überlappende
Zeitfenster erweitert. Bei jeder Ankunft wurde die
Amplitude aller Ankünfte derselben Zielzelle im
zurückliegenden Intervall einschließlich der aktuellen
Ankunft summiert. Das 95. Perzentil dieser Eingangssumme
betrug in den Fenstern 1–40 und 321–360 für 1 ms und
5 ms jeweils 0,23049 und 0,22410, für 20 ms 0,92190
und 0,89639. Die 1- und 5-ms-Messwerte enthielten
jeweils nur die aktuelle Ankunft. Die Summen messen
keine Membranantwort mit Leck und Reset.
Das Protokoll liegt unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/continuation-motor-input-windows.json`.

Der Geräte-Audit bestätigte in den ersten 1.000 Fenstern
des längeren Gastlaufs 266 aktive Fenster. Die fünf
200-Fenster-Abschnitte enthielten 158, 56, 22, 16 und
14 aktive Fenster. Damit hielt der Rückgang in diesem
Präfix an.

Eine ergänzende Rechnung gewichtete jede Ankunft je Zielzelle
exponentiell mit der Membranzeitkonstante von 20 ms. Der
Eingangswert wurde am Beginn des Replays mit null
initialisiert und bei jeder Ankunft gemessen. Die Rechnung
berücksichtigt weder den Eigenstrom noch Reset oder
Refraktärzeit. In den ersten 40 Fenstern erreichte die
Eingangssumme bei 12.874 von 40.228 Ankünften mindestens
den Wert 1. In den Fenstern 321–360 war das bei 55 von
40.218 Ankünften der Fall. Der Median sank nur von
0,99385 auf 0,97551. Die Lage nahe der Feuerschwelle kann
damit erklären, warum eine kleine Verschiebung der
Eingangssumme große Unterschiede in der Häufigkeit
schwellennaher Eingänge erzeugt. Die Zähler dieser
Rechnung sind keine vorhergesagten Spikes.
Das Protokoll liegt unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/continuation-leaky-input-proxy.json`.

Der Geräte-Audit bestätigte in den ersten 1.199 Fenstern
des längeren Gastblocks 279 aktive Fenster. Das Journal
enthielt bereits alle 1.200 Fenster. Der gemeinsame
Gast- und Modellcheckpoint wurde noch geschrieben.

Der native Integrationsaudit prüfte die Spannungen direkt
an den Eingangsereignissen. Beide 40-Fenster-Abschnitte
reproduzierten die Gastaufzeichnung für Befehle,
Motorvektoren und Zeitgrenzen. Außerhalb der Refraktärzeit
sank der Median des Abstands zwischen Schwelle und
Potenzial plus Eingang von 0,03247 auf 0,02478. Zugleich
stieg das fünfte Perzentil dieses Abstands von 0,00168
auf 0,00881. Die seltenen schwellenächsten Integrationen
entfernten sich somit von der Schwelle, während der
Median sich annäherte. Die Zahl registrierter Spikes sank
von 1.248 auf 26 und die Zahl der in die Refraktärzeit
fallenden Integrationen von 1.246 auf 26. Das schließt
eine Zunahme refraktär blockierter Eingänge in diesem
Vergleich aus.
Das Protokoll liegt unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/continuation-motor-integration.json`.

Für dieselben Integrationen wurde außerhalb der
Refraktärzeit gezählt, wann das aufgezeichnete Potenzial
plus der mit einem Faktor multiplizierte summierte Eingang
die aufgezeichnete Schwelle erreicht. Die Originalfaktoren
reproduzierten die tatsächlichen Spike-Zahlen in beiden
Abschnitten.

| Eingangsfaktor | Fenster 1–40 | Fenster 321–360 |
| --- | ---: | ---: |
| 1,000 | 1.248 | 26 |
| 1,010 | 2.215 | 143 |
| 1,025 | 4.092 | 744 |
| 1,050 | 7.945 | 3.613 |
| 1,100 | 15.164 | 16.956 |

Jede Rechnung verwendet den aufgezeichneten Zustand vor
dem jeweiligen Ereignis. Ein zusätzlicher
Schwellenübertritt verändert daher weder spätere Zustände
noch Lernspuren oder Gastaktionen. Die Werte zeigen die
Empfindlichkeit der Integrationen gegenüber einer
Eingangsverstärkung. Sie erlauben keine Aussage über
motorische Vielfalt, anhaltende Aktivität oder geeignete
Verstärkungsfaktoren im geschlossenen Regelkreis.
Das Protokoll liegt unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/continuation-motor-input-gain.json`.

Die Hardware-Ereignisse des sechsten Blocks im
unveränderten Basislauf zeigen in den ersten 2.399
Fenstern weiterhin keine motorische Ausgabe. Die letzte
aufgezeichnete Beobachtung begrenzt das vorletzte Fenster
für die Geräteprüfung. Der gemeinsame Checkpoint dieses
Blocks wurde zu diesem Zeitpunkt noch geschrieben.

Der erste längere Mousepad-Block ist vollständig
gesichert. Der Geräte-Audit bestätigte 279 aktive
Fenster von 1.200 bei vollständiger Übereinstimmung
der gesendeten Aktionen mit dem Journal. Der
Modellcheckpoint liegt bei 706,4 kumulierten
Modellsekunden. Der zweite Block setzt aus diesem
Gast- und Modellcheckpoint fort.

Die Schwellenrechnung lässt sich aus dem versiegelten
Block wiederholen. Der Replay-Observer muss den
Integrationsaudit unterstützen. Die zweite Eingabedatei
ist der ursprüngliche Observer des Elternlaufs, dessen
Hash zur Prüfung des Ausgangscheckpoints dient. Aus
dem Verzeichnis `research`:

```bash
NERVA_OBSERVER_BINARY="$audit_observer" python3 -m observatory.motor_gain \
  "$mousepad_block" "$parent_observer" "${gain_report}.json"
```

Die getrennte Zählung von Motorvektor, dekodierten
Befehlen und tatsächlich gesendeten Aktionen lokalisiert
den erneuten Aktivitätsverlust im zweiten Mousepad-Block.

| Fenster | Motorvektor null | Motoraktivität ohne dekodierten Befehl | Dekodiert, aber ohne gesendete Aktion | Aktion gesendet |
| --- | ---: | ---: | ---: | ---: |
| Block 1, 1–200 | 22 | 12 | 8 | 158 |
| Block 2, 1–500 | 471 | 5 | 0 | 24 |

Der Geräte-Audit bestätigte alle 700 Aktionskopien.
Im späteren Intervall führten 24 von 29 Fenstern mit
Motoraktivität zu einer gesendeten Aktion. Zugleich
lief die lokale Gewichtsplastizität weiter. Das Journal
zählte dort rund 73,63 Mio. Potenzierungen und 35,07 Mio.
Abschwächungen im Gesamtnetz. In diesem Abschnitt erklärt
vor allem die seltene motorische Aktivität die geringe
Zahl beobachteter Handlungen. Die Zählung belegt weder
erlernte Handlungseffekte noch, welche lokalen Updates
den Motorikzustand verursachten.
Die Rohzählung liegt unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/continuation-command-attrition.json`.

Im sechsten Block des unveränderten Basislaufs ist der
gemeinsame Checkpoint jetzt bei 998,4 kumulierten
Modellsekunden gesichert. Der Geräte-Audit bestätigte
2.400 Fenster ohne motorische Ausgabe.

Im Mousepad-Arm mit Sollwert 35 wurden die lokalen
Zustände aller 105 Motorneuronen im versiegelten ersten
Block erneut ausgelesen. Das Replay reproduzierte
Motorvektoren, Befehle und Zeitgrenzen bis Fenster 360.

| Fensterende | Motorneuronen am Eigenstromlimit von 0 | Median Eigenstrom | Median lokaler Strukturtrieb |
| --- | ---: | ---: | ---: |
| 1 | 41 | −0,1362 | 2,8305 |
| 40 | 76 | 0 | 2,7960 |
| 100 | 96 | 0 | 2,7473 |
| 200 | 103 | 0 | 2,6682 |
| 320 | 103 | 0 | 2,5740 |
| 360 | 102 | 0 | 2,5421 |

In den ersten 200 Fenstern des ersten Blocks und den
ersten 500 Fenstern des zweiten Blocks änderte der
Homöostaseregler im Mittel beide Male 52,5 lokale
Zustände je Fenster. Die mittlere Zahl motorischer
Spikes fiel von 11,545 auf 0,092 je Fenster. Die
Änderungsereignisse erfassen Eigenstrom und Strukturtrieb.
Mit festgehaltener Topologie kann der Strukturtrieb in
diesem Versuch keine neuen Pfade bilden. Das Erreichen
der Eigenstromobergrenze belegt die begrenzte
Regelreserve in diesem Arm. Die Wirkung einer anderen
Obergrenze muss im geschlossenen Regelkreis gemessen
werden.
Das Replay-Protokoll liegt unter
`nerva-action-timing-IBUNpeiY/action-reuse.kMi1thsi/continuation-motor-local-homeostasis-states.json`.

Im ersten gepaarten Replay zur Eigenstromobergrenze
erhielten beide Arme denselben ursprünglichen
Modellcheckpoint, Mousepad-Bilder und dieselben
aufgezeichneten Aktionskopien. STDP und motorische
Homöostase mit Eingabesollwert 35 blieben aktiv.
Grenze 0 reproduzierte in allen 160 Fenstern die
aufgezeichneten Motorvektoren, Befehle und Zeitgrenzen.
Bei Grenze 1 stimmten diese Werte gemeinsam in 110
Fenstern überein. Beide Arme hatten in 159 Fenstern
einen von null verschiedenen Motorvektor. Die Summe
aller Motorvektorwerte stieg von 6.351 auf 6.388.
Der beobachtete maximale Eigenstrom entsprach in
beiden Armen der jeweiligen Obergrenze.
Damit ist für diesen anfangs aktiven Abschnitt eine
Änderung der Ausgabe bei ähnlicher Aktivität belegt.
Ob mehr Eigenstrom während des späteren Rückgangs
hilft, bleibt zu messen. Im Replay beeinflusst die
veränderte Ausgabe die nachfolgenden Eingaben nicht.
Die Einzelberichte liegen unter
`nerva-action-timing-IBUNpeiY/motor-rule-interaction.8Fw5kB1N/current-limit.Iuh59vbb/`
als `limit-0.json` und `limit-1.json`.

Der Geräte-Audit des zweiten längeren Mousepad-Blocks
prüfte die ersten 1.199 Fenster und bestätigte 33 aktive
Fenster, drei Zeigerbewegungen, zwei Scrollaktionen und
einen Linksklick. Der gemeinsame Gast- und
Modellcheckpoint wurde noch geschrieben.

Der verlängerte Replay-Vergleich führt beide Arme
nach den ersten 160 Fenstern über die ersten 600
Fenster des gesicherten Anschlussblocks fort. Bei
Grenze 0 stimmen Befehle, Motorvektoren und Zeitgrenzen
in allen 760 Fenstern mit dem Gastjournal überein.

| Fenster des Anschlussblocks | Motoraktiv bei Grenze 0 | Motoraktiv bei Grenze 1 |
| --- | ---: | ---: |
| 1–100 | 100 | 100 |
| 101–200 | 78 | 94 |
| 201–300 | 44 | 54 |
| 301–400 | 33 | 38 |
| 401–500 | 18 | 19 |
| 501–600 | 14 | 14 |

Bei Grenze 1 bleibt die Motoraktivität in den mittleren
Abschnitten häufiger erhalten. Im letzten Abschnitt
erreichen beide Arme dieselbe Zahl motoraktiver Fenster
und dieselbe Summe der Motorvektorwerte von 26. Die
höhere Obergrenze verzögert den Rückgang in diesem
Replay. Ein nachhaltiger Nutzen und die Wechselwirkung
mit Metaplastizität bleiben offen.
Die Rohdaten stehen als `extended-0.json` und
`extended-1.json` neben den Berichten des kurzen Replays.

Der Vierfachvergleich ergänzt die beiden Eigenstromarme
um dieselbe lokale Metaplastizität. Alle Arme verwenden
Sollwert 35, laufende STDP, denselben Modellstart sowie
dieselben aufgezeichneten Bilder und Aktionskopien.

| Eigenstromgrenze | Metaplastizität | Motoraktive Fenster im 600-Fenster-Anschluss |
| --- | --- | ---: |
| 0 | aus | 287 |
| 1 | aus | 319 |
| 0 | an | 600 |
| 1 | an | 600 |

Mit Metaplastizität waren alle sechs 100-Fenster-
Abschnitte durchgehend motoraktiv. In beiden Armen
betrug die Summe der Motorvektorwerte im Anschluss
27.158. In den ersten 160 Fenstern wurde in beiden
Armen maximal Eigenstrom 0 beobachtet. Die höhere
Obergrenze brachte hier keinen sichtbaren Zusatznutzen
für die gemessene Aktivität. Für den laufenden
Desktop fehlen weiterhin der Interaktionsvergleich
und die Prüfung von Handlungsvielfalt und
Schleifenbildung.
Die Einzelberichte stehen als `extended-meta-0.json`
und `extended-meta-1.json` neben den übrigen Replay-Daten.

Der zweite längere Mousepad-Block ohne Metaplastizität
ist vollständig gesichert. Der Geräte-Audit bestätigte
33 aktive Fenster von 1.200. Der Modellcheckpoint liegt
bei 766,4 kumulierten Modellsekunden. Bei den drei
wirksamen Zeigerbewegungen kehrte der Zeiger jeweils
zum Ursprung der vorherigen wirksamen Bewegung
zurück. Die Zählung übernimmt den Bewegungsverlauf aus
dem ersten Block. Dort waren es 13 Rückkehrbewegungen
bei 63 Positionswechseln.

Der kurze geschlossene Desktopvergleich bei Sollwert 35
startete in beiden Armen aus demselben Modellcheckpoint
und mit identischen Startpixeln. Der Geräte-Audit
bestätigte alle Aktionskopien.

| Metrik in 160 Fenstern | Ohne Metaplastizität | Mit Metaplastizität |
| --- | ---: | ---: |
| Fenster mit gesendeter Aktion | 159 | 159 |
| Verschiedene gesendete Tastenkombinationen | 145 | 138 |
| Effektive Anzahl der Tastenkombinationen | 130,99 | 125,78 |
| Wirksame Zeigerbewegungen | 77 | 77 |
| Rückkehr zur vorherigen Zeigerposition | 27 | 18 |
| Klicks | 41 | 34 |
| Scrollaktionen | 31 | 39 |

Die Metaplastizität veränderte damit bereits im kurzen
Abschnitt die Zusammensetzung der Handlungen. Die
geringere Zahl der Rückkehrbewegungen geht in diesem
Paar mit etwas geringerer Tastenvielfalt einher. Es
handelt sich um einen einzelnen Modellstart und je
acht Modellsekunden. Der Versuch misst ausgeführte
Handlungen, ohne deren Wirkung als erlernt zu
klassifizieren.
Die Einzelberichte stehen als
`application-learning-campaign/exploration-report.json`
im Mousepad-Versuchsordner und
`paired-35-exploration.json` im Ordner der Regelvergleiche.

Der zweite kurze Desktopvergleich bei Sollwert 50
ist abgeschlossen. Beide Arme starteten aus demselben
Modellcheckpoint und mit identischen Startpixeln.
Der Geräte-Audit bestätigte alle 320 Aktionskopien.

| Metrik in 160 Fenstern | Ohne Metaplastizität | Mit Metaplastizität |
| --- | ---: | ---: |
| Fenster mit gesendeter Aktion | 55 | 73 |
| Verschiedene gesendete Tastenkombinationen | 35 | 37 |
| Effektive Anzahl der Tastenkombinationen | 28,27 | 26,00 |
| Wirksame Zeigerbewegungen | 4 | 1 |
| Klicks | 2 | 6 |
| Scrollaktionen | 0 | 0 |

Mit Metaplastizität wurden bei Sollwert 50 in diesem
Paar häufiger Aktionen gesendet. Zugleich waren die
Tastenkombinationen stärker auf häufig wiederkehrende
Muster konzentriert und der Zeiger bewegte sich
seltener. Die beiden Sollwerte wurden am selben
Modellstart geprüft. Acht Modellsekunden pro Arm
geben keine Auskunft über langfristige Vielfalt oder
Erwerb einer Handlung-Wirkungs-Assoziation.
Die Rohzählung liegt als `paired-50-exploration.json`
im Ordner der Regelvergleiche.

Der längere geschlossene Arm mit Sollwert 35 und
Metaplastizität wurde vom gemeinsamen Modellursprung
und Anwendungssnapshot gestartet. Er schreibt
zunächst nach 160 Fenstern einen Gast- und
Modellcheckpoint. Der folgende Block ist auf 1.200
Fenster ausgelegt und übernimmt den lokalen
Regelzustand aus diesem Checkpoint.

Der Startblock des langen Metaplastizitätsarms
wiederholte die kurze Bedingung bei Sollwert 35 mit
demselben Observer, Modellcheckpoint und Gast-Snapshot.
Die Modellzeitgrenzen stimmten in allen 160
aufgezeichneten Fenstern überein. Das Kamerabild wich
ab Fenster 2 erstmals ab, der Motorvektor ab Fenster 5
und die gesendete Aktion ab Fenster 7. Das Kamerabild
wich in 155 von 160 Fenstern ab. Der Geräte-Audit des
zweiten Starts bestätigte in den ersten 159 Fenstern
158 mit gesendeter Aktion, 68 wirksame
Zeigerbewegungen und 15 Rückkehrbewegungen.

Der erneute Start bestätigt hohe anfängliche Aktivität
unter dieser Bedingung und zeigt zugleich die
Variabilität geschlossener Desktoptrajektorien bei
identischem Start. Gleiche Modellzeitgrenzen und das
gleiche erste Bild sichern die Vergleichbarkeit am
Ursprung. Für spätere Fenster werden Unterschiede
in den empfangenen Bildern Teil der Rückkopplung.
Die Rohzählung steht als
`adaptive-35-restart-comparison.json` im Ordner der
Regelvergleiche. Der gemeinsame Checkpoint des
zweiten Starts wurde noch geschrieben.

Eine Pixelintervention im Replay isolierte die frühe
Abweichung der beiden Starts mit Metaplastizität.
Beide Originalsequenzen reproduzierten in ihren
ersten 16 Fenstern die aufgezeichneten Motorvektoren,
Befehle und Modellzeitgrenzen. Im Eingriff blieb die
erste Sequenz einschließlich ihrer Aktionskopien
erhalten. Nur das Kamerabild in Fenster 2 wurde
durch das Bild aus dem zweiten Start ersetzt.

| Eingabe im Replay | Erste abweichende Motorausgabe | Fenster mit abweichender Motorausgabe |
| --- | ---: | ---: |
| Originalsequenz | keine | 0 von 16 |
| Nur Bild 2 ersetzt | 5 | 12 von 16 |
| Bilder 2–5 ersetzt | 5 | 12 von 16 |
| Zweite Originalsequenz mit eigenen Aktionskopien | 5 | 12 von 16 |

In diesem Startpaar genügte das zweite Kamerabild,
um bei unveränderten Aktionskopien ab Fenster 5 die
neuronale Ausgabe zu verändern. Übereinstimmende
Zählwerte bedeuten keine identischen Motorvektoren
zwischen den Eingriffen. Der Versuch misst den
Einfluss der visuellen Eingabe auf den Modellverlauf.
Er lokalisiert weder die entscheidenden Pixel noch
die Ursache des Bildunterschieds im Gast.
Das Protokoll steht als
`adaptive-35-visual-prefix-substitution.json` im
Ordner der Regelvergleiche.

Der Pixelvergleich des entscheidenden zweiten
Kamerabilds ergab genau 18 geänderte Pixel. Sie
bildeten eine senkrechte Linie bei x = 3 und
y = 81–98 im 1.280 × 800 großen RGB-Bild. Die
Linie wechselte von Weiß auf RGB (13, 13, 13).
Die Bilder in den Fenstern 1 und 3–6 stimmten
zwischen den beiden Starts exakt überein.

Bei unveränderten übrigen Bildern und Aktionskopien
änderten die oberen sechs Pixel die Motorausgabe
ab Fenster 9, die unteren zwölf Pixel ab Fenster 6
und die ganze Linie ab Fenster 5. Damit genügte
hier bereits ein Teil der Linie für eine verzögerte
Auswirkung im Modell. Die Bildquelle im Gast und
das Verhalten bei anderen Modellstarts bleiben offen.
Das Protokoll steht als
`adaptive-35-visual-strip-substitution.json` im
Ordner der Regelvergleiche.

Der native Spike-Audit des Eingriffs mit der gesamten
18-Pixel-Linie verfolgte die erste Abweichung
je beobachteter Population. Er verglich Spike-Ereignisse
nach Zell-ID und Modellzeit mit dem unveränderten
Replay.

| Population | Erstes Fenster mit abweichenden Spikes | Zeit seit Fensterbeginn |
| --- | ---: | ---: |
| Sensorik | 2 | 2,247 ms |
| Verarbeitung | 3 | 5,251 ms |
| Motorik | 5 | 20,312 ms |

In Fenster 2 unterschieden sich 20 aufgezeichnete
sensorische Ereignisse in der symmetrischen Differenz
der beiden Replays. In Fenster 3 traten Unterschiede
in allen acht Verarbeitungspartitionen auf. Die erste
abweichende motorische Spike-Aufzeichnung fiel mit
der Änderung des Motorvektors in Fenster 5 zusammen.
Der Audit erfasste eine Stichprobe der Sensorzellen
und bestimmt damit für diese Population den frühesten
beobachteten Zeitpunkt. Er bestimmt keine einzelne
verantwortliche synaptische Kette.
Das Protokoll steht als
`adaptive-35-visual-strip-spikes.json` im Ordner der
Regelvergleiche.

Die Bildschirmaufnahmen identifizieren die 18-Pixel-
Linie als Einfügemarke am Anfang der leeren
Mousepad-Zeile. Im ersten Start war sie in den
Fenstern 1 und 3 sichtbar und in Fenster 2
ausgeblendet. Beim zweiten Start war sie in allen
drei Fenstern sichtbar. Die tatsächlich gesendeten
Aktionen stimmten bis einschließlich Fenster 6
überein. Vor dem abweichenden Kamerabild gab es
in beiden Läufen noch keine gesendete Aktion.

Damit ist der frühe Reizunterschied in diesem Paar
eine sichtbare Änderung des Editorzustands, wie sie
beim Blinken der Einfügemarke entsteht. Die erste
spätere Abweichung der Aktionen lässt sich daher
nicht als unmittelbarer Effekt eines zuvor anders
ausgeführten Befehls werten. Der Bild- und
Aktionsvergleich steht als
`adaptive-35-caret-audit.json` im Ordner der
Regelvergleiche.

Die Wirkung der Einfügemarke wurde in drei
Lernbedingungen geprüft. Je Bedingung starteten
beide Replays aus demselben Modellcheckpoint und
unterschieden sich nur durch die Sichtbarkeit der
Marke im zweiten Bild. Die motorische Homöostase
blieb aktiv, die Topologie blieb fixiert und die
Aktionskopien blieben gleich. Im Arm mit
eingefrorenen Gewichten meldete der Observer
keine Potenzierung oder Abschwächung.

| Gewichtsregel | Erste Änderung des Motorvektors | Fenster mit geändertem Motorvektor | Fenster mit geändertem dekodierten Befehl |
| --- | ---: | ---: | ---: |
| Eingefroren | 5 | 12 | 10 |
| STDP | 5 | 12 | 9 |
| STDP mit Metaplastizität | 5 | 12 | 9 |

Die frühe motorische Auswirkung benötigt in diesem
Replay keine laufende Gewichtsplastizität.
Die Zählung sagt nichts darüber aus, wie stark
die einzelnen veränderten Motorvektoren voneinander
abweichen oder wie die Lernregeln langfristig auf
solche Reize reagieren.
Das Protokoll steht als
`adaptive-35-caret-learning-ablation.json` im
Ordner der Regelvergleiche.

Der siebte Block des unveränderten Basislaufs ist
bei 1.118,4 kumulierten Modellsekunden gesichert.
Der Geräte-Audit bestätigte alle 2.400 Fenster
ohne gesendete motorische Aktion. Der Modell-
checkpoint und sein Vorgängermanifest stimmen
mit den aufgezeichneten Hashes überein.

In den Blöcken 6 und 7 blieb auch die motorische
Spike-Zahl bei null. Die visuelle Population
emittierte in beiden Blöcken jeweils rund 9,26 Mio.
Spikes. Im siebten Block zählte das Modell zugleich
140.876.711 Potenzierungen und 66.613.654
Abschwächungen im Gesamtnetz. Der Befund grenzt
die anhaltende Inaktivität auf die motorische
Population ein und belegt fortgesetzte neuronale
Aktivität und lokale Gewichtsänderungen im selben
Lauf. Welche Änderungen die Motorik langfristig
wieder aktivieren könnten, bleibt offen.

Der Startcheckpoint des langen Metaplastizitätsarms
ist bei 646,4 kumulierten Modellsekunden gesichert.
Der Geräte-Audit bestätigte 159 gesendete
Aktionsfenster von 160. Der native Neustart prüfte
Checkpoint-Hash, Modellzeit, letzte Aktionskopie
und die weiterhin aktive Metaplastizität. Der
1.200-Fenster-Anschlussblock wurde aus diesem
Modell- und Gastzustand gestartet. In seinen ersten
40 geprüften Fenstern wurden 40 Aktionen gesendet.
Der Vergleich über den späteren Aktivitätsrückgang
des Kontrollarms steht noch aus.

Der Geräte-Audit der ersten 200 Anschlussfenster
verglich dieselben zehn Modellsekunden in beiden
Desktoparmen bei Sollwert 35.

| Metrik | Ohne Metaplastizität | Mit Metaplastizität |
| --- | ---: | ---: |
| Fenster mit gesendeter Aktion | 158 | 200 |
| Fenster mit motorischen Spikes | 178 | 200 |
| Motorische Spikes | 2.309 | 9.134 |
| Verschiedene gesendete Tastenkombinationen | 116 | 171 |
| Wirksame Zeigerbewegungen | 56 | 92 |
| Rückkehr zur vorherigen Zeigerposition | 11 | 21 |
| Blockierte Bewegungen | 0 | 4 |

Alle 400 Aktionskopien stimmten mit den
Geräteereignissen überein. Mit Metaplastizität waren
mehr Fenster motorisch aktiv und es wurden mehr
unterschiedliche Kombinationen gesendet. Zugleich
stieg der Anteil der Rückkehrbewegungen von 19,6 %
auf 22,8 % der wirksamen Positionswechsel. Beide Arme
stammen aus demselben Modellstart. Ihre Gastbilder
entwickelten sich während der Interaktion auseinander.
Das Ergebnis ist ein Präfixvergleich. Der gemeinsame
Checkpoint des vollständigen Anschlussblocks steht
noch aus. Das Protokoll liegt als
`adaptive-long-prefix-200.json` im Ordner der Regelvergleiche.

In den Anschlussfenstern 201–400 setzte der
Kontrollarm den Aktivitätsrückgang fort. Er
sendete in 56 von 200 Fenstern Aktionen und
emittierte 171 motorische Spikes. Mit
Metaplastizität wurden in allen 200 Fenstern
Aktionen gesendet und 9.000 motorische Spikes
registriert. Dieser Arm zeigte 172 verschiedene
gesendete Kombinationen sowie 84 wirksame
Zeigerbewegungen. Darunter waren 20
Rückkehrbewegungen. Im Kontrollarm waren es
41 Kombinationen und vier wirksame
Zeigerbewegungen ohne beobachtete Rückkehr.

Die geschlossene Desktopinteraktion erhält damit
im bisherigen Einzelvergleich den Aktivitätsvorteil
aus dem Replay über den beginnenden Einbruch des
Kontrollarms hinaus. Ob der Vorteil bis zum Ende
anhält oder sich auf andere Modellstarts überträgt,
bleibt offen. Das gepaarte 400-Fenster-Protokoll
steht als `adaptive-long-paired-prefix-400.json`
im Ordner der Regelvergleiche.

Nach 600 Anschlussfenstern ist die motorische
Aktivität mit Metaplastizität weiterhin in jedem
Fenster in eine gesendete Aktion übergegangen.
Der Kontrollarm sendete in den Fenstern 401–600
nur noch in 22 von 200 Fenstern Aktionen.

| Je 200 Fenster mit Metaplastizität | 1–200 | 201–400 | 401–600 |
| --- | ---: | ---: | ---: |
| Motorische Spikes | 9.134 | 9.000 | 8.884 |
| Verschiedene Tastenkombinationen | 171 | 172 | 158 |
| Effektive Anzahl der Tastenkombinationen | 150,38 | 147,06 | 131,58 |
| Wirksame Zeigerbewegungen | 92 | 84 | 94 |
| Rückkehr zur vorherigen Zeigerposition | 21 | 20 | 31 |

Die Aktivität blieb über die ersten 30 Modellsekunden
des Anschlussblocks hoch. Die Verteilung der
Tastenkombinationen konzentrierte sich im letzten
Abschnitt stärker. Dort stieg der Anteil der
Rückkehrbewegungen auf 33,0 %. Das Ergebnis trennt
den Erhalt von Motoraktivität vom Erhalt der
Handlungsvielfalt im selben Verlauf.
Der Geräte-Audit bestätigte alle 1.200 Aktionskopien
beider Präfixe. Das Protokoll steht als
`adaptive-long-paired-prefix-600.json` im Ordner der
Regelvergleiche.

Die absoluten Zeigerereignisse der ersten 600
Anschlussfenster unterscheiden einzelne
Rückkehrbewegungen von Serien zwischen zwei
Positionen. Für diese Auswertung zählen nur
wirksame Positionswechsel. Fenster ohne Bewegung
unterbrechen die Folge der Positionen nicht.

Mit Metaplastizität kehrten 72 von 270
Positionswechseln zur vorletzten Position zurück.
Davon lagen 40 in Serien mit mindestens zwei
aufeinanderfolgenden Rückkehrbewegungen. Die
längste Serie umfasste vier Rückkehrbewegungen
über die Fenster 461–467. Ohne Metaplastizität
waren alle elf Rückkehrbewegungen unter
61 Positionswechseln einzeln. Bei gleicher
Bewegungszahl lagen beide Arme anfangs nahe
beieinander. Unter den ersten 61 Bewegungen
zählte der adaptive Arm zwölf Rückkehrbewegungen,
der Kontrollarm elf. Diese Bewegungszahl war
nach 132 beziehungsweise 531 Fenstern erreicht.
Die spätere Häufung von Serien im adaptiven Arm
ist deshalb zusammen mit der längeren
motoraktiven Phase zu bewerten.
Die Auswertung steht als
`adaptive-long-prefix-600-motion-streaks.json`
und `adaptive-long-prefix-600-motion-streaks-matched.json`
im Ordner der Regelvergleiche.

Im ersten 600-Fenster-Abschnitt änderte sich das
nächste Kamerabild nach jedem wirksamen
Positionswechsel beider Arme. Um die Veränderung
abseits des bewegten Zeigers zu schätzen, wurden
jeweils 32 Pixel um die aus den Gerätekoordinaten
berechnete alte und neue Zeigerposition
ausgeblendet. In allen vier Bewegungsklassen
betrug der Median der verbleibenden geänderten
Pixel null.

| Arm und Bewegung | Bewegungen | Mit Änderung außerhalb der Zeigerbereiche |
| --- | ---: | ---: |
| Mit Metaplastizität, Rückkehr | 72 | 8 |
| Mit Metaplastizität, andere Bewegung | 198 | 35 |
| Ohne Metaplastizität, Rückkehr | 11 | 2 |
| Ohne Metaplastizität, andere Bewegung | 50 | 19 |

Ein abweichender Bildhash nach einer Bewegung
erfasst in diesem Abschnitt häufig nur Änderungen
in den Zeigerbereichen. Die räumliche Schätzung
erfasst keine Bedeutung der Pixeländerung. Andere
gleichzeitige Aktionen und autonome Änderungen
der Anzeige können ebenfalls zum Bildvergleich
beitragen.
Das Protokoll steht als
`adaptive-long-prefix-600-motion-camera-masked.json`
im Ordner der Regelvergleiche.

Die Motoraktivität blieb mit Metaplastizität über
800 Anschlussfenster durchgehend in gesendeten
Aktionen sichtbar. Ohne Metaplastizität bestätigte
der Geräte-Audit im selben Zeitraum 252 aktive
Fenster. In den Fenstern 601–800 sendete der
Kontrollarm 16-mal, der adaptive Arm 200-mal.

Im adaptiven Arm stieg die Zahl verschiedener
Tastenkombinationen im vierten Abschnitt
von 158 auf 170. Zugleich sank der Anteil der
Rückkehrbewegungen von 31 unter 94 auf 20 unter
95 wirksamen Zeigerbewegungen. Die zuvor
beobachtete Konzentration der Handlungen setzte
sich in diesem Verlauf somit nicht fort.
Der gemeinsame Checkpoint des Blocks steht noch
aus. Die Rohdaten stehen als
`adaptive-long-paired-prefix-800.json` im Ordner
der Regelvergleiche.

Nach 50 Modellsekunden im Anschlussblock bestätigte
der Geräte-Audit 1.000 von 1.000 Aktionsfenstern mit
Metaplastizität und 266 von 1.000 ohne Metaplastizität.
In den Fenstern 801–1.000 registrierte der adaptive
Arm 8.970 motorische Spikes, 173 verschiedene
Tastenkombinationen und 85 Positionswechsel.
Darunter waren 29 Rückkehrbewegungen. Der
Kontrollarm registrierte im selben Abschnitt nur
26 motorische Spikes, 14 Aktionsfenster und
keinen Positionswechsel.

Die Rückkehrquote des adaptiven Arms stieg im
fünften Abschnitt erneut, während die effektive
Vielfalt der Aktionen von 142,86 auf 147,06 anstieg.
Die beiden Verhaltensmaße entwickelten sich damit
in diesem Abschnitt unterschiedlich.
Das Protokoll steht als
`adaptive-long-paired-prefix-1000.json` im Ordner
der Regelvergleiche. Ein zweiter 1.200-Fenster-Block
ist für den Vergleich mit dem bereits gesicherten
zweiten Kontrollblock vorbereitet. Seine Ausführung
setzt den vollständig geprüften ersten Checkpoint
voraus.

Die erste adaptive Modellminute ist vollständig
aufgezeichnet. Vor dem gemeinsamen Checkpoint
ließ sich das Präfix von 1.199 Fenstern in
beiden Armen abschließend gegen die jeweils
nachfolgende Aufnahme prüfen.

| Metrik im 1.199-Fenster-Präfix | Ohne Metaplastizität | Mit Metaplastizität |
| --- | ---: | ---: |
| Fenster mit gesendeter Aktion | 279 | 1.199 |
| Motorische Spikes | 2.637 | 54.055 |
| Verschiedene Tastenkombinationen | 146 | 584 |
| Wirksame Zeigerbewegungen | 63 | 536 |
| Rückkehr zur vorherigen Zeigerposition | 13 | 152 |
| Blockierte Bewegungen | 0 | 61 |
| Klicks | 20 | 280 |
| Scrollaktionen | 24 | 279 |

Der Anteil der Rückkehrbewegungen lag im
adaptiven Arm bei 28,4 % und im Kontrollarm
bei 20,6 %. Der deutliche Unterschied im
Aktivitätsniveau geht damit in diesem
Einzelvergleich mit mehr unterschiedlichen
Aktionen und zugleich mit häufigerem
Zurückkehren einher. Ob sich das Verhalten
nach weiterer Lernzeit stabilisiert oder
auf andere Ausgangsnetze überträgt, ist
offen. Der Gast- und Modellcheckpoint wurde
noch geschrieben. Das Protokoll steht als
`adaptive-long-paired-prefix-1199.json`
im Ordner der Regelvergleiche.

Die gespeicherten Strukturmessungen zeigen einen
Unterschied im Gewichtsverlauf der motorischen
Afferenzen. Beide Arme starteten mit derselben
Gewichtssumme von 29,549 auf 105 motorischen
Eingangssynapsen. Die Zahl der Synapsen blieb in
beiden Armen konstant.

| Modellzeitabschnitt | Ohne Metaplastizität | Mit Metaplastizität |
| --- | ---: | ---: |
| Gemeinsamer Ausgangszustand | 29,549 | 29,549 |
| Beginn des Anschlussblocks | 27,660 | 29,474 |
| Nach 192 Anschlussfenstern | 26,968 | 29,637 |
| Nach 592 Anschlussfenstern | 26,895 | 29,805 |
| Nach 1.192 Anschlussfenstern | 26,866 | 29,807 |

Damit blieb die Gewichtssumme im adaptiven Arm
nahe der Ausgangsgröße, während sie im Kontrollarm
bereits im kurzen Startblock abnahm und im
Anschlussblock weiter sank. Der Vergleich betrifft
die Gewichte aller erfassten motorischen
Afferenzen. Die tatsächliche Übertragung hängt
zusätzlich vom Verlauf der Spike-Eingänge ab.
Da die Arme eigene Desktoptrajektorien erzeugten,
lässt sich aus der Gewichtssumme allein nicht
ableiten, welcher Anteil des Aktivitätsunterschieds
auf die motorischen Gewichte entfällt.
Das Protokoll steht als
`adaptive-long-motor-afferent-mass.json` im Ordner
der Regelvergleiche.

Die nativen Zustandsaufzeichnungen enthalten in
beiden Armen alle 105 Motorneuronen. Über jeden
der sechs 200-Fenster-Abschnitte wurden in
beiden Armen 10.500 homöostatische
Änderungsereignisse gezählt. Die Eigenstromwerte
entwickelten sich unterschiedlich.

| Anschlussfenster | Motorzellen am oberen Limit, Mittel ohne Metaplastizität | Motorzellen am oberen Limit, Mittel mit Metaplastizität | Median Eigenstrom mit Metaplastizität |
| --- | ---: | ---: | ---: |
| 1–200 | 88,06 | 0 | −3,42 |
| 201–400 | 103,96 | 0 | −3,58 |
| 401–600 | 104,54 | 0 | −3,64 |
| 601–800 | 104,70 | 0 | −3,80 |
| 801–1.000 | 104,83 | 0 | −3,95 |
| 1.001–1.200 | 104,81 | 0 | −3,89 |

Die Zahl am Limit bezieht sich auf den Zustand
am Fensterende. Der Median ist der Median der
fensterweisen Mediane über die Motorpopulation.
Die obere Grenze lag bei 0. Im letzten Abschnitt
registrierte der adaptive Arm 9.033 motorische
Spikes bei negativem Eigenstrom. Der Kontrollarm
registrierte 27 Spikes, während fast alle
Motorneuronen bereits an der Obergrenze lagen.
Damit ging die deutlich höhere Motoraktivität in
diesem Versuch nicht mit höherem Eigenstrom
einher. Die Zustandsmessung allein bestimmt
nicht, welche synaptischen Ereignisse die
Aktivität getragen haben.
Die Rohdaten stehen als
`adaptive-long-motor-current-comparison.json`
im Ordner der Regelvergleiche.

Der Vergleich der tatsächlich angekommenen
Synapsensignale ergänzt die Gewichtsmessung.
Im letzten 200-Fenster-Abschnitt empfing die
Motorpopulation 201.161 Signale mit
Metaplastizität und 201.078 ohne. Die mittlere
Amplitude pro Ankunft lag bei 0,247762
beziehungsweise 0,223262. In beiden Armen
erfasste die Messung keine negative Amplitude
auf den Pfaden in die Motorpopulation.

Über alle sechs Abschnitte blieb die Zahl
der Ankünfte je 200 Fenster in beiden Armen
nahe 200.000. Die mittlere Amplitude stieg
im adaptiven Arm von 0,245643 auf 0,247762
und sank im Kontrollarm von 0,225464 auf
0,223262. Der Abstand am Ende betrug rund
11 %. Damit zeigt sich der Unterschied
im übertragenen Signal vor allem in der
Amplitude, während die Zahl der Ankünfte
ähnlich blieb. Die Aggregation über alle
Motorneuronen erfasst weder die zeitliche
Bündelung je Zelle noch den kausalen Anteil
der Amplitude am Aktivitätsunterschied.
Die Rohdaten stehen als
`adaptive-long-motor-traffic-comparison.json`
im Ordner der Regelvergleiche.

Der native Integrationsaudit reproduzierte in
beiden Armen die aufgezeichneten Befehle,
Motorvektoren und Zeitgrenzen bis zum
360. Anschlussfenster. Verglichen wurden die
ersten 40 Fenster und die Fenster 321–360.

| Messgröße | Ohne Metaplastizität, früh | Ohne, später | Mit Metaplastizität, früh | Mit, später |
| --- | ---: | ---: | ---: | ---: |
| Median Abstand aufeinanderfolgender Integrationen je Zielzelle | 5.153 µs | 5.155 µs | 5.152 µs | 5.169 µs |
| Fünftes Perzentil desselben Abstands | 5.011 µs | 5.011 µs | 5.012 µs | 5.012 µs |
| Median Eingangsamplitude außerhalb der Refraktärzeit | 0,2280 | 0,2237 | 0,2451 | 0,2470 |
| Fünftes Perzentil des Schwellenabstands nach Eingang | 0,00168 | 0,00881 | 0,00030 | 0,00039 |
| Motorische Spikes | 1.248 | 26 | 1.816 | 1.788 |

Die Abstände aufeinanderfolgender Integrationen
waren nach Median und unterem Perzentil in beiden
Armen ähnlich. Mit Metaplastizität lagen hingegen
mehr Integrationen unmittelbar an der
Feuerschwelle, und die Spike-Zahl blieb
vergleichbar. Die Messung spricht für einen
Zusammenhang mit erhaltenen Eingangsamplituden.
Sie prüft weder alle Formen zeitlicher Bündelung
noch eine isolierte kausale Gewichtsintervention.
Die Protokolle stehen als
`paired-native-integration-plain.json` und
`paired-native-integration-adaptive.json`
im Ordner der Regelvergleiche.

Eine isolierte Gewichtsintervention tauscht
die Werte der motorischen Afferenzen zwischen
Kopien zweier nativer Checkpoints. Vor der
Intervention werden Lernen, Entwicklung und
Homöostase auf beiden Kopien eingefroren.
Der Test prüft Synapsen-ID, Endpunkte und
Verzögerung. Eine Kontrollkopie schreibt
die eigenen Gewichte erneut und muss mit
dem Zustand vor der Kontrollintervention
replay-äquivalent bleiben. Bereits unterwegs
befindliche Signale behalten ihre Amplitude.

Der erste Test verwendete die Checkpoints
nach den 160 Startfenstern und dieselben
acht Bilder und Aktionskopien aus dem
Kontrollanschluss. Pro Kopie wurden 105
Eingangssynapsen bearbeitet.

| Ausgangszustand | Eigene Gewichte, motorische Spikes | Getauschte Gewichte, motorische Spikes |
| --- | ---: | ---: |
| Ohne Metaplastizität | 282 | 660 |
| Mit Metaplastizität | 351 | 0 |

In dieser Probe beeinflussten die motorischen
Gewichte die Spikes in beiden Zuständen.
Die adaptiven Gewichte steigerten die Aktivität
im Kontrollzustand, während die Kontrollgewichte
die Aktivität im adaptiven Zustand innerhalb
der acht Fenster unterbanden. Die kurze Probe
mit eingefrorenen Regeln und vorgegebenen
Aktionskopien misst keinen langfristigen
Verlauf im geschlossenen Desktop. Ein
weiterer Vergleich ab Anschlussfenster 321
wird durch reproduzierte Zwischencheckpoints
vorbereitet.

Der verlängerte Gewichtstausch wurde aus zwei
reproduzierten Modellzuständen nach 320
Anschlussfenstern durchgeführt. Beide
Rekonstruktionen prüften alle 320 Befehle,
Motorvektoren und Zeitgrenzen gegen ihr
jeweiliges Desktopjournal. Jeder eingefrorene
Modellzustand erhielt anschließend beide
aufgezeichneten Eingabefolgen der Fenster
321–360 einschließlich der jeweiligen
Aktionskopien.

| Gegebene Eingabefolge | Kontrollzustand, eigene Gewichte | Kontrollzustand, adaptive Gewichte | Adaptiver Zustand, eigene Gewichte | Adaptiver Zustand, Kontrollgewichte |
| --- | ---: | ---: | ---: | ---: |
| Kontrolllauf, motorische Spikes | 25 | 3.467 | 1.883 | 1 |
| Adaptiver Lauf, motorische Spikes | 19 | 3.431 | 1.778 | 1 |

Mit adaptiven Gewichten war die Motorik in
allen 40 Fenstern beider Eingabefolgen
aktiv. Beim Austausch der Gewichte im
adaptiven Zustand blieb jeweils nur ein
motorischer Spike. Das Ergebnis bestätigt
den direkten Einfluss der Afferenzgewichte
auch nach dem Aktivitätsrückgang des
Kontrollarms. Die unterschiedliche Höhe
der Spike-Zahlen bei denselben adaptiven
Gewichten zeigt zugleich, dass der
Empfängerzustand die Antwort mitbestimmt.
Die Regeln waren eingefroren und der Gast
lief während dieser Probe nicht. Die Daten
stehen als `motor-swap-320-report.json`
im Ordner der Regelvergleiche.

Der Gewichtsversuch wurde um drei
Interpolationsstufen erweitert. Jede der 105
Afferenzen wurde zwischen ihrem Kontrollwert
und adaptiven Wert interpoliert. Die beiden
Empfängerzustände blieben eingefroren und
erhielten jeweils dieselben zwei
40-Fenster-Eingabefolgen. Die Endpunkte
reproduzierten die Ergebnisse des vollständigen
Tauschs exakt.

| Anteil adaptiver Gewichte | Gewichtssumme | Motorische Spikes im Kontrollzustand | Motorische Spikes im adaptiven Zustand |
| --- | ---: | ---: | ---: |
| 0 % | 26,928 | 19–25 | 1 |
| 25 % | 27,624 | 1.723–1.764 | 1 |
| 50 % | 28,320 | 2.520–2.582 | 1–2 |
| 75 % | 29,016 | 3.040–3.060 | 415–505 |
| 100 % | 29,712 | 3.431–3.467 | 1.778–1.883 |

Die Spannen geben beide aufgezeichneten
Eingabefolgen an. Der Kontrollzustand reagierte
bereits bei 25 % adaptivem Anteil mit deutlich
mehr Spikes. Der adaptive Zustand reagierte
erst bei den getesteten Stufen ab 75 % stark.
Damit hängt die Wirkung derselben
Gewichtseinstellung wesentlich vom
Empfängerzustand ab. Die Stufen lokalisieren
keinen exakten Schwellenwert. Sie eignen sich
auch nicht zur Bestimmung einer optimalen
Gewichtssumme für den laufenden Desktop.
Das Protokoll steht als
`motor-swap-320-interpolation.json` im Ordner
der Regelvergleiche.

Eine weitere eingefrorene Intervention setzte
den negativen Eigenstrom der Motorzellen auf
null. In beiden Gewichtsbedingungen und für
beide Eingabefolgen blieben die sonstigen
Parameter der jeweiligen Kopie erhalten.
Die Änderung betraf 105 Motorneuronen im
adaptiven und zwei im Kontrollzustand.

| Ausgangszustand und Gewichte | Motorische Spikes mit ursprünglichem Eigenstrom | Motorische Spikes nach Rückführung auf null |
| --- | ---: | ---: |
| Adaptiver Zustand, adaptive Gewichte | 1.778–1.883 | 3.386–3.445 |
| Adaptiver Zustand, Kontrollgewichte | 1 | 18–31 |
| Kontrollzustand, adaptive Gewichte | 3.431–3.467 | 3.432–3.468 |
| Kontrollzustand, Kontrollgewichte | 19–25 | 19–27 |

Die Rückführung auf null näherte die Antworten
beider Empfängerzustände mit adaptiven Gewichten
stark an. Mit Kontrollgewichten blieb die
Motoraktivität bei beiden Zuständen gering.
Der negative motorische Eigenstrom dämpfte
damit die starke Antwort auf adaptive Gewichte.
Die Messung verwendet dieselben 40
aufgezeichneten Fenster und eingefrorene
Regeln. Sie bestimmt keine optimale
Eigenstromregelung für die Desktopinteraktion.
Das Protokoll steht als
`motor-swap-320-current-recovery.json` im
Ordner der Regelvergleiche.

Das bisherige Monitor-Zeitlimit von 15 Minuten
lief beim Sichern des ersten adaptiven
Anschlussblocks und des achten Basisblocks
ab. QEMU schrieb beide benannten
Gast-Snapshots anschließend fertig und
meldete beide Gäste im pausierten Zustand.
Die Modellrekonstruktion läuft aus den
vollständig aufgezeichneten Beobachtungen
und den jeweiligen Vorgängercheckpoints.
Die Fortsetzung setzt den Geräte-Audit des
wiederhergestellten Blocks voraus.

Im achten Basisblock blieben alle 2.400
aufgezeichneten Fenster ohne motorischen
Spike. Der Geräte-Audit bestätigte in den
ersten 2.399 Fenstern keine gesendete Aktion.
Die visuelle Population emittierte 9.260.986
Spikes. Bis zur Wiederverknüpfung gilt
1.118,4 Modellsekunden als letzter gemeinsam
verifizierter Stand des Basislaufs.

Der erste adaptive Anschlussblock ist bei
706,4 kumulierten Modellsekunden wiederhergestellt.
Das vollständige Replay prüfte alle 1.200 Fenster.
Der Geräte-Audit bestätigte in jedem Fenster eine
gesendete Aktion. Die sechs Abschnitte mit je
200 Fenstern enthielten 171, 172, 158, 170,
173 und 170 verschiedene Tastenkombinationen.
Der Kontrollarm sendete in den entsprechenden
Abschnitten in 158, 56, 22, 16, 14 und 13
Fenstern Aktionen.

Der zweite adaptive Anschlussblock wurde aus
dem verifizierten Gast- und Modellcheckpoint
gestartet. Sein nativer Header übernimmt
Modellzeit, Aktionskopie und aktive
Metaplastizität. Der vollständige
Geräte- und Verhaltensvergleich des ersten
Blocks steht als
`adaptive-long-paired-complete-1200.json`
im Ordner der Regelvergleiche.

Der achte Basisblock wurde aus seinem
Gast-Snapshot und dem Modellreplay
wiederhergestellt. Alle 2.400 Fenster
reproduzierten die Motorvektoren, Befehle
und Zeitgrenzen. Der Geräte-Audit bestätigte
2.400 Fenster ohne gesendete Aktion. Damit
ist der Basislauf bei 1.238,4 kumulierten
Modellsekunden gesichert und läuft vom
wiederhergestellten Zustand weiter.

Im gepaarten Vergleich der ersten 100
Fenster des zweiten Anschlussblocks
sendete der Arm mit Metaplastizität in
allen 100 Fenstern eine Aktion. Im
Kontrollarm waren es drei. Der adaptive
Arm zeigte 87 verschiedene
Tastenkombinationen und 49 wirksame
Zeigerbewegungen, davon 13
Rückkehrbewegungen. Im Kontrollarm wurde
keine Positionsänderung beobachtet.
Der Vergleich deckt fünf Modellsekunden
nach dem zweiten Checkpoint ab. Der
adaptive Block läuft weiter. Die Rohdaten
stehen als `adaptive-second-paired-prefix-100.json`
im Ordner der Regelvergleiche.

In den ersten 200 Fenstern des zweiten
Anschlussblocks sendete der adaptive Arm
durchgehend Aktionen. Der Kontrollarm
sendete in neun Fenstern. Über die
Checkpoint-Grenze hinweg wiederholte der
adaptive Arm 127 der im ersten Block
beobachteten Tastenkombinationen und
zeigte 37 erstmals beobachtete
Kombinationen. Im Kontrollarm waren acht
Kombinationen wiederkehrend und eine neu.

Unter den 91 wirksamen Zeigerbewegungen
des adaptiven Arms wurden 26
Rückkehrbewegungen gezählt. Eine davon
kehrte zur vorletzten Position aus dem
vorherigen Block zurück und ist nur
bei fortgeführter Zählung sichtbar.
Die Wiederkehr derselben Tastenkombination
misst eine Verhaltensähnlichkeit. Sie
prüft weder den Erhalt einer bestimmten
Assoziation noch deren zielgerichteten
Abruf. Das Protokoll steht als
`adaptive-second-paired-prefix-200.json`
im Ordner der Regelvergleiche.

Im zweiten Anschlussblock blieb die
Gewichtssumme der 105 motorischen
Eingangssynapsen in beiden Armen nahe
am jeweiligen Checkpointwert. Bis
Fenster 192 änderte sie sich mit
Metaplastizität von 29,806 auf 29,774
und ohne von 26,865 auf 26,860.

Die ersten 200 Fenster enthielten
9.000 motorische Spikes im adaptiven
Arm und 18 im Kontrollarm. Der Median
der fensterweisen Eigenstrommediane lag
bei −3,85 beziehungsweise 0. Ohne
Metaplastizität lagen am Fensterende
im Mittel 104,82 von 105 Motorneuronen
am oberen Eigenstromlimit. Mit
Metaplastizität war dort keine Motorzelle.
Der vor dem Neustart beobachtete
Gewichtsunterschied sowie die ungleiche
Eigenstromreserve hielten damit auch
nach dem Neustart an.
Das Protokoll steht als
`adaptive-second-block-weights-current-200.json`
im Ordner der Regelvergleiche.

In den ersten 400 Fenstern des zweiten
Anschlussblocks bestätigte der Geräte-Audit
397 Aktionsfenster mit Metaplastizität und
17 ohne. Im adaptiven Arm kamen 293
unterschiedliche Tastenkombinationen vor.
Davon waren 232 bereits im ersten
Anschlussblock beobachtet worden und 61
dort noch nicht. In 318 der 397
Aktionsfenster verwendete das Modell
eine schon im ersten Block beobachtete
Kombination.

Die effektive Zahl der Kombinationen
blieb zwischen den beiden ersten
200-Fenster-Abschnitten mit 139,86
und 141,12 ähnlich. Gleichzeitig stieg
der Anteil von Rückkehrbewegungen
innerhalb des aktuellen Blocks von
25 unter 91 auf 30 unter 83
Positionswechseln. Die Wiederkehr
bekannter Kombinationen umfasst
damit weiterhin ein breites Repertoire
und geht mit wiederholten Bewegungen
einher. Die Zahlen beziehen sich
auf die ersten 20 Modellsekunden
des laufenden zweiten Blocks.
Das Protokoll steht als
`adaptive-second-paired-prefix-400.json`
im Ordner der Regelvergleiche.

Die Reihenfolge der wirksamen
Zeigerbewegungen wurde gegen einen
Permutationstest geprüft. Pro Abschnitt
wurden dieselben tatsächlich gemessenen
Verschiebungsvektoren 5.000-mal neu
geordnet. Dadurch blieben Richtung und
Länge der Bewegungen im Vergleich erhalten.
Der Test wurde nur im Protokoll gerechnet
und hat keine Aktionen im Gast ausgeführt.

| Metrik im adaptiven Arm | Fenster 1–200 | Fenster 201–400 |
| --- | ---: | ---: |
| Beobachtete Rückkehrbewegungen | 25 | 30 |
| Median bei zufälliger Reihenfolge | 22 | 21 |
| Rückkehrbewegungen in Serien mit mindestens zwei Rückkehrbewegungen | 22 | 22 |
| Median derselben Serienzählung bei zufälliger Reihenfolge | 9 | 9 |
| Längste beobachtete Rückkehrserie | 5 | 8 |

Nur 22 beziehungsweise 24 der 5.000
Permutationsergebnisse enthielten
mindestens so viele Rückkehrbewegungen
in Serien wie beobachtet. Damit ist vor
allem deren zeitliche Häufung gegenüber
diesem Vergleich auffällig. Das
Permutationsmodell erhält weder
Cursorgrenzen noch wechselnde Bildinhalte
oder Entscheidungen zwischen den
Bewegungen. Es ist eine Referenz für
die Reihenfolge und kein Ersatz für
einen Zufallsagenten im Desktop.
Die Rohdaten stehen als
`adaptive-second-motion-order-comparison.json`
im Ordner der Regelvergleiche.

In den Fenstern 401–600 des zweiten
Anschlussblocks blieb der adaptive Arm
in allen 200 Fenstern handlungsaktiv.
Der Kontrollarm sendete in sieben
Fenstern Aktionen. Mit Metaplastizität
stieg die Zahl unterschiedlicher
Kombinationen von 165 auf 174 und
die Zahl wirksamer Zeigerbewegungen
von 83 auf 90.

Zugleich sank die Zahl der
Rückkehrbewegungen von 30 auf 21.
In Serien mit mindestens zwei
Rückkehrbewegungen lagen acht
Bewegungen, zuvor 22. Die längste
Serie fiel von acht auf zwei
Rückkehrbewegungen. Die zeitweilig
längeren Schleifen setzten sich in
diesem 200-Fenster-Abschnitt also
nicht fort. Die Motoraktivität blieb
vergleichbar. Der Vergleich stammt
weiterhin aus einem Modellstart.
Das Protokoll steht als
`adaptive-second-paired-prefix-600.json`
im Ordner der Regelvergleiche.

Der reproduzierbare Permutationsaudit bestätigte
die ersten beiden Auswertungsabschnitte. Im
dritten Abschnitt lagen acht beobachtete
Rückkehrbewegungen in Serien. Der Median der
5.000 umgeordneten Folgen lag bei neun.
Die zuvor beobachtete Häufung von Serien
war damit im dritten Abschnitt gegenüber
dieser Referenz nicht mehr sichtbar.
Das Protokoll steht als
`adaptive-second-motion-order-reproduced.json`
im Ordner der Regelvergleiche.

Nach 40 Modellsekunden im zweiten
Anschlussblock lagen 797 von 800
Aktionsfenstern mit Metaplastizität
und 27 ohne vor. Im vierten
200-Fenster-Abschnitt sendete der
adaptive Arm in jedem Fenster eine
Aktion und nutzte 173 unterschiedliche
Kombinationen. Davon waren 133 aus
dem vorherigen Block bekannt und
40 dort noch nicht beobachtet.

In der isolierten Bewegungsfolge
dieses Abschnitts lagen 15
Rückkehrbewegungen in Serien. Der
Median der neu geordneten
Verschiebungsfolgen lag bei 11 und
das 95. Perzentil bei 19. Die
längste beobachtete Serie umfasste
drei Rückkehrbewegungen. Die
auffällig langen Serien der frühen
Abschnitte wiederholten sich damit
hier nicht im selben Maß.
Das Protokoll steht als
`adaptive-second-paired-prefix-800.json`
im Ordner der Regelvergleiche.

Für eine Prüfung an einem zweiten
Ausgangsnetz wurde ein gepaarter
Replay mit Seed 55 gestartet.
Beide Arme verwenden den früher
gesicherten 256-Fenster-Checkpoint
mit visueller Adaption und
Richtungsregulation. Sie erhalten
dieselben aufgezeichneten Mousepad-
Bilder und Aktionskopien wie zuvor.
Die andere Vorgeschichte und
Regelkonfiguration gegenüber Seed 54
begrenzen die direkte Zuordnung
eines Unterschieds zum Seed.

Nach 50 Modellsekunden im zweiten
Anschlussblock bestätigte der Geräte-Audit
997 von 1.000 Aktionsfenstern mit
Metaplastizität und 30 ohne. Im jüngsten
Abschnitt sendete der adaptive Arm in allen
200 Fenstern Aktionen und registrierte
8.978 motorische Spikes. Der Kontrollarm
sendete in drei Fenstern und registrierte
acht motorische Spikes. Im adaptiven Arm
führten 21 von 98 Zeigerbewegungen zur
vorletzten Position zurück. Der Vergleich
steht als `adaptive-second-paired-prefix-1000.json`
im Ordner der Regelvergleiche.

Ergänzend zum Replay aus dem früher
gesicherten Seed-55-Checkpoint laufen
zwei Vergleiche mit neu initialisierten
Netzen. Seed 54 und Seed 55 erhalten
dieselbe Modellkonfiguration und je
160 vorgegebene Startbeobachtungen mit
den dazugehörigen Aktionskopien. Von
jedem so erzeugten Checkpoint laufen
beide Regelarme über dieselben 400
Anschlussbeobachtungen. Damit lässt
sich der Seed-Vergleich unter einer
gemeinsamen kurzen Vorgeschichte prüfen.
Er bildet den wesentlich längeren
Desktopvorlauf des ursprünglichen
Seed-54-Checkpoints nicht nach.

Der gepaarte Replay aus dem früheren
Seed-55-Checkpoint ist abgeschlossen.
Beide Arme blieben in allen 560
Fenstern motorisch aktiv. In den
ersten 160 Fenstern stieg die Summe
der Motorvektorwerte mit
Metaplastizität von 57.379 auf 58.988.
In den folgenden 400 Fenstern stieg
sie von 131.720 auf 152.668, also
um 15,9 %.

Der zweite Checkpoint zeigt damit
unter denselben vorgegebenen
Beobachtungen einen quantitativen
Aktivitätsunterschied. Das
Verstummen des Kontrollarms aus
dem Lauf mit Seed 54 trat hier
schon ohne Metaplastizität nicht auf.
Der Ausgangscheckpoint war jünger und
hatte zusätzliche Richtungsregulation.
Diese Probe prüft daher die
Übertragbarkeit auf einen anderen
vorhandenen Zustand. Der separat
gestartete Vergleich mit identischer
Vorgeschichte und Konfiguration
prüft den Unterschied zwischen
den Seeds unter engeren Kontrollen.
Die Berichte stehen als
`seed55-replay-plain.json` und
`seed55-replay-adaptive.json`
im Ordner der Regelvergleiche.

Die zweite adaptive Modellminute
ist vollständig aufgezeichnet. Im
geprüften Präfix von 1.199 Fenstern
wurden 1.196 Aktionsfenster mit
Metaplastizität und 33 ohne
Metaplastizität bestätigt.

| Metrik im zweiten Block, Fenster 1–1.199 | Ohne Metaplastizität | Mit Metaplastizität |
| --- | ---: | ---: |
| Motorische Spikes | 75 | 54.042 |
| Verschiedene Tastenkombinationen | 28 | 596 |
| Wirksame Zeigerbewegungen | 3 | 569 |
| Rückkehr zur vorherigen Zeigerposition | 2 | 161 |

Im adaptiven Arm führten 28,3 %
der wirksamen Bewegungen zur
vorherigen Position zurück. Der
entsprechende Anteil des
Kontrollarms beruht auf nur drei
Bewegungen. Das Ergebnis belegt
anhaltende Motoraktivität in diesem
Modellstart. Der Gast- und
Modellcheckpoint wurde noch
geschrieben. Der vollständige
Geräte-Audit dieses Checkpoints
ist Voraussetzung für die bereits
vorbereitete Fortsetzung um acht
weitere Ein-Minuten-Blöcke. Nach
Zeiterfassung ab Zuschalten der
Metaplastizität würden damit
insgesamt zehn Modellminuten und
acht Modellsekunden erreicht.
Der Präfixvergleich steht als
`adaptive-second-paired-prefix-1199.json`
im Ordner der Regelvergleiche.

Der Vergleich mit gleicher kurzer
Vorgeschichte ist abgeschlossen.
Die Netze mit Seed 54 und Seed 55
verwendeten dieselbe Konfiguration,
denselben Observer und dieselben
160 Startbeobachtungen vor dem
Einschalten motorischer Homöostase.
Je Seed starteten beide Lernarme
aus demselben gespeicherten
Modellstand. Beide Lernarme waren
bei beiden Seeds in allen 400
Anschlussfenstern motorisch aktiv.

| Seed | Summe der Motorvektorwerte ohne Metaplastizität | Mit Metaplastizität | Änderung |
| --- | ---: | ---: | ---: |
| 54 | 138.159 | 149.060 | +7,89 % |
| 55 | 140.822 | 154.252 | +9,54 % |

Auch das neu initialisierte Netz mit
Seed 54 zeigte in dieser kurzen
Vorgeschichte keinen Ausfall der
Motorik. Der Unterschied zum älteren
Seed-54-Desktopcheckpoint lässt
sich somit nicht allein durch den
Seed erklären. Beide Seeds erhalten
in einem weiteren Vergleich 1.200
zusätzliche Beobachtungsfenster mit
derselben Ausgangsregel vor dem
gepaarten Eingriff. Das prüft längere
gemeinsame Vorgeschichte in einer
weiterhin kontrollierten Replay-
Bedingung. Die bisherigen Berichte
stehen als `matched-seed-54-report.json`
und `matched-seed-55-report.json`
im Ordner der Regelvergleiche.

Die nativen Beobachtungen der
zweiten adaptiven Modellminute
zeigen eine langsam sinkende
motorische Gewichtssumme bei
weiterhin ähnlicher Spike-Zahl.
In den ersten und letzten 200
Fenstern lagen folgende Werte vor.

| Messgröße mit Metaplastizität | Fenster 1–200 | Fenster 1.001–1.200 |
| --- | ---: | ---: |
| Gewichtssumme am letzten Strukturmesspunkt | 29,774 | 29,517 |
| Mittlere Amplitude ankommender Signale | 0,247533 | 0,245488 |
| Median des Eigenstroms | −3,85 | −3,31 |
| Motorische Spikes | 9.000 | 9.074 |

Der Eigenstrom wurde während
sinkender Eingangsamplituden
weniger negativ. Alle 105
Motorneuronen blieben an den
beobachteten Fensterenden unter
ihrem oberen Eigenstromlimit von
null. Im Kontrollarm lagen im
letzten Abschnitt im Mittel 104,97
Zellen am Limit und es wurden sechs
motorische Spikes aufgezeichnet.
Der gemeinsame Verlauf ist mit
einer Kompensation durch die
Homöostase vereinbar. Eine
gezielte Abschaltung der
Homöostase im laufenden Gast
wurde für diesen Abschnitt
nicht durchgeführt.
Die Daten stehen als
`adaptive-second-motor-current-weight-traffic-1200.json`
im Ordner der Regelvergleiche.

Der native Homöostase-Eingriff nutzt
zwei Kopien desselben adaptiven
Checkpoints. In einer Kopie wird nur
die motorische Homöostase
abgeschaltet. Lokale STDP,
Metaplastizität und der bereits
erreichte Eigenstromzustand bleiben
erhalten. Beide Kopien erhalten
dieselben aufgezeichneten Bilder
und Aktionskopien. Die Topologie
bleibt fest.

Der Kurztest mit acht Fenstern
reproduzierte im unveränderten Arm
alle Motorvektoren, Befehle und
Modellzeitgrenzen des Gastjournals.
Bei abgeschalteter Homöostase
blieb der Eigenstrom der Motorzellen
konstant und synaptische
Gewichtsänderungen wurden weiterhin
registriert. Der vollständige
Replay über 400 Fenster des zweiten
Anschlussblocks läuft. Das Beispiel
liegt unter
`research/examples/motor_homeostasis_ablation.rs`.

Der vollständige Homöostase-
Abschaltversuch reproduzierte
im unveränderten Arm alle 400
Motorvektoren, Befehle und
Modellzeitgrenzen des zweiten
adaptiven Anschlussblocks.

| Fenster | Motorische Spikes mit Homöostase | Ohne Homöostase |
| --- | ---: | ---: |
| 1–100 | 4.499 | 4.294 |
| 101–200 | 4.501 | 4.277 |
| 201–300 | 4.526 | 4.167 |
| 301–400 | 4.532 | 4.016 |

Beide Arme blieben in allen
400 Fenstern motorisch aktiv
und lernten synaptisch weiter.
Ohne Homöostase blieb der
Eigenstrommedian konstant bei
−3,887. Im Vergleichsarm lag
er im letzten Abschnitt bei
−3,687. Das Abschalten senkte
die Spike-Zahl im letzten
Abschnitt gegenüber dem
Vergleichsarm um 11,4 %.
Damit trug die Homöostase
in diesem Replay zum Erhalt
der Spike-Rate bei. Die
motorische Aktivität blieb
auch bei ausgeschalteter
Regel über den untersuchten
Zeitraum vorhanden. Die
identische visuelle Eingabe
und die aufgezeichneten
Aktionskopien erlauben keine
Aussage über den Verlauf
eines geschlossenen
Desktopversuchs ohne die
Regel. Die Daten stehen als
`adaptive-second-homeostasis-ablation-400.json`
im Ordner der Regelvergleiche.

Der Vergleich mit längerer gemeinsamer
Vorgeschichte ist abgeschlossen. Beide
Netze erhielten insgesamt 1.360
Startbeobachtungen unter derselben
Ausgangsregel. Pro Seed starteten beide
Lernarme aus demselben gespeicherten
Modellstand und erhielten dieselben
400 Prüfbeobachtungen.

| Seed | Summe der Motorvektorwerte ohne Metaplastizität | Mit Metaplastizität | Änderung |
| --- | ---: | ---: | ---: |
| 54 | 101.081 | 112.877 | +11,67 % |
| 55 | 104.781 | 115.068 | +9,82 % |

Alle vier Arme blieben in allen 400
Fenstern motorisch aktiv. In den
Kontrollarmen sank die Summe vom
ersten zum letzten 100-Fenster-
Abschnitt. Mit Metaplastizität blieb
sie über die Abschnitte nahe am
Startwert oder stieg leicht. Der
qualitative Einbruch des älteren
Desktop-Kontrollarms ließ sich auch
nach dieser längeren Replay-
Vorgeschichte nicht reproduzieren.
Damit ist der quantitative Effekt
auf die Motorstärke für zwei Seeds
unter dieser konkreten Replay-
Bedingung beobachtet. Ein
allgemeiner Schutz vor motorischem
Verstummen in geschlossenen
Desktopläufen ist daraus nicht
abzuleiten.
Die Berichte stehen als
`matched-seed-54-aged-report.json`
und `matched-seed-55-aged-report.json`
im Ordner der Regelvergleiche.

Der zweite adaptive Anschlussblock
ist bei 766,4 kumulierten
Modellsekunden gesichert. Der
vollständige Geräte-Audit bestätigte
1.197 gesendete Aktionsfenster von
1.200 gegenüber 33 im gepaarten
Kontrollblock. In den beiden langen
adaptiven Blöcken zusammen wurden
damit in 2.397 von 2.400 Fenstern
Aktionen gesendet. Im Kontrollarm
waren es 312 von 2.400.
Der native Checkpoint des zweiten
Blocks wurde vor der Fortsetzung
geprüft. Der Lauf über acht weitere
Ein-Minuten-Blöcke ist gestartet.
Die vollständige Auswertung steht
als `adaptive-second-paired-complete-1200.json`
im Ordner der Regelvergleiche.

Der laufende Homöostasevergleich
wurde zudem am früheren Checkpoint
nach den 160 Startfenstern
angesetzt. Jeweils dieselben
400 Eingaben werden innerhalb
eines Paars mit aktiver und
ausgeschalteter Homöostase geprüft.
Die Eingabefolge stammt einmal
aus dem adaptiven und einmal aus
dem Kontrollarm. Dies prüft, ob
die Wirkung des Abschaltens
bereits vor Ablauf der ersten
Modellminute sichtbar ist.

Der erste Block der verlängerten
Kampagne setzt am Checkpoint bei
766,4 kumulierten Modellsekunden
fort. Der Geräte-Audit bestätigte
bis Modellsekunde 771,4 alle 100
geprüften Fenster mit gesendeter
Aktion. In diesem Abschnitt wurden
4.440 motorische Spikes, 40
wirksame und sechs blockierte
Zeigerbewegungen registriert.
Die vollständige Sicherung dieses
Blocks steht noch aus. Das Protokoll
steht als `first-100-audit.json` im
Ordner `adaptive-ten-minute-campaign`.

Die frühere Homöostase-Abschaltung
nach den 160 Startfenstern ergab
unter beiden Eingabefolgen eine
höhere Motoraktivität. Bei
laufender Homöostase wurde der
Eigenstrom negativer. Nach
Abschalten blieb sein Median
bei −3,215. Alle vier Arme
blieben über 400 Fenster
motorisch aktiv.

| Eingabefolge | Letzte 100 Fenster mit Homöostase | Ohne Homöostase |
| --- | ---: | ---: |
| Adaptiver Desktoparm | 4.508 Spikes | 5.200 Spikes |
| Kontroll-Desktoparm | 4.471 Spikes | 5.408 Spikes |

Der unveränderte Arm mit der
adaptiven Eingabefolge
reproduzierte alle 400 Fenster
exakt. Der frühere Eingriff hatte
damit die umgekehrte Wirkung
auf die Spike-Zahl wie das
Abschalten nach der ersten
Modellminute. Die später
aufgezeichnete adaptive
Eingabefolge allein erklärt
den Richtungswechsel nicht:
Die frühe Abschaltung erhöhte
die Aktivität unter beiden
Eingabefolgen. Ein Vergleich
derselben Eingaben an beiden
Ausgangscheckpointzeiten
steht noch aus.
Die Rohdaten stehen als
`adaptive-first-homeostasis-ablation-400.json`
im Ordner der Regelvergleiche.

Der erste fortgesetzte Basisblock
nach der Wiederherstellung ist
bei 1.358,4 kumulierten
Modellsekunden gesichert. Der
Geräte-Audit bestätigte alle
2.400 Fenster ohne gesendete
Aktion. Die Fortsetzung läuft.

Die ersten 400 Fenster der verlängerten
Kampagne enthalten 399 Aktionsfenster,
162 wirksame Zeigerbewegungen und 24
blockierte Bewegungen. Die beiden
200-Fenster-Abschnitte zeigten 174
beziehungsweise 163 verschiedene
Tastenkombinationen. Davon traten
zehn beziehungsweise acht im bisher
aufgezeichneten Anschlussverlauf
erstmals auf. In beiden Abschnitten
wurden 25 Rückkehrbewegungen gezählt.
Die Neuheitszählung beginnt am ersten
langen Anschlussblock und bleibt über
die Modellcheckpoint-Grenzen erhalten.
Die Rohdaten stehen als
`adaptive-extended-prefix-400.json`
im Ordner der Regelvergleiche.

Der Homöostase-Abschaltversuch wurde
außerdem als gekreuzter Vergleich
gestartet. Der frühe Modellzustand
erhält dieselbe Eingabefolge wie
zuvor der spätere Zustand. Umgekehrt
erhält der spätere Zustand die
Eingabefolge des frühen adaptiven
Blocks. Dadurch wird der Einfluss
des Ausgangszustands vom Einfluss
der beiden konkret aufgezeichneten
Eingabefolgen getrennt.

Im ersten gekreuzten Replay blieb die
positive Wirkung am späteren Zustand
bei 706,4 Modellsekunden erhalten.
Mit den Eingaben des früheren Blocks
zählten die letzten 100 Fenster 4.396
Motorspikes mit und 3.780 ohne
Homöostase. Mit der eigenen Eingabefolge
waren es 4.532 und 4.016. In allen
Varianten blieben die 100 Fenster
motorisch aktiv. Lokales Lernen und
Metaplastizität liefen bei fester
Topologie weiter. Die Aufzeichnung
spielte auch die von ihr aufgezeichnete
motorische Rückmeldung ein. Diese
feste Rückmeldung ermöglicht einen
Vergleich der Zustandsdynamik unter
gleicher Eingabe. Verhalten mit
geschlossener Rückkopplung erfordert
einen eigenen Desktopvergleich.

Der Gegenlauf mit dem frühen
Checkpoint bei 646,4 Modellsekunden
und der späteren Eingabefolge ist
abgeschlossen. Beide gekreuzten
Bedingungen bestätigen für diese
Aufzeichnungen dieselbe Richtung
wie die jeweiligen Originalreplays.

| Checkpoint | Eingabefolge | Motorspikes mit Homöostase | Motorspikes ohne Homöostase |
| --- | --- | ---: | ---: |
| 646,4 s | früh | 4.508 | 5.200 |
| 646,4 s | spät | 4.551 | 5.380 |
| 706,4 s | früh | 4.396 | 3.780 |
| 706,4 s | spät | 4.532 | 4.016 |

Die Tabelle zählt die letzten 100
von jeweils 400 Fenstern. Ausgehend
vom frühen Checkpoint senkte die
Regelung den Motorstrom unter beiden
Eingabefolgen. Ausgehend vom späteren
Checkpoint erhöhte sie ihn. Der
Wechsel der Eingabefolge allein
kehrt die Wirkung in diesem
Versuch nicht um. Die vier
Bedingungen stammen aus einem
Entwicklungsverlauf. Die
Assoziationsleistung und der
Einfluss einzelner Komponenten
des Ausgangszustands bleiben offen.

Der Wiederholungslauf verwendete
wegen des vollen temporären
Dateisystems ein Arbeitsverzeichnis
auf der SSD. Seine Zusammenfassung
liegt unter
`adaptive-homeostasis-crossed-early.json`
im Ordner der Regelvergleiche.

Die gekreuzten Bedingungen lassen sich aus
versiegelten Eingabejournalen und nativen
Checkpoints erneut ausführen. Aus `research/`
mit dem zur Kampagne passenden Observer-Binary
und der zugehörigen Rust-Ablation:

```bash
NERVA_OBSERVER_BINARY="$observer" python3 -m observatory.homeostasis_replay \
  "$checkpoint" "$recording" "$ablation" "$report" --windows 400
```

Der Bericht enthält die Prüfsummen von
Checkpoint, Eingabejournal und Ablationsbinary
sowie die Ergebnisse in Abschnitten von 100
Fenstern. Standardmäßig werden die Frames neben
dem Bericht entpackt. Mit `--scratch` kann ein
anderer Datenträger angegeben werden.

Der erste Block der verlängerten Kampagne
hat das Beobachtungsfenster von 766,4 bis
826,4 Modellsekunden aufgezeichnet. Das
vollständige Journal enthält 1.199
Aktionsfenster von 1.200, 281 Klicks und
484 Positionswechsel. Darunter sind 144
Rückkehrbewegungen gemäß der Definition
in `observatory.exploration`. In den
sechs Abschnitten von 200 Fenstern
traten insgesamt 43 Tastenkombinationen
zum ersten Mal in der bisherigen
Anschlussserie auf. Die Aufteilung und
der Journalhash stehen in
`adaptive-extended-first-block-exploration.json`.
Die Auswertung beschreibt das Verhalten
im aufgezeichneten Block. Die
Checkpoint-Prüfung lief zum Zeitpunkt
dieser Auswertung noch.

Der Treiber hat den vollständigen
gekreuzten Lauf vom frühen Checkpoint
über 400 Fenster reproduziert. Die Zahl
der Motorspikes und die Zahl motorisch
aktiver Fenster stimmen in allen acht
Abschnitten exakt mit dem früheren Lauf
überein. Der mittlere Motorstrom am Ende
jedes Abschnitts stimmt innerhalb einer
relativen Toleranz von (10^{-7}) überein.
Der Bericht
`adaptive-homeostasis-crossed-early-reproduced.json`
verknüpft das Ergebnis mit den
Prüfsummen des nativen Checkpoints,
des versiegelten Eingabejournals und
des Ablationsbinaries. Beide Läufe
verwenden dieselbe Aufzeichnung und
denselben Modellzustand.

Der zweite Block der fortgesetzten
Basiskampagne hat den Abschnitt von
1.358,4 bis 1.478,4 Modellsekunden
vollständig aufgezeichnet. Alle
2.400 Fenster stimmen mit der
parallelen Kontrollinstanz überein.
Der Block enthält weder Motorspikes
noch gesendete Tasten und das
Gerätejournal enthält keine
neuronalen Zeigerbewegungen.
Der Vorschauvergleich mit dem
adaptiven Block stellt zwei
verschiedene Entwicklungsverläufe
gegenüber. Der Beitrag einzelner
Lernregeln lässt sich aus dieser
Gegenüberstellung nicht bestimmen.
Die Versiegelung des Basisblocks
stand bei der Auswertung noch aus.

Der adaptive Checkpoint bei 826,4
Modellsekunden ist versiegelt.
Der Geräte-Audit bestätigte alle
1.200 Fenster gegen die parallele
Kontrollinstanz. Er bestätigte
außerdem 1.199 Aktionsfenster,
484 Positionswechsel und 96
blockierte Bewegungen. Die
Kampagne hat den Folgeblock
aus diesem Checkpoint gestartet.

Die Wiederholung des gekreuzten
400-Fenster-Laufs vom späteren Checkpoint
bestätigte die Motorspikes und die Zahl
aktiver Fenster in allen acht Abschnitten
exakt. Ohne Homöostase entspricht der
früher protokollierte Stromwert
−3,886842 dem Median am Abschnittsende.
Der Mittelwert derselben Motorzellen
beträgt −3,906730. Mit Homöostase weichen
die früher ausgegebenen Werte sowohl
vom Mittelwert als auch vom Median am
Abschnittsende ab. Die frühere Aggregation
ist dafür nicht eindeutig rekonstruierbar.
Die Aussagen zur Motoraktivität beruhen
auf den übereinstimmenden Zählungen.
Der Bericht
`adaptive-homeostasis-crossed-late-current-statistics.json`
weist beide Stromkennzahlen explizit aus.

Im zweiten verlängerten adaptiven
Block bestätigte der Geräte-Audit
die ersten 400 Fenster vollständig
gegen die parallele Kontrollinstanz.
Alle 400 Fenster enthielten eine
Aktion. Es gab 181 Positionswechsel,
103 Klicks und 18 blockierte Bewegungen.

Eine Permutationsreferenz mit 5.000
Mischungen pro 200-Fenster-Abschnitt
hielt die beobachteten Verschiebungen
fest und änderte ihre Reihenfolge.
Die Zahl unmittelbarer Rückkehrbewegungen
lag in beiden Abschnitten innerhalb
des 5.–95. Perzentils der Referenz.
Im zweiten Abschnitt lagen dagegen
19 Rückkehrbewegungen in Serien aus
mindestens zwei aufeinanderfolgenden
Rückkehren. Die Referenz erreichte
diesen Wert in 165 von 5.000 Mischungen.
Diese deskriptive Prüfung zeigt, dass
Rückkehrserien trotz anhaltender
Motoraktivität wieder auftreten können.
Der Bericht steht als
`adaptive-extended-second-block-motion-400.json`
im Ordner der Regelvergleiche.

Die Basiskampagne hat den zweiten Block
bei 1.478,4 Modellsekunden versiegelt.
Der Geräte-Audit bestätigte alle 2.400
Fenster gegen die parallele Kontrollinstanz
und keine motorische Ausgabe. Über beide
versiegelten Anschlussblöcke lag der Median
der gesamten Spikezahl bei 6.057 bzw. 6.060
pro Fenster. Die Motorvektoren blieben
in beiden Blöcken durchgehend null.
Damit lässt sich der beobachtete
Motorausfall von einem Verstummen
des gesamten Netzes unterscheiden.
Der dritte Basisblock wurde aus dem
geprüften Checkpoint gestartet.

Am Basischeckpoint bei 1.478,4
Modellsekunden wurde die eingefrorene
Motorstromprobe mit demselben Dialogbild
und schwarzen Kontrollbild wiederholt.
Jeder Arm lief 72 Fenster pro Bild.
Die Motorgewichte blieben erhalten.
Die unmittelbare Stromprobe verschob
den negativen intrinsischen Strom der
105 Motorzellen anteilig in Richtung null.

| Intervention | Aktive Dialogfenster | Motorspikes beim Dialog |
| --- | ---: | ---: |
| Unverändert | 0 | 0 |
| Scheineingriff | 0 | 0 |
| Strom zu 12,5 % in Richtung null | 1 | 1 |
| Strom zu 50 % in Richtung null | 60 | 403 |
| Motorische Homöostase, Sollwert 35 | 61 | 1.853 |
| Motorische Homöostase, Sollwert 50 | 0 | 0 |

Beim schwarzen Bild blieben sämtliche
Arme ohne Motoraktivität. Die Probe
zeigt, dass sich die Motorantwort auch
aus diesem späten Checkpoint bei
erhaltenen Gewichten wieder auslösen
lässt. Die Bilder wurden gehalten und
die ausgegebenen Aktionen nicht im Gast
ausgeführt. Die Anfrage, Einzelantworten
und Zusammenfassung liegen im Ordner
der Regelvergleiche unter
`baseline-1478-motor-recovery-*`.

Eine weitere Replayprobe verwendete
denselben Basischeckpoint bei 1.478,4
Modellsekunden und die ersten 120
Beobachtungen des zuvor versiegelten
adaptiven Blocks. Diese Folge enthält
82 unterschiedliche Desktopbilder.
Alle Arme erhielten dieselben Bilder
ohne ausgeführte Aktionskopien. Die
beiden Homöostase-Arme verwendeten
die Motorregel bei eingefrorenen
Gewichten. Der unveränderte Basisarm
behielt seine reguläre lokale Lernregel.

| Variante | Aktive Fenster | Motorspikes |
| --- | ---: | ---: |
| Unveränderter Basisarm | 31 | 42 |
| Motorische Homöostase, Sollwert 35 | 118 | 5.131 |
| Motorische Homöostase, Sollwert 50 | 36 | 52 |

Während der tatsächliche Basisblock in
seinen ersten 120 Fenstern stumm blieb,
löste die andere Bildfolge im Basis-Replay
bereits einzelne Antworten aus.
Der Vergleich von Sollwert 35 mit 50
hält die eingefrorenen Gewichte und die
Bildfolge konstant. Der Basisvergleich
ändert zusätzlich den Lernmodus.
Die Probe misst Antworten auf wechselnde
Bilder ohne Rückkopplung durch den Gast.
Der Bericht mit den Bildhashes und
Einzelausgaben liegt als
`baseline-1478-changing-desktop-replay.json`
im Ordner der Regelvergleiche.

Der adaptive Folgeblock blieb bis
Fenster 600 durchgehend handlungsaktiv.
Die Rückkehrserien im dritten Abschnitt
lagen wieder innerhalb der dortigen
Permutationsreferenz.

Die Ablation wurde mit zwei eingefrorenen
Kopien desselben Basischeckpoints
wiederholt. Beide Kopien sahen dieselben
120 wechselnden Desktopbilder ohne
Aktionskopien. Nur in einer Kopie war
die motorische Homöostase mit Sollwert 35
aktiv. Die Rust-Probe verwarf jeden
Lauf mit einer Gewichts- oder
Topologieänderung.

| Motorische Homöostase | Fenster mit Motorspikes | Motorspikes | Mittlerer Motorstrom am Ende |
| --- | ---: | ---: | ---: |
| Aus | 36 / 120 | 47 | −5,079526 |
| An, Sollwert 35 | 119 / 120 | 5.131 | −3,387512 |

Die gezählten Fenster enthalten
Motorspikes und können unterhalb der
Schwelle für eine Taste liegen.
Der Bericht liegt als
`baseline-1478-changing-desktop-frozen-ablation.json`
im Ordner der Regelvergleiche. Der
Replay-Treiber verwendet dafür
`--windows 120 --source-observer "$observer" --frozen-input-rate 35 --without-feedback`.
Die Probe isoliert den Effekt der
Motorregel auf diese Bildfolge bei
konstanten Gewichten.

Der wiederholte eingefrorene Vergleich
zählte zusätzlich ausgegebene Tasten.
Mit Homöostase überschritt die
Motorauslese in 118 von 120 Fenstern
die Ausgabeschwelle, ohne in 36.
Das Fenster mit Motorspikes ohne
Tastenausgabe im Homöostase-Arm
erklärt den Unterschied zwischen
119 motorisch aktiven Fenstern und
118 Tastenausgaben. Die Ausgabe
wurde im Replay berechnet und
nicht im Gast ausgeführt.
Der Bericht steht als
`baseline-1478-changing-desktop-frozen-ablation-keys.json`
im Ordner der Regelvergleiche.

Der Geräte-Audit der ersten 1.000
Fenster der laufenden Blöcke
bestätigte 999 Aktionsfenster und
470 Positionswechsel im adaptiven
Arm. Im Basisarm blieb die
Ausgabe in allen 1.000 Fenstern
leer. Beide Abschnitte stimmten
vollständig mit ihren jeweiligen
parallelen Kontrollinstanzen überein.

Der zweite verlängerte adaptive Block
erreichte 886,4 Modellsekunden. Er
ist der erste Langzeitblock dieser
Kampagne, bei dem der native
Checkpoint vor dem QEMU-Snapshot
gesichert wurde. Das während der
Snapshot-Speicherung als ausstehend
markierte Manifest enthält die
Prüfsummen für das native Modell
und alle 1.200 Beobachtungen.
Beide Prüfsummen wurden gegen die
Dateien geprüft.

Der Geräte-Audit bestätigte vor der
Versiegelung 1.198 Aktionsfenster
und 575 Positionswechsel in den
ersten 1.199 Fenstern. Alle diese
Fenster stimmten mit der parallelen
Kontrollinstanz überein. Das letzte
Fenster kommt mit der Prüfung des
versiegelten Blocks hinzu.

Die Reihenfolgeanalyse kann nun
versiegelte Journale einschließlich
des letzten Fensters auswerten.
Ohne `--through` verwendet
`observatory.motion_order` den
vollständigen Geräte-Audit. Bei
einem laufenden Journal benötigt
ein Präfix weiterhin die folgende
Beobachtung als Ereignisgrenze.

Die Probe am ersten versiegelten
adaptiven Verlängerungsblock erfasste
alle 1.200 Fenster und dieselben
484 Positionswechsel wie der Audit.
Sie zählte 143 unmittelbare
Rückkehrbewegungen innerhalb der
sechs getrennt ausgewerteten
Abschnitte. Der durchgehende Zähler
der Exploration erfasst zusätzlich
eine Rückkehr am Abschnittsübergang.
Im zweiten, noch nicht versiegelten
Block blieb der erhöhte Serienwert
ein lokales Ereignis. In vier der
ersten fünf vollständigen Abschnitte
lagen die Serien innerhalb der
jeweiligen Permutationsreferenz.

Der versiegelte adaptive Checkpoint
bei 826,4 Modellsekunden erhielt im
gekreuzten Replay dieselben 400 frühen
Desktopbeobachtungen und Aktionskopien
wie der zuvor geprüfte Zustand bei
706,4 Modellsekunden. In beiden Armen
blieben lokale Plastizität und
Metaplastizität aktiv und die Topologie
fixiert. Nur die motorische Homöostase
wurde im Vergleichsarm ausgeschaltet.

| Abschnitt | Motorspikes mit Homöostase | Ohne Homöostase |
| --- | ---: | ---: |
| 1–100 | 4.540 | 4.600 |
| 101–200 | 4.463 | 4.410 |
| 201–300 | 4.472 | 4.138 |
| 301–400 | 4.471 | 3.928 |

Beide Arme gaben in allen 400 Fenstern
Tasten aus. Wie am Checkpoint bei
706,4 Sekunden stieg die Motoraktivität
im letzten Abschnitt mit Homöostase.
Im ersten Abschnitt war die Richtung
umgekehrt. Der Vergleich betrifft
damit auch die Dauer des Eingriffs.
Die Befehle wurden im Gast nicht
ausgeführt. Der vollständige Bericht
liegt als `adaptive-826-crossed-homeostasis.json`
im Ordner der Regelvergleiche.

Der dritte Basisblock endete bei
1.598,4 Modellsekunden. Sein Journal
enthält 2.400 Fenster ohne Motorspikes
und ohne gesendete Tasten. Jedes
Fenster stimmt mit der parallelen
Kontrollinstanz überein. Über die
drei Anschlussblöcke sind damit
360 Modellsekunden ohne motorische
Ausgabe aufgezeichnet.

Der Median der Gesamtaktivität blieb
bei 6.057, 6.060 und 6.059 Spikes pro
Fenster. In allen drei Blöcken waren
im Median 2.523 Zellen pro Fenster
aktiv. Die Zahl der protokollierten
Verstärkungs- und Abschwächungsereignisse
lag im dritten Block im Median bei
58.697 und 27.752 pro Fenster.
Die frühzeitige native Sicherung
liegt vor. Der QEMU-Snapshot und
die abschließende Geräteprüfung
des dritten Blocks stehen noch aus.

Der Replay-Treiber kann den früh
gesicherten nativen Zustand mit
`--allow-pending-source` verwenden,
während QEMU den Gast-Snapshot schreibt.
Er prüft weiterhin die Prüfsummen,
den aufgezeichneten Beobachtungsumfang,
die Modellzeit und die letzte
Aktionskopie. Der Bericht weist den
ausstehenden Gast-Snapshot aus.
Der Geräte-Audit und die Fortsetzung
des Gasts setzen weiterhin den
versiegelten Block voraus.

Die erste Probe daraus verwendete den
adaptiven Modellzustand bei 886,4
Sekunden und die ersten 120 Beobachtungen
der bisherigen gekreuzten Eingabefolge.
Mit motorischer Homöostase entstanden
5.457 Motorspikes, ohne 5.443. In beiden
Armen gab die Motorauslese in allen
120 Fenstern Tasten aus. Das kurze
Replay zeigt für diesen Zustand nur
einen kleinen Unterschied in der
Spikezahl. Der Bericht liegt unter
`adaptive-886-crossed-homeostasis.json`.

Die Verlängerung der Probe bei 886,4
Modellsekunden auf 400 Fenster bestätigte
den geringen Unterschied am Anfang.
In den ersten 100 Fenstern zählte sie
4.566 Motorspikes mit und 4.558 ohne
Homöostase. In den letzten 100 waren
es 4.487 beziehungsweise 3.882.
Beide Arme gaben in allen Fenstern
Tasten aus. Die Ergebnisse pro
Abschnitt stehen im Bericht
`adaptive-886-crossed-homeostasis-400.json`.

Der zugehörige Desktopcheckpoint
bei 886,4 Modellsekunden ist inzwischen
versiegelt. Der Geräte-Audit bestätigte
alle 1.200 Fenster gegen die parallele
Kontrollinstanz sowie 1.199 Aktionsfenster,
576 Positionswechsel und 32 blockierte
Bewegungen.

Der gepaarte Replay-Bericht vergleicht
nun die vom Decoder ausgegebenen
Tastenfolgen pro Fenster. Am Checkpoint
bei 886,4 Modellsekunden gaben beide
Arme im 120-Fenster-Replay durchgehend
Tasten aus. Die Tastenfolgen
unterschieden sich in 119 Fenstern,
obwohl sich die gesamten Motorspikes
nur um 14 unterschieden. Bereits eine
abweichende Taste zählt als Unterschied.
Daraus folgt keine Bewertung der
jeweiligen Handlungswirkung. Der
Bericht steht unter
`adaptive-886-crossed-key-disagreement.json`.

Die Auswertung des vollständigen,
versiegelten zweiten adaptiven Blocks
erfasste 576 Positionswechsel. In fünf
der sechs 200-Fenster-Abschnitte lag
die Zahl der Rückkehren in Serien
innerhalb der 5.–95.-Perzentilgrenzen
der Permutationsreferenz.

Der 120-Fenster-Vergleich am
adaptiven Checkpoint bei 886,4
Sekunden wurde ohne Einspeisung
der aufgezeichneten Aktionskopien
wiederholt. Die ursprüngliche
Bildfolge hatte in allen 120
Beobachtungen eine ausgeführte
Tastenkombination protokolliert.
Mit und ohne diese Kopien
stimmten die aggregierten
Spikezahlen, die Tastenausgabefenster,
die mittleren und medianen
Motorströme am Abschnittsende
sowie die Zahl der Unterschiede
zwischen den beiden Homöostase-Armen
überein. Das prüft die berichteten
Aggregate dieser kurzen Folge.
Es prüft keine Gleichheit aller
einzelnen Aktionen oder
neuronalen Zustände.
Der zweite Bericht steht als
`adaptive-886-crossed-key-disagreement-visual-only.json`.

Im dritten adaptiven Desktopblock
bestätigte der Geräte-Audit in den
ersten 300 Fenstern 299 Aktionsfenster
und 142 Positionswechsel. Alle 300
Fenster stimmten mit der parallelen
Kontrollinstanz überein.

Die optionale Replay-Spur erlaubt
einen Vergleich jedes Fensters.
Für beide Homöostase-Arme kamen mit
aufgezeichneter Rückmeldung 696
Aktionskopien im Kern an. Ohne
Rückmeldung waren es null.
Trotzdem stimmten pro Arm in allen
120 Fenstern die exakten
Tastenausgaben, Motorvektoren,
Motorströme und die Anzahl der
Gewichtsänderungen überein. Das
schließt einen Unterschied in
unbeobachteten Kernzuständen oder
einzelnen Gewichten nicht aus.
Die Spuren sind als
`adaptive-886-feedback-trace.json.gz`
und `adaptive-886-visual-trace.json.gz`
gesichert. Die zugehörigen Berichte
enthalten die Prüfsummen.

Der dritte Basisblock bei 1.598,4
Modellsekunden ist inzwischen
versiegelt. Sein Geräte-Audit
bestätigte alle 2.400 Fenster gegen
die parallele Kontrollinstanz und
keine motorische Ausgabe.

Die native Spur erfasst außerdem die
Spikezahl jeder Kernzelle pro Fenster.
Der Vergleich am Checkpoint bei 886,4
Sekunden ergab in beiden Homöostase-Armen
über 120 Fenster dieselben
Kernzellvektoren mit und ohne
aufgezeichnete Aktionskopien. Die
Kernzellen erzeugten in jeder Bedingung
insgesamt 294.271 Spikes. Mit
Rückmeldung kamen je Arm 696
Aktionskopien im Kern an. Gleiche
Spikezahlen pro Fenster lassen
Unterschiede in exakten Spikezeiten
und subthreshold Membranzuständen offen.
Die Spuren liegen als
`adaptive-886-feedback-core-trace.json.gz`
und `adaptive-886-visual-core-trace.json.gz` vor.

Im dritten adaptiven Desktopblock
bestätigte der Geräte-Audit in den
ersten 600 Fenstern 599 Aktionsfenster
und 308 Positionswechsel. Die Zahl
der Rückkehren in Serien lag im
ersten 200-Fenster-Abschnitt über
dem 95. Perzentil der
Permutationsreferenz und in den
beiden folgenden Abschnitten
innerhalb der Referenzgrenzen.

Mit `--trace` und `--core-events`
kann der Replay-Treiber die exakten
Kernspikes als Zellkennung und
Modellzeit je Fenster archivieren.
Der 120-Fenster-Vergleich am
adaptiven Checkpoint bei 886,4
Sekunden ergab je Homöostase-Arm
auch bei dieser feineren Auflösung
dieselbe Folge aller 294.271
Kernspikes mit und ohne
aufgezeichnete Aktionskopien.
Die Spuren enthalten 696 bzw.
null Aktionskopie-Ankünfte.
Membranpotenziale zwischen
Spikes und einzelne Gewichte
wurden dabei nicht verglichen.
Die Archive heißen
`adaptive-886-feedback-events-trace.json.gz`
und `adaptive-886-visual-events-trace.json.gz`.

Bis zum 800. Fenster des dritten
adaptiven Desktopblocks bestätigte
der Geräte-Audit 799 Aktionsfenster,
409 Positionswechsel und vollständige
Übereinstimmung mit der parallelen
Kontrollinstanz.

Die fehlende Spikeantwort auf
Aktionskopien ließ sich in der
Replayprobe nicht durch Nullgewichte
erklären. In den geprüften adaptiven
Checkpoints bei 646,4, 826,4 und
886,4 Modellsekunden und im
Basischeckpoint bei 1.598,4 Sekunden
hatten alle 315 Verbindungen von
Aktionskopiezellen zum Kern ihr
konfiguriertes Gewicht von 0,9
innerhalb der FP32-Darstellung.
Die Topologiekonstruktion legt diese
Kontakte ohne Gewichtsplastizität an.

Eine zusätzliche Rohereignisprobe
verwendete das erste Bild und
die ersten aufgezeichneten Tasten
der gekreuzten Folge am Checkpoint
bei 886,4 Modellsekunden. Sie
bestätigte sechs Aktionskopie-Ankünfte
mit strikt positiver Amplitude
zwischen 0,79395 und 0,81501.
Damit ist für dieses Fenster ein
tatsächlich übertragenes Signal
belegt. Die Einzelwerte stehen
unter `action-copy-amplitude-first-window.json`,
die Gewichte unter
`action-copy-weight-checkpoints.jsonl`.

Eine Dosisprobe prüfte die Stärke der
315 Aktionskopie-Verbindungen am
adaptiven Checkpoint bei 886,4
Modellsekunden. Drei eingefrorene
Modellkopien erhielten dieselben 64
Desktopbeobachtungen mit denselben
Aktionskopien. Die Verbindungsgewichte
betrugen null, den Standardwert 0,9
oder die diagnostische Obergrenze
2,0. Die Probe behielt alle übrigen
Gewichte und die Topologie bei.

| Gewicht | Fenster mit geänderten Kernspikes gegenüber null | Fenster mit geändertem Motorvektor | Fenster mit anderer Tastenausgabe |
| --- | ---: | ---: | ---: |
| 0,9 | 0 / 64 | 0 / 64 | 0 / 64 |
| 2,0 | 43 / 64 | 0 / 64 | 0 / 64 |

Beim stärkeren Eingriff stieg die
Gesamtzahl der Kernspikes nur von
156.936 auf 156.939. Die Änderung
betrifft überwiegend die Verteilung
der einzelnen Spikes. In allen Armen
waren die 2.946 Motorspikes und die
Tastenausgaben identisch. Die Probe
ist im Rust-Beispiel
`action_copy_gain_probe` implementiert.
Eingabe und Rohdaten liegen als
`action-copy-gain-request.json` und
`action-copy-gain-results.json.gz`
im Ordner der Regelvergleiche.

Die eingefrorene Dosisprobe wurde
mit demselben Checkpoint und derselben
Eingabefolge auf 240 Fenster verlängert.
Verglichen mit Gewicht null änderte
der Standardwert 0,9 die Kernspikefolge
in einem einzigen Fenster. Motorvektoren
und Tastenausgaben stimmten weiterhin
in jedem Fenster überein.

Bei Gewicht 2,0 änderte sich die
Kernspikefolge in 97 Fenstern, der
Motorvektor in 29 und die Tastenausgabe
in fünf. Alle fünf unterschiedlichen
Tastenausgaben traten erst nach den
ersten 128 Fenstern auf. Die Gesamtzahl
von 10.918 Motorspikes blieb in allen
drei Armen gleich. Die Probe erfasst
damit eine zeitlich verzögerte
Änderung der Aktionsauswahl bei
stärkerer Rückmeldung. Die Aktionen
wurden nicht im Desktop ausgeführt.
Eingabe und Rohdaten sind als
`action-copy-gain-240-request.json`
und `action-copy-gain-240-results.json.gz`
archiviert.

Am dritten adaptiven Desktopblock
bestätigte der Präfixaudit vor der
Snapshot-Versiegelung 1.197
Aktionsfenster und 580 Positionswechsel
in den ersten 1.199 Fenstern. Alle
geprüften Fenster stimmten mit der
parallelen Kontrollinstanz überein.

Die Zeitkontrolle verschob die
aufgezeichneten Aktionskopien zyklisch
um 17 Fenster, bei unveränderter
Bildfolge. In allen 240 Fenstern
änderte sich die Zuordnung von
Bild und Aktionskopie. Beide Folgen
registrierten bei jeder Dosis 1.374
Aktionskopie-Ankünfte.

| Aktionskopiegewicht | Fenster mit anderer Kernspikefolge | Fenster mit anderem Motorvektor | Fenster mit anderer Tastenausgabe |
| --- | ---: | ---: | ---: |
| 0,0 | 0 | 0 | 0 |
| 0,9 | 2 | 0 | 0 |
| 2,0 | 181 | 88 | 9 |

Die Tabelle vergleicht pro Gewicht
die zeitlich originale und die
verschobene Folge. Alle Gewichte
blieben nach der anfänglichen
Dosiswahl eingefroren. Bei stärkerer
Rückmeldung beeinflusst ihre zeitliche
Zuordnung die Motorausgabe in
diesem Replay. Der Versuch prüft
keine erworbene Assoziation.
Die Eingabe und Rohdaten der
Zeitkontrolle sind als
`action-copy-gain-240-shifted-request.json`
und `action-copy-gain-240-shifted-results.json.gz`
archiviert.

Eine Lernkontrolle verwendete am
Checkpoint bei 886,4 Modellsekunden
Aktionskopiegewicht 2,0 und vier
Modellkopien. Je zwei erhielten die
originale oder die um 17 Fenster
verschobene Rückmeldung über die
ersten 64 Beobachtungen. Danach
erhielten alle dieselben 64
Beobachtungen mit identischer
Rückmeldung. Die abschließende
Probe umfasste 32 weitere Bilder
ohne Aktionskopien bei vollständig
eingefrorenen Regeln. Während
der ersten 128 Beobachtungen lief
in zwei Armen die lokale
Gewichtsplastizität. Topologie und
Homöostase blieben in allen Armen
fixiert beziehungsweise deaktiviert.

Nach der gemeinsamen Eingabefolge
unterschieden sich mit lokalem Lernen
acht synaptische Gewichte zwischen
der originalen und der verschobenen
Bedingung. Die Summe der absoluten
Differenzen betrug rund
`1,34 × 10⁻⁵`. Die eingefrorenen
Kontrollarme hatten exakt gleiche
Gewichte. In der anschließenden
Probe blieben Kernspikes, Motorvektoren
und Tastenausgaben innerhalb beider
Paare identisch. Die gemessene
Gewichtsdifferenz belegt somit noch
keine funktionale Handlungsassoziation.
Der Versuch ist im Rust-Beispiel
`action_copy_learning_contrast`
implementiert. Anfrage und
Einzelausgaben liegen als
`action-copy-learning-contrast-request.json`
und `action-copy-learning-contrast-results.json.gz`
im Ordner der Regelvergleiche.

Alle acht abweichenden Synapsen der
Lernkontrolle verbinden Kernzellen
mit acht verschiedenen Motorzellen.
Eine isolierte Gewichtsprobe setzte
ausschließlich diese acht Kontakte
auf die jeweils gelernten Werte.
Beide Kopien starteten aus demselben
eingefrorenen Checkpoint bei 886,4
Modellsekunden und erhielten die
32 Probeaufnahmen ohne Aktionskopien.

Von 256 Messungen des
Membranpotenzials am Fensterende
wichen 220 zwischen den Kopien ab.
Die größte absolute Differenz lag
bei rund `2,64 × 10⁻⁵`. Die
Kernspikes, Motorvektoren und
Tastenausgaben stimmten in sämtlichen
32 Fenstern überein. Damit ist eine
kleine Änderung der motorischen
Membranpotenziale durch die
Gewichtsspur isoliert gemessen.
Eine Änderung der Handlungsausgabe
ergab sich in dieser Probe nicht.
Das Rust-Beispiel heißt
`action_copy_weight_transplant`.
Die archivierten Eingaben und
Ausgaben stehen unter
`action-copy-learning-weight-transplant-*`
und die Kontaktzuordnung unter
`action-copy-learning-differing-edges.jsonl`.

Die Journale der ersten drei adaptiven
Verlängerungsblöcke erlauben einen
Vergleich bei gleichen Fensterzahlen.
Je 1.200 Fenster erschienen 43, 19
und zuletzt drei zuvor in der
Anschlussserie unbeobachtete
Tastenkombinationen. Die Zahl
verschiedener Kombinationen pro
200-Fenster-Abschnitt lag weiterhin
bei 163–177, 158–177 und 165–172.
Die Neuheitszählung verwendet eine
stetig wachsende Referenz.
Der Rückgang bei Erstbeobachtungen
zeigt daher keine entsprechende
Abnahme der Vielfalt pro Abschnitt.
Der Bericht liegt als
`adaptive-first-three-extended-blocks-exploration.json` vor.

Das vollständige dritte adaptive
Journal enthält 1.198 Aktionsfenster
und 1.200 Motorfenster. Im vierten
Basisblock waren alle 2.400 Fenster
ohne Motorspikes. Die mediane
Gesamtaktivität im Basisblock betrug
6.058 Spikes pro Fenster. Beide
Journale stimmten vollständig mit
der jeweiligen Kontrollinstanz
überein. Die abschließenden
Snapshot-Audits standen noch aus.

Der dritte adaptive Checkpoint ist
bei 946,4 Modellsekunden versiegelt.
Der Geräte-Audit bestätigte alle
1.200 Fenster gegen die parallele
Kontrollinstanz, darunter 1.198
Aktionsfenster, 581 Positionswechsel
und 51 blockierte Bewegungen.
Der vierte adaptive Block startete
aus dem geprüften Checkpoint.

Die Reihenfolgeanalyse des vollständigen
dritten Blocks bestätigte, dass nur
der erste von sechs 200-Fenster-Abschnitten
mit seinen Rückkehrserien über dem
95. Perzentil der jeweiligen
Permutationsreferenz lag.
Der vollständige Bericht steht unter
`adaptive-extended-third-block-motion-full.json`.

Die längere Lernkontrolle verwendete
240 Beobachtungen mit originaler oder
um 17 Fenster verschobener Aktionskopie,
danach 192 gemeinsame Beobachtungen
und 48 eingefrorene Prüffenster ohne
Aktionskopien. Wie in der kurzen Probe
betrug das Aktionskopiegewicht 2,0.
Topologie und Motorhomöostase waren in
allen Armen während der Probe fixiert
beziehungsweise deaktiviert.

Nach den gemeinsamen Beobachtungen
unterschieden sich mit lokalem Lernen
20 Synapsengewichte. Alle 20 Kontakte
führten von Kern- zu Motorzellen.
Die Summe der absoluten Differenzen
betrug rund `6,56 × 10⁻⁵` und die
größte Einzeldifferenz rund
`1,77 × 10⁻⁵`. Die eingefrorenen
Kontrollarme hatten exakt gleiche
Gewichte. In allen 48 Prüffenstern
stimmten pro Paar die exakten Kernspikes,
Motorvektoren und Tastenausgaben
überein. Damit blieb die Gewichtsspur
über den längeren gemeinsamen
Eingabeabschnitt erhalten, ohne in
dieser Probe die Ausgaben zu ändern.
Die Anfrage, Ergebnisse und
Kontaktzuordnung liegen unter
`action-copy-learning-extended-*`.

Die Lean-Analyse
[`MotorWeightMargin`](https://github.com/SirGator/NERVA_Math/commit/6b5b4ba)
gibt eine Schranke für eine einzelne
Motorentscheidung an. Bei festen
Ankunftszeiten und festen
Freisetzungs- und Zerfallsfaktoren
ist die absolute Spannungsänderung
durch die gewichtete Summe der
Beträge der Kontaktänderungen
beschränkt. Liegt diese Schranke
strikt unter dem Abstand zur
Spikeschwelle, bleibt die Entscheidung
unverändert. Die Aussage setzt
identische anfängliche Spannungsterme
und gleiche Refraktärbedingungen
voraus. Die benötigten Schwellenabstände
wurden für die vollständige
Desktoptrajektorie noch nicht
bestimmt.

Der vierte Basisblock ist bei 1.718,4
Modellsekunden versiegelt. Der
Geräte-Audit bestätigte alle
2.400 Fenster gegen die parallele
Kontrollinstanz. Keines enthielt eine
motorische Ausgabe.

Die Gewichtsprobe kann mit
`"integration": true` zusätzlich
exakte Integrationsereignisse der
acht betroffenen Motorzellen
archivieren. In der 32-Fenster-Probe
waren in den beiden Kopien sämtliche
2.452 Ereignisse nach Zelle und
Modellzeit paarbar. Schwellen,
Refraktärgrenzen und die gemessenen
Spikeentscheidungen stimmten überein.

Für die 2.338 nicht refraktären
Ereignisse wurde die beobachtete
Entscheidungsspannung als Summe aus
Vorpotenzial und Eingangspaket
rekonstruiert. Der kleinste
Schwellenabstand in der Referenz
betrug rund `7,318 × 10⁻⁵`.
Der größte Unterschied zwischen
den gepaarten Entscheidungsspannungen
betrug rund `2,649 × 10⁻⁵`.
In allen 2.338 Ereignissen blieb
der Unterschied strikt unter dem
jeweiligen Schwellenabstand.
Die aus den Werten berechnete
Schwellenentscheidung traf in
beiden Armen jede protokollierte
Entscheidung. Das ist eine
numerische Prüfung am untersuchten
Checkpoint und keine Verifikation
der FP32-Laufzeit oder des
gesamten Langzeitlaufs. Die Spur
liegt unter
`action-copy-weight-transplant-integration.json.gz`.

Die Gewichtsprobe unterstützt den
optionalen Faktor `contrast_gain`.
Er vergrößert ausschließlich den
Abstand zwischen den beiden
gelernten Gewichten um ihren
gemeinsamen Mittelwert. Das
Framework prüft weiterhin die
zulässigen Gewichtsgrenzen.
Es handelt sich um einen
diagnostischen Eingriff in
eingefrorene Kopien.

In der Probe mit den 20 Kontakten
aus der längeren Lernkontrolle
erhielten beide Kopien dieselben
48 Bilder ohne Aktionskopien.

| Faktor | Fenster mit verändertem Motorvektor | Fenster mit anderer Tastenausgabe |
| --- | ---: | ---: |
| 1 | 0 | 0 |
| 4 | 1 | 0 |
| 16 | 5 | 1 |
| 64 | 23 | 4 |
| 256 | 47 | 22 |

Die Kernspikefolgen blieben bei
jedem Faktor zwischen den beiden
Kopien identisch. Faktor 16 war
die kleinste geprüfte Stufe mit
einer abweichenden Tastenausgabe.
Die tatsächlich gelernten Gewichte
entsprechen Faktor 1. Diese
Dosisprobe zeigt, dass die
Richtung der gemessenen
Gewichtsspur grundsätzlich die
Ausgabe beeinflussen kann.
Sie bewertet die Wirkungen der
ausgegebenen Tasten nicht.
Die Berichte stehen unter
`action-copy-extended-transplant-gain-*.json.gz`.

Die Markerprüfung der ersten drei
versiegelten adaptiven
Verlängerungsblöcke fand den
Firefox-Dialog zur Tastaturnavigation
in 16 getrennten Sichtbarkeitsfolgen.
Eine Folge lief über die
Checkpoint-Grenze vom zweiten zum
dritten Block und wurde nur einmal
gezählt. Bei 14 Folgen hatte das
Modell F7 ein oder zwei Fenster
vor dem sichtbaren Beginn gesendet.
Über die drei Blöcke gab es
insgesamt 33 Fenster mit F7.
Die restlichen zwei Sichtbarkeitsfolgen
hatten in diesem Zeitfenster kein F7.

Die Bildmarker für Abmeldung und
Anmeldung fehlten in allen drei
adaptiven Blöcken. Im vierten
Basisblock blieb der Marker des
Abmeldedialogs durchgehend sichtbar,
während keine Modellaktion ausgeführt
wurde. Die Prüfung erfasst exakte
sichtbare Bildmerkmale und ihre
zeitliche Beziehung zu Aktionen.
Sie prüft nicht, ob NERVA den
Dialog absichtlich hervorrief.
Der Bericht mit Bild- und
Journalprüfsummen steht unter
`adaptive-three-block-visible-effects.json`.

Der Geräte-Audit des vierten
adaptiven Blocks bestätigte in
den ersten 1.000 Fenstern
999 Aktionsfenster und 454
Positionswechsel. Alle 1.000
Entscheidungen stimmten mit der
parallelen Kontrollinstanz überein.

Die Zeitkontrolle prüfte für jeden
der drei versiegelten adaptiven
Blöcke alle 1.200 zyklischen
Verschiebungen seiner F7-Folge.
Die sichtbaren Dialoganfänge
blieben fest. Ein Treffer
erforderte F7 ein oder zwei
Fenster vor dem Auftritt.
Die fortgesetzte Sichtbarkeit am
Beginn des dritten Blocks zählte
nicht als neuer Auftritt.

In der aufgezeichneten Reihenfolge
gab es 14 Treffer bei 16
Dialoganfängen. Die exakte
Kombination der drei
blockweisen Referenzverteilungen
ergab im Mittel 0,338 Treffer.
Nur die Kombination der drei
unverschobenen Folgen erreichte
14 Treffer. Die Referenz kontrolliert
Fensterzahl, F7-Häufigkeit und
Abstände innerhalb eines Blocks.
Sie kontrolliert wechselnden
Anwendungsfokus und die
Verfügbarkeit des Dialogs nicht.
Der Vergleich beschreibt daher
die zeitliche Kopplung der
aufgezeichneten Handlung an die
sichtbare Wirkung. Er misst
keine erworbene Absicht oder
Strategie. Die Referenzverteilungen
und Journalprüfsummen stehen unter
`adaptive-firefox-f7-time-shift.json`.

Eine zusätzliche Auswertung
beschränkte den Vergleich auf Fenster,
in denen ein exakter Pixelmarker
der Firefox-Werkzeugleiste sichtbar
und der Tastaturnavigationsdialog
verdeckt oder geschlossen war.
Als sichtbarer Eintritt zählte ein
Dialogmarker innerhalb der nächsten
zwei Fenster mit mindestens zwei
aufeinanderfolgenden Treffern.

Von 13 F7-Fenstern im sichtbaren
Kontext hatten elf einen solchen
Eintritt. Bei 1.016 anderen Fenstern
im selben messbaren Kontext folgten
drei Eintritte. In allen drei Fällen
lag F7 im unmittelbar folgenden
Fenster zwischen der betrachteten
Ausgabe und dem Dialog. Die
Werkzeugleiste ist ein sichtbarer
Kontextmarker und keine direkte
Messung des Fensterfokus. Die
Auswertung beschreibt weiterhin
beobachtete Handlungsfolgen, nicht
deren erlernten Abruf. Die
Markerprüfsummen und Fenster stehen
unter `adaptive-firefox-context-conditioned.json`.

Die Auswahl von F7 nahm im
sichtbaren Firefox-Kontext über
die drei abgeschlossenen adaptiven
Blöcke nicht monoton zu.
Die Raten betrugen 3 von 353,
8 von 396 und 2 von 280
Gelegenheiten mit sichtbarer
Werkzeugleiste ohne Dialog.

Eine eingefrorene Vergleichsprobe
verwendete dieselben 36 archivierten,
verschiedenen Bilder für die
Checkpoints bei 646,4, 826,4 und
946,4 Modellsekunden. Je 18 Bilder
enthielten beziehungsweise verfehlten
den Toolbar-Marker. Keines enthielt
den Dialogmarker. Die Stichprobe
wurde pro Aufnahmeblock gleichmäßig
über die verfügbaren Bilder
verteilt, ohne Tastenausgaben für
die Auswahl zu verwenden. Jedes
Bild startete auf einer neuen
Kopie des eingefrorenen Checkpoints.
Es wurde vier Fenster lang ohne
Aktionskopien gezeigt.

In allen 432 Prüffenstern gab das
Modell Tasten aus. Kein Modell
gab F7 in einem der insgesamt
216 Fenster mit Toolbar-Marker
aus. Der mittlere Checkpoint
gab F7 in zwei Fenstern ohne
sichtbaren Marker aus. Die Probe
ergab somit keinen Hinweis auf
einen stabilen F7-Abruf anhand
der geprüften statischen
Kontextbilder. Die Anfrage und
die Einzelfenster stehen unter
`firefox-choice-panel-request.json`
und `firefox-choice-panel-results.json.gz`.
Das Rust-Beispiel heißt
`firefox_choice_panel`.

Für eine kausale Bildersatzprobe
wurde der native Modellzustand
unmittelbar vor Fenster 132
des ersten adaptiven Blocks
rekonstruiert. Die ersten
132 Fenster wurden aus dem
vorherigen Checkpoint mit
originalen Bildern und
Aktionskopien exakt reproduziert.
Auch die Originalausgabe im
darauffolgenden Fenster stimmte
in Tasten, Motorvektor und
Zeitgrenzen überein.

Aus Kopien dieses einen Zustands
wurden das Originalbild und
zehn andere Archivbilder
getestet. Bei fünf Ersatzbildern
war der Firefox-Toolbarmarker
sichtbar, bei fünf fehlte er.
F7 erschien in allen elf
Ausgaben. Andere Tasten und
Mausbefehle änderten sich
teilweise mit dem Bild.
Das Entfernen der aktuellen
Aktionskopien änderte bei
keinem der elf Bilder die
Tasten oder den Motorvektor.
Für diese einzelne aufgezeichnete
F7-Ausgabe war der sichtbare
Browserkontext im aktuellen
Bild damit keine notwendige
Bedingung. Welche frühere
Eingabe den Zustand mitgeprägt
hat, prüfte die Probe nicht.
Checkpointmanifest und Berichte
liegen unter `firefox-before-f7-*`.

Für dieselbe F7-Ausgabe wurde ein
zweiter Checkpoint nach 116 exakt
reproduzierten Fenstern erstellt.
Der Referenzlauf reproduzierte
auch die folgenden 17 Fenster bis
einschließlich F7. In den
Vergleichsläufen wurden die
letzten 1, 2, 4, 8 oder 16
vorhergehenden Kamerabilder
ersetzt. Das Bild und die
aufgezeichnete Aktionskopie im
F7-Fenster blieben gleich.

Bereits der Ersatz des einzelnen
Vorgängerbildes durch ein anderes
archiviertes Desktopbild entfernte
F7. Die Motorausgabe blieb dabei
aktiv und enthielt 49 Spikes
gegenüber 47 in der Referenz.
Ein schwarzes Vorgängerbild
unterdrückte in dieser Probe
die Motorausgabe vollständig.
Dagegen veränderte das Entfernen
der Aktionskopien in keinem der
fünf getesteten Zeitabschnitte
die F7-Ausgabe im Zielfenster.
Das Originalbild war in den
Fenstern 131 und 132 pixelgleich.
Zusammen mit der vorherigen
Ersatzprobe ist damit eine
kurzzeitige visuelle Abhängigkeit
dieser einzelnen Ausgabe sichtbar.
Eine gelernte Firefox-Assoziation
folgt daraus nicht.
Der Bericht liegt unter
`firefox-before-f7-history-substitution.json`.

Der Präfixaudit des vierten
adaptiven Blocks bestätigte
1.198 Aktionsfenster und 548
Positionswechsel unter 1.199
geprüften Fenstern. Der native
Checkpoint ist gesichert.

Die native Ereignisspur erklärt
den zeitlichen Unterschied
zwischen Bildersatz im
F7-Fenster und im Vorgängerfenster.
In der Referenz feuerte das
F7-Motorneuron 743 µs nach dem
Beginn des Zielfensters.
Beim Ersatz des aktuellen Bildes
durch das andere Desktopbild
feuerte es exakt zum selben
Zeitpunkt. Die erste abweichende
synaptische Ankunft an diesem
Motorneuron kam erst 5.891 µs
nach Fensterbeginn.

Beim Ersatz des Vorgängerbildes
wich der Eingang bereits im
Vorgängerfenster ab. Dort trat
ein zusätzlicher F7-Motorspike
auf, den der Decoder nicht als
F7-Taste ausgab. Im Zielfenster
wich die erste Ankunft am
F7-Motorneuron bereits nach
183 µs von der Referenz ab,
und das Motorneuron blieb in
diesem Fenster ohne Spike.
Die Zeiten betreffen dieses
eine reproduzierte Ereignis.
Sie trennen den Spikezeitpunkt
von der Auswahl durch den
Tastendecoder.
Die Rohdaten stehen unter
`firefox-f7-timing-results.json`.
Das Rust-Beispiel heißt
`firefox_f7_timing`.

Die Bildersatzprobe wurde für alle
vier F7-Ausgaben des ersten
Verlängerungsblocks wiederholt, die
dem Beginn einer sichtbaren
Firefox-Dialogfolge um höchstens
zwei Fenster vorausgingen.
Die native Rekonstruktion bis
unmittelbar vor den jeweiligen
Vorgängerfenstern stimmte in
Tasten, Motorvektoren und Zeitgrenzen
mit dem Archiv überein.

| Zielfenster | Originaler erster F7-Motorspike nach Fensterbeginn | F7 nach Ersatz des aktuellen Bildes | F7 nach Ersatz des Vorgängerbildes |
| --- | ---: | --- | --- |
| 132 | 743 µs | Ja | Nein |
| 554 | 2.077 µs | Ja | Nein |
| 627 | 282 µs | Ja | Nein |
| 955 | 6.853 µs | Nein | Nein |

Beim späten Ereignis 955 löste
das aktuelle Ersatzbild weiterhin
einen F7-Motorspike aus, aber
erst nach 12.044 µs. Die
Tastenauswahl enthielt F7 nicht
mehr. Beim früheren Ereignis 627
trat der unveränderte Spike
vor der ersten abweichenden
synaptischen Ankunft aus dem
Bildersatz auf. In allen vier
Fällen war F7 nach Austausch
des Vorgängerbildes nicht mehr
unter den ausgegebenen Tasten.
Dieser Vergleich deckt einen
Desktopblock, einen Seed und
ein festes Ersatzbild ab.
Die zusätzlichen Einzelspuren
liegen unter `firefox-f7-additional-events/`.

Die native F7-Probe kann nun
dieselben Motorpulse mit der
vorhandenen Desktop-Auslese
nach 5, 10, 20 und 50 ms
auswerten. Diese Schattenausgabe
sendet keine zusätzlichen Tasten
an den Gast. Die Referenz verwendet
die normale Zählung mit der im
Checkpoint konfigurierten
Zeitauflösung bei Gleichständen.

In der Originalfolge hätte die
5-ms-Auslese drei der vier
später beobachteten F7-Ausgaben
bereits ausgewählt. Die vierte
erschien erst bei 10 ms.
Nach Austausch des Vorgängerbildes
war F7 in keiner der vier Proben
bei einem der vier Zeitpunkte
die ausgegebene Taste. Bei den
Ereignissen 627 und 955 gab es
trotzdem innerhalb von 20 ms
je einen F7-Puls. In diesen
Fällen erklärt allein eine längere
Wartezeit die fehlende Ausgabe
nicht. Die Auslese ließ F7 auch
nach 50 ms aus. Die Ergebnisse
stehen unter
`firefox-f7-decoder-prefixes.json.gz`.

Der vierte adaptive Desktopblock
ist bei 1.006,4 Modellsekunden
versiegelt. Der Geräte-Audit
bestätigte alle 1.200 Fenster
gegen die Kontrollinstanz,
1.199 Aktionsfenster und 548
Positionswechsel. Der fünfte
adaptive Block hat begonnen.

Die Schattenauslese wurde auf die
ersten 400 Fenster des ersten
adaptiven Verlängerungsblocks
ausgedehnt. Der native Replay
reproduzierte alle Tasten,
Motorvektoren und Zeitgrenzen
exakt. Aus denselben Motorpulsen
wählte der vorhandene Decoder
die gewöhnliche Tastaturtaste
nach 5, 10, 20 und 50 ms.
Modifikatoren und Zeigeraktionen
gingen nicht in den Vergleich ein.

| Auslesezeit | Übereinstimmung mit der 50-ms-Referenz | Fehlende reguläre Tasten | Zusätzliche oder andere Tasten |
| --- | ---: | ---: | ---: |
| 5 ms | 392 / 400 | 8 | 0 |
| 10 ms | 400 / 400 | 0 | 0 |
| 20 ms | 400 / 400 | 0 | 0 |

In 26 Fenstern gab auch die
Referenz keine gewöhnliche
Taste aus. Die Probe wertet
denselben Motorpulsverlauf
rückblickend aus. Sie prüft
keine geschlossene Rückkopplung
mit vorzeitig ausgeführten
Tasten. Die Anfrage und der
vollständige Bericht stehen
unter `desktop-readout-400-*`.
Das Rust-Beispiel heißt
`desktop_readout_probe`.

Die Schattenauslese wurde auf
gewöhnliche Tasten, Modifikatoren
und Mausbefehle ausgeweitet.
Verwendet wurden die ersten
400 Fenster des vierten
adaptiven Verlängerungsblocks.
Der Replay reproduzierte
die native Ausgabe vollständig.
Auf die Schattenausgaben wurde
dieselbe `desktop-peak`-Filterung
angewandt, die im Gastlauf
verwendet wurde.

| Auslesezeit | Gewöhnliche Taste gleich | Modifikatoren gleich | Mausbefehle gleich | Gesamte Ausgabe gleich |
| --- | ---: | ---: | ---: | ---: |
| 5 ms | 392 | 400 | 125 | 123 |
| 10 ms | 400 | 400 | 215 | 215 |
| 20 ms | 400 | 400 | 322 | 322 |
| 50 ms | 400 | 400 | 400 | 400 |

Der frühe Tastaturbefund
wiederholte sich damit an
einem späteren Checkpoint.
Für Mausbefehle würde dieselbe
Verkürzung die Ausgabe häufig
ändern. Die Ergebnisse stammen
aus nachträglicher Auslese
derselben Motorpulse. Die
Wirkung zeitlich getrennter
Geräteausgaben im Gast wurde
noch nicht geprüft.
Die Messung liegt unter
`desktop-readout-fourth-400-*`.

Der fünfte Basisblock ist bei
1.838,4 Modellsekunden
versiegelt. Alle 2.400 Fenster
stimmten mit der Kontrollinstanz
überein und enthielten keine
motorische Ausgabe.

Die technische Gegenprobe verglich
ein ungeteiltes 50-ms-Fenster
mit zwei Aufrufen von
`Model::step_for` über 10 und
40 ms. Beide erhielten dasselbe
Bild und dieselbe Aktionskopie
einmal zu Fensterbeginn. Jedes
der 80 Paare begann aus derselben
nativen Referenz vor dem nächsten
Desktopfenster. Der ungeteilte
Arm reproduzierte den
aufgezeichneten Lauf exakt.

Die Modellzeit und die
abschließende Tastenausgabe
stimmten in allen 80 Paaren
überein. Die Motorpulse
stimmten in 17 Paaren überein.
Die Kernspikefolgen und der
vollständige native Zustand
wichen in allen 80 Paaren ab.
`step_for` bereitet bei jedem
Aufruf die Eingabe einschließlich
visueller Adaption und sensorischer
Raten erneut vor. Die Messung
zeigt, dass sich zwei Aufrufe
dieser Schnittstelle nicht als
ein einziges gehaltenes
Beobachtungsfenster behandeln
lassen. Eine zeitlich geteilte
Auslese braucht eine gemeinsame
Beobachtungsvorbereitung oder
einen eigens validierten,
veränderten Laufzeitmodus.
Das Beispiel heißt
`desktop_split_equivalence`,
die Ergebnisse liegen unter
`desktop-split-80-results.json`.

Die native Modell-API
`step_with_motor_prefix`
bietet jetzt einen frühen
Auslesepunkt innerhalb eines
einmal vorbereiteten
50-ms-Fensters. Sie übergibt
die bis zum gewählten Zeitpunkt
fälligen Motorpulse und führt
danach die übrigen Ereignisse
bis zum normalen Fensterende
aus. Bildvorbereitung und
Aktionskopien werden nur
einmal verarbeitet.

Bei einem 10-ms-Auslesepunkt
stimmten in allen 80 Fenstern des
Desktop-Replays das vollständige
Fensterergebnis und der native
Fortsetzungszustand exakt mit
dem ungeteilten Referenzlauf
überein. Alle 765 während der
frühen Auslese ausgegebenen
Motorpulse entsprachen dem
jeweiligen Anfang der
Referenzpulse. Ein Regressionstest
deckt zusätzlich ungültige
Auslesezeitpunkte und wiederholte
Aufrufe ab. Die Modelltests
bestanden am festgeschriebenen
Quellstand des Experiments.
Die Geräteausgabe im Gast ist
noch nicht an die neue
Schnittstelle angeschlossen.

## Weiterführende Analysen zum regulären Beobachter

Die [Problemanalyse](SENSORY_TIEFENRECHERCHE.md) verbindet die
Beobachtungen im Gast mit [Motorproben an gespeicherten Bildern](observatory/MOTOR_INPUT.md).
Die [Studie zu Hemisphären und Gewebe](REGIONEN_UND_GEWEBE.md)
prüft an den archivierten VGA-Netzen, welche Verbindungen nach
lokalem Kontaktabbau überhaupt wieder entstehen können.
