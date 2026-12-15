# Debian als dauerhafte Entwicklungsumgebung

Die [Ansichtslernreihe](DEBIAN-ANSICHTSLERNEN.md) prüft den Neuerwerb
einer optischen Zuordnung bei fortgesetztem Zustand und den Transfer
gegen eine eingefrorene Kontrolle.
Der [zweite Lernblock](DEBIAN-ZWEITER-LERNBLOCK.md) prüft, ob der Abruf
dieser Zuordnungen weiteres Lernen tragen kann und ob frühere Aufgaben
weiterhin gelöst werden.

Grundlagenversuche in NERVA und NERVA_Math liefern überprüfbare
Mechanismen. Die Debian-VM misst ihre Wirkung auf sichtbares Verhalten.
Die Stationen Wahrnehmen, Handeln, Assoziieren, Sequenzen, Orientierung,
Kausalität, Generalisierung, Fehlerkorrektur, Logik, Mathematik,
Programmieren und Forschung dienen als Messpunkte. Lernen kann über
diese Stationen hinweg fortgesetzt werden.

## Vor der Ausführung festgelegter erster Vergleich

Ausgangspunkt ist der private H275-Checkpoint und der binär gleiche
Beobachter `joined` von [H277](H277-results.md). Der Offline-Gast ist
eine Dateisystemkopie von `beobachtung-h277-ready`. Die gewöhnliche
Desktop-VM und das H277-Archiv bleiben unabhängig. Die Aufgabe gelangt
über Tasteneingaben in die sichtbare Datei `Aufgabe.txt`. Das Modell
liest die gedämpften Bildschirmbilder und die Rückmeldung seiner
Tasten. Kurszustand, Modelldatei und Erfolgskriterien sind fest.

| Bedingung | Ordnerpaare | Fragen |
|---|---|---|
| Referenz | Bannx / Ymint und Banny / Xmint | H277 |
| Neue Namen | Bexox / Ymoor und Bexoy / Xmoor | H277 |
| Neue Zielbuchstaben | Bexow / Zmoor und Bexoz / Wmoor | H277 |
| Neue Formulierung | die beiden Referenzpaare | „Take the initial character of the final directory name.“ und „Take the final character of the initial directory name.“ |

Jede Zeile verwendet beide Fragen auf beiden Listen. Alle Listen fordern
bei einem Fragewechsel unterschiedliche Tasten. Ein fester Zufallsseed
mischt die 16 Versuche. `w` und `z` sind vorhandene Motorports und neue
gefragte Zielbuchstaben gegenüber H277. Das Experiment prüft ihre
Verwendung in der Ordneraufgabe. Es behandelt diese Zeichen und Ports
als bereits verfügbare Infrastruktur.

Erfolg verlangt `l`, `s` und Enter aus dem System, die vollständige
sichtbare Liste, danach genau die zutreffende Buchstabentaste und
das passende ungesendete Zeichen in der sichtbaren Eingabezeile.
Die externe Bildprüfung verwendet nach allen Modellläufen erzeugte
Linux-Referenzlisten und den zuvor aufgenommenen Terminal-Zeichensatz.
Die gewerteten Tasten kommen aus den neuronalen Motorports. Pro Bedingung
werden auch die sichtbare Listenbildung und falsche oder ausbleibende
Antworten erfasst. Ein Unterschied bleibt bei vier Fällen pro Bedingung
ein Pilotbefund.

## Kontinuitätsprobe

Die identische Folge aus alter Aufgabe, neuen Ordnernamen, neuer
Formulierung und der ersten alten Aufgabe läuft mit jeweils frischem
H275-Start sowie mit fortgeschriebenem Checkpoint. Der Modellprozess
wird für jedes Glied neu geladen. Im fortgeschriebenen Arm müssen
Zeit, Zustandsdatei und ausstehende eigene Tasten am Übergang
übereinstimmen. Für jede Aufgabe wird dieselbe Desktop-Anfangssituation
wiederhergestellt. Die erlernten Gewichte bleiben eingefroren. Diese
Reihe misst die Kontinuität des ausführbaren Zustands und die Robustheit
über Aufgabenwechsel. Erwerb einer neuen Fähigkeit erfordert eine
weitere Reihe mit aktiver Plastizität und einer separaten Altprobe.

## Beobachtete Kontinuität

Beide Arme erzeugten alle vier sichtbaren Listen und lösten je drei
Aufgaben vollständig. Die alte Aufgabe gelang jeweils zu Beginn und
am Ende. Beide Arme verfehlten die neue Frageformulierung. Der
fortgeführte Simulationszustand erreichte Takt 36.016. Drei Übergänge
wurden auf den zuvor aufgezeichneten Bildern erneut gerechnet. Ihre
Endzustände waren byteidentisch. Lean formalisiert die Gleichheit einer
deterministischen Fortsetzung bei treuer Wiederherstellung und gibt ein
Gegenbeispiel für einen weggelassenen ausstehenden Motorimpuls.

Zwischen Messung und externer Bildkalibrierung wurde der temporäre
QEMU-Prozess beendet. Die acht vollständigen Modellläufe blieben
erhalten. Die Kalibrierung wurde nach dem Neustart desselben Gasts
abgeschlossen. Beim Transfer unterbrach das gleiche Ereignis den
Versuch nach sieben vollständigen Aufgaben. Die beiden ursprünglichen
Aufzeichnungssegmente blieben unverändert und der Folgelauf übernahm
die vollständigen Präfixe samt Prüfsummen.

## Bildschirmvarianten vor der Ausführung festgelegt

Für die zwei bekannten Listen werden je beide H277-Fragen bei
verschobenem Terminal und in einem separat vergrößerten Terminal
geprüft. Ein fester Seed ordnet den vier Verschiebungsdurchgängen
reproduzierbar die Offsets −48/−24, 36/−16, −20/12 und 44/18 Pixel zu.
Die Verschiebung erfolgt am echten Fenstertitel. Die vergrößerte
Darstellung wird mit der Zoom-Taste des Debian-Terminals eingestellt.
Der H275-Checkpoint ist vor jeder Aufgabe identisch. Nur die Auswertung
sucht die tatsächliche schwarze Terminalfläche und vergleicht sie mit
einem nachträglich im Gast erzeugten Referenzbild für genau diese
Darstellung. Das Modell sieht jeweils das vollständige native
Bildschirmbild. Das gewertete Verhalten bleibt `ls`,
Enter, richtiges sichtbares Antwortzeichen und anschließende Ruhe.

## Kontrollmessung und Voraussetzungen für die nächste Stufe

Die isolierte motorische Nachrechnung vergleicht den gemessenen Verlauf
mit zwei Eingriffen. Einer unterbricht die Ausgänge des visuellen
Vorlagenwegs einschließlich seiner regionalen Ergänzung. Der andere
unterbricht die gefilterten Vorhersageimpulse. Die Rechnung endet beim
ersten abweichenden Motorentscheid oder der ersten abweichenden Hemmung.
Der Gast liefert ab diesem Punkt keine Bilder für den veränderten
Verlauf. Ein ausgefallener Nachlauf misst den Beitrag eines Signalwegs
zum beobachteten Verlauf. Spätere Korrekturen bleiben offen.
[EFR4](../regionalization/EFR4-results.md) beschreibt den Vergleich direkt
angeschlossener Rezeptoren mit der rekurrenten optischen Ergänzung.

Für spätere Kandidaten akzeptiert der Transferlauf einen separaten
Beobachter mit demselben Ein- und Ausgabeprotokoll und kompatiblem
Checkpointformat. Ausgangscheckpoint, Fragen, Ordner und Wertung
bleiben beim Vergleich fest. Ein Binärfingerabdruck kennzeichnet jeden
Beobachter. Änderungen an der Signalweiterleitung in NERVA sind so in
der VM messbar, sobald der Kandidat über dieselbe Schnittstelle läuft.

- **Fehlerkorrektur.** Bei einem bekannten Listenauftrag lässt der
  Versuch in einem Arm genau einen Buchstaben aus der Eingabe weg.
  Gemessen werden die spontane sichtbare Korrektur per Tastatur, die
  tatsächlich ausgeführte Eingabe und Rückfälle auf unveränderten
  Aufgaben.
- **Beobachtungslernen und Kombination.** Der Gast zeigt einen neuen
  harmlosen lokalen Befehl und seinen sichtbaren Effekt in separaten
  Beispielen. Prüffälle wechseln Ort und Ausgangszustand. Eine
  Grundlinie ohne diese Darbietung kontrolliert Vorkenntnisse. Danach
  misst eine eigene Reihe die Wirkung neuer Kombinationen bekannter
  Befehle in unbekannten Ordnern. Aufgabensteller und Auswertung senden
  keine Erfolgssignale an das Modell.
- **Erhalt bei aktivem Lernen.** Eine alte Fähigkeit muss vor dem
  Lernblock mehrfach mit neuen Eingaben nachgewiesen sein. Nach
  aktivem Erwerb einer zweiten Fähigkeit wird dieselbe alte Fähigkeit
  mit einer anderen Liste wieder geprüft. Ein eingefrorener
  Expositionsarm unterscheidet Zustandsänderung durch Übung von
  synaptischer oder struktureller Anpassung.

## Lokaler Betrieb und Wiederholung

Der dauerhafte Gast liegt unter `VM/debian13/entwicklungsumgebung`.
`observatory/guest.sh` verwendet dieselbe Debian-ISO, dasselbe
Snapshotformat und die abgeschaltete Netzwerkschnittstelle wie H277.
Der Gast läuft im Benutzerdienst `nerva-development-vm`. Bei einem
Neustart lässt sich derselbe Gastordner dem Startskript erneut übergeben.
Separate Gastkopien prüfen Vergleichsarme, ohne währenddessen die
Entwicklungsumgebung umzuschalten.

`nerva-state.json` direkt neben der Gastplatte verzeichnet den
verifizierten Checkpoint, dessen Binärdatei, Prüfsummen, Simulationszeit
und ausstehende Tasten. Der Checkpoint enthält den fortgeführten Zustand
des eingefrorenen Beobachters. Die dauerhafte VM und der neuronale
Zustand sind damit zum Wiederanlauf gemeinsam referenziert.

Die Wiederholung beginnt in `NERVA_Modell/research` mit einer
Python-Umgebung für NumPy, Pillow und igraph, einem laufenden Gast und
dem privaten H275/H277-Archiv. `OUT` bezeichnet einen freien Ergebnisordner.

```bash
python -B -m intrinsic.debian_development transfer "$INTR" "$OUT" --guest "$GUEST"
python -B -m intrinsic.debian_development_controls controls "$INTR" "$OUT"
python -B -m intrinsic.debian_development_controls replay "$INTR" "$OUT"
```

Für den fortlaufenden Zustand heißt die erste Option `continuity`.
`--resume` übernimmt nach einem Abbruch vollständige archivierte Aufgaben
mitsamt ihren Signaturen in einen gesonderten neuen Ordner. Die
Bildschirmvarianten laufen mit `python -B -m intrinsic.debian_views
"$INTR" "$OUT" --guest "$GUEST"` ebenfalls in einem freien Ordner.

## Beobachteter Transfer

| Bedingung im laufenden Gast | Sichtbare Liste | Vollständige Lösung |
|---|---:|---:|
| H277-Referenz | 4/4 | 4/4 |
| Unbekannte Ordnernamen, bekannte Zielbuchstaben | 4/4 | 4/4 |
| `w` und `z` in der Zielrolle | 4/4 | 0/4 |
| Neue Frageformulierungen | 4/4 | 0/4 |
| Terminal verschoben | 4/4 | 0/4 |
| Terminalschrift vergrößert | 0/4 | 0/4 |

Bei allen vier Aufgaben mit neuen Namen übertrug sich die bekannte
Buchstabenwahl. Bei den acht Aufgaben mit neuen Zielbuchstaben oder
neuen Fragen blieb der visuelle Auswahlweg im ersten Antwortfenster
ohne Kandidaten. Der Gast erhielt andere Buchstaben und teils Enter.
Die Listenphase blieb in allen 16 Durchgängen erfolgreich. Die
Beobachtung gilt für einen eingefrorenen H275-Lernstand, zwei Listen und
zwei Fragen pro Bedingung. Bei den physisch verschobenen Fenstern
blieb die Listenphase erhalten und die Antwortwahl fiel aus. Beim
vergrößerten Terminal scheiterte bereits die erste sichtbare Ausgabe.
Die Eingabe lautete in allen vier Fällen `fg`, Backspace, `yfu`, Enter.
Die unabhängigen Bildschirmreferenzen bestätigten die tatsächlichen
Fensterpositionen und die vergrößerte Darstellung.

Die isolierte motorische Nachrechnung reproduzierte alle 24 Verläufe aus
Transfer und Kontinuität. Bei den 14 erfolgreichen Verläufen änderte
die Unterbrechung der gefilterten Vorhersageimpulse ab Versuchsbeginn
jeweils die erste Aktion nach der Vorschau. Dieselbe Unterbrechung erst
ab der zweiten Frage bewahrte alle 14 aufgezeichneten Folgen. Das
Unterbrechen der kombinierten optischen Vorlage und ihrer regionalen
Ergänzung ab der zweiten Frage änderte alle 14 Folgen im ersten
Antwortfenster. Damit lassen sich die Listenphase und die anschließende
optische Antwortwahl in diesen Verläufen getrennt eingrenzen.

[Einzelergebnisse](debian-entwicklung-ergebnisse.csv) verzeichnet alle
32 Aufgaben. Die drei fortgesetzten Zustände und ein Transferdurchgang
ließen sich auf den aufgezeichneten Sensorbildern byteidentisch
wiederholen. Alle 25 gezielt ausgeführten Python-Tests und
`lake build Research` waren erfolgreich.

## Fehlerprobe vor der Ausführung festgelegt

Zwei Gastkopien prüfen je eine der bekannten H277-Listen mit beiden
Fragen und fünf Bedingungen. Alle 20 Durchgänge starten aus demselben
eingefrorenen H275-Zustand. Die Reihenfolge ist je Gast per Seed
festgelegt. Jeder Eingriff setzt die tatsächlich vom Netz beabsichtigte
Taste voraus, erfolgt höchstens einmal und endet vor dem nächsten
Bild. Fensterzahl, Fragen und Zielzeichen ändern sich dadurch nicht.

| Bedingung | Linux empfängt | Rückmeldung im nächsten Modellfenster |
|---|---|---|
| Unverändert | die beabsichtigte Taste | die beabsichtigte Taste |
| Antwort ausgelassen, ohne Rückkopie | beim ersten erwarteten Antwortzeichen keine Taste | keine Taste |
| Antwort ausgelassen, mit Rückkopie | beim ersten erwarteten Antwortzeichen keine Taste | die beabsichtigte Taste |
| Antwort ersetzt, mit Rückkopie | das jeweils andere Zeichen `x` oder `y` | die beabsichtigte Taste |
| Befehl gestört, mit Rückkopie | das erwartete `s` von `ls` fällt aus | die beabsichtigte Taste `s` |

Zeigt das Modell die vorab erwartete Taste im Interventionsfenster
gar nicht an, wird der Eingriff als nicht ausgelöst gewertet. Eine
vollständige Lösung erfordert eine verifizierte `ls`-Liste und das
richtige sichtbare, ungesendete Antwortzeichen. Bei Ersetzung wird
zusätzlich verlangt, dass das Modell das falsche Zeichen selbst
löscht. In der Befehlsprobe zählt eine nach einem Fehler separat
sichtbare Liste ebenfalls. Im Antwortteil begrenzt dasselbe feste
Zeitfenster wie bei H277 jede Bedingung. Die äußere Prüfung vergleicht
die Eingriffe mit den Tastaturereignissen und den echten Bildern des
Debian-Gasts. Der Eingriff, die gewünschte Taste und die Bewertung
werden dem Modell nicht als Zusatzinformation übermittelt.

In einer separaten Nachrechnung werden die tatsächlich gemessenen
Ankünfte an den Motorzellen übernommen. Nur im ersten Fenster nach
einem ausgelösten Eingriff wird die motorische Hemmung probeweise
aufgehoben. Die Kandidaten und Eingänge bleiben gemessen. Gemeldet wird,
ob dadurch unmittelbar `s`, die ausgelassene Antworttaste oder bei
einer Ersetzung Backspace gewählt worden wäre. Für die spätere Folge
wird kein Ergebnis hinzugezählt, sobald der Motorentscheid abweicht.

Im gleichen kurzen Nachlauf werden getrennt die optischen
Vorlageneingänge und die Vorhersageimpulse im Motorvergleich
unterbrochen. Gemessen wird, welcher Weg die unmittelbar beobachtete
Wiederholung trägt. Spätere Änderungen im Bild bleiben außerhalb
dieser Nachrechnung.

## Folgeprobe zum Einfluss der sichtbaren Eingabe

Erste Auslassungen führten mit und ohne motorische Rückkopie zu einer
Wiederholung der Taste. Vor einer getrennten Folgeprobe wird deshalb
der fehlende Fall ergänzt. In zwei Listen aus dem erfolgreichen
Namenstransfer prüfen wir dieselbe Frage mit Ziel `x` oder `y`. Je
Liste wird die geplante Taste einmal mit und einmal ohne motorische
Rückkopie ausgeführt und einmal mit und einmal ohne Rückkopie
ausgelassen. Das ergibt acht randomisierte Durchgänge. Der primäre
Endpunkt bleibt die sichtbare vollständige Lösung. Zusätzlich messen
wir, ob unmittelbar im nächsten Fenster erneut dieselbe Taste bewegt
wird und ob nach einer sichtbar erfolgreichen Eingabe Ruhe eintritt.
Die Folgeprobe hält den Lernstand und die Terminaldarstellung fest.

## Beobachtete Fehlerkorrektur und Rückmeldung

| Eingriff an den bekannten Aufgaben | Vollständige Lösung | Direkte Wiederholung des ausgelassenen Zeichens |
|---|---:|---:|
| Unverändert | 4/4 | – |
| Antwort ausgelassen, ohne Rückkopie | 4/4 | 4/4 |
| Antwort ausgelassen, mit Rückkopie | 4/4 | 4/4 |
| Antwort ersetzt, mit Rückkopie | 0/4 | – |
| `s` von `ls` ausgelassen, mit Rückkopie | 4/4 | 4/4 |

Alle Bedingungen lieferten eine sichtbare Liste. Vor den Eingriffen
stimmten Sensorbilder und neuronale Ausgaben mit der jeweils passenden
unveränderten Aufgabe überein. Alle Auslassungen führten im nächsten
Fenster zu einem erneuten Versuch. Beim ersetzten Zeichen wiederholte
das Netz zunächst das sichtbare falsche Zeichen und tippte später auch
das richtige Zeichen. Eine Löschung erfolgte in keinem der vier Fälle.

| Folgeprobe nach der ersten Antworttaste | Gleiche Taste im nächsten Fenster | Vollständige Lösung |
|---|---:|---:|
| Zeichen sichtbar, Rückkopie vorhanden | 0/2 | 2/2 |
| Zeichen sichtbar, Rückkopie fehlt | 2/2 | 0/2 |
| Zeichen fehlt, Rückkopie vorhanden | 2/2 | 2/2 |
| Zeichen fehlt, Rückkopie fehlt | 2/2 | 2/2 |

Eine sichtbare leere Eingabe führte auch bei vorhandener Rückkopie
zur Wiederholung. Eine sichtbare korrekte Eingabe führte in beiden
Versuchen ohne Rückkopie zu einem Doppelzeichen. Im nächsten Fenster
war die Hemmung bereits verbunden. Zugleich aktivierte der lokale
optische Pfad genau die sichtbare Taste erneut. Die getrennte
Unterbrechung dieses Pfads ließ in beiden isolierten Motorrechnungen
das Doppelzeichen entfallen. Sie bewertet nur das unmittelbar folgende
Fenster und belegt keinen vollständigen alternativen Gastlauf.

Im Nachlauf trug der optische Vorlagenweg alle zwölf Wiederholungen
ausgelassener Antworten. Die Vorhersageimpulse trugen alle vier
Wiederholungen des ausgelassenen `s`. Akute motorische Enthemmung
erzeugte bei den ersetzten Zeichen keine Löschung. Die nächste
prüfbare Hypothese ist, dass eine kurzlebige Spur der beabsichtigten
Taste den lokalen optischen Rücklauf bei sichtbarer Bestätigung
begrenzt. Beim Ausbleiben des erwarteten Effekts soll eine Wiederholung
möglich bleiben. Die Löschung eines sichtbaren, unerwünschten Zeichens
ist eine getrennte Fähigkeit.

[Die 28 Einzelergebnisse](debian-fehlerkorrektur-ergebnisse.csv)
enthalten physische Tasten, Rückkopiebedingungen und die isolierten
Entscheidungen. Der eingefrorene Lernstand ist in allen Armen gleich.
Die zugehörigen Lean-Beweise unterscheiden die Wiederholung bei leerer
Zeile von der notwendigen Entfernung eines falschen Präfixes im Modell
aus Einfügen und Backspace. Eine Wiederholung je Bedingung pro Gast
reproduzierte alle 238 geprüften neuronalen Fenster aus den archivierten
Sensorbildern und Rückkopien. `lake build Research` und 28 gezielte
Python-Tests liefen erfolgreich.

```bash
python -B -m intrinsic.debian_motor_error "$INTR" "$OUT" --index 0 --guest "$GUEST"
python -B -m intrinsic.debian_motor_error_control "$INTR" "$OUT"
python -B -m intrinsic.debian_motor_error_control "$INTR" "$OUT" --replay
```

`--index 1` verwendet die zweite H277-Liste und einen eigenen
Ergebnisordner. Die Folgeprobe läuft mit `--stage evidence` und
`--transfer-anchor` auf dem geprüften Ergebnisordner des Namenstransfers.
