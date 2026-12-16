# LR-0090-A · Vorabplan zur lateralen Hemmung

## Gewebe und Kontrollen

Ausgangspunkt ist das adaptive Relay aus LR-0089 mit festem
Brückengewichtsfaktor 1,5. Alle Arme haben 1.248 Zellen und 3.456
aktive Synapsen. Vier sensorische Orte derselben Farbe und
desselben Vorzeichens teilen sich jeweils eine hemmende Zelle.
Deren Erregung stammt unverändert aus Sensorik, Relay und
Empfänger. Alle positiven Kanten, Schwellenregeln und Positionen
bleiben gleich. Die Gewichte bleiben während der Messung fest.

Wir permutieren ausschließlich die Ziele der hemmenden Kanten
in Relay und Empfänger. In der Kontrolle gehen sie in den
eigenen 2 × 2-Pool zurück. Die laterale Hemmung erreicht den
horizontal gepaarten Pool mit zwei oder vier Feldern Versatz.
Für jede Zeile wird per XOR 2 beziehungsweise XOR 4 getauscht.
Zu- und Abgangszahlen bleiben für jede einzelne Zelle erhalten.
Die Geometrie verursacht bei entfernten Zielen zusätzliche
Dämpfung. Der nominale Kontaktbetrag wird je Kante entsprechend
kompensiert. Bei gleicher Stärkestufe gilt pro gepaartem
Kontakt derselbe anfängliche Ankunftsbetrag bis zur
Gleitkommagenauigkeit. Die Summe nominaler Beträge darf bei
der Kompensation variieren. Die real eintreffenden Beträge
und Spikezahlen werden als Ergebnis gemessen.

In einem vollständigen Raster werden der eigene, der nahe
und der weiter entfernte Pool je mit den Faktoren 0,4, 1,0
und 1,8 des LR-0089-Betrags sowie mit 180 oder 1.380 µs
Hemmverzögerung untersucht. Der Effekt lateraler Hemmung
wird jeweils mit dem eigenen Pool bei gleicher Stärke und
Laufzeit verglichen. Die unveränderte Poolhemmung 1,0 bei
180 µs bildet eine zusätzliche Referenz. Die Hauptproben
beginnen aus Ruhe. Der gemeinsame Hintergrund beginnt bei
allen Varianten gleichzeitig. Das trennt die unmittelbare
Wirkung von unterschiedlichen Vorgeschichten beim Einlaufen.

## Eingänge und Proben

Die LR-0088-Rezeptoren und die LR-0089-Kontrastkodierung
übertragen dieselben RGB-Felder als ON- und OFF-Spikes.
Eine geringere Pulsdosis bildet schwache Signale ab. Der
schwache Arm behält nur zwei der acht möglichen Pulslagen.
Jede für beide Dosen aktive Eingangsadresse kommt bereits
in der ersten erhaltenen Pulslage vor. Gemessen wird in
ruhigen Bedingungen und mit einer starken, aus derselben
Belegung gezogenen Hintergrundfolge. Ein Bild ohne
Merkmalspulse dient zum Abgleich der Hintergrundantwort.

Das synthetische Hauptmaterial besteht aus vier ähnlichen
Zuständen pro Familie. Sie teilen 15 farbige Felder. Ein
zusätzliches Feld wechselt den Ort. Jedes RGB-Feld umfasst
8 × 8 Pixel. Referenz und Probe unterscheiden sich durch zwei
weitere schwächere, allein in der Probe sichtbare Felder.
Die Probe soll dieselbe geometrische Variante der entscheidenden
Stelle erkennen lassen. Die Referenzen enthalten sämtliche
Vergleichszustände. Die Belegung beeinflusst die Reize, nie
eine Lernregel oder die Wahl von Synapsen.

Die Auswahlserie kreuzt Netzstarts 90001–90003 mit
Belegungen 9011–9013. Die Bestätigung kreuzt neue Netzstarts
90011–90016 mit neuen Belegungen 9021–9026. Zusätzlich
werden vier frische isolierte Debian-Gäste mit Seeds
90081–90084 aufgenommen. Je Gast gibt es sechs bekannte
Zustände, je eine Referenz und eine Aufnahme mit anderer
Zeigerposition. Die Debian-Auswertung tritt erst in der
Bestätigung auf und benutzt Replay ohne motorische Steuerung.

## Getrennte Endpunkte

Der externe Beobachter vergleicht Spikezahlen je Zelle und
2-ms-Zeitabschnitt in einem festen Fenster von 10 ms an Bank O.
Eine Probe gilt nur bei eigener eindeutiger Rangführung
(Abstand größer als 10⁻⁶) und vollständigem, aktivem
Referenzsatz als richtiger Abruf. Bei Stille oder fehlender
Referenz gilt sie als Fehlschlag. Die Marge zwischen Eigenwert
und größtem Fremdwert erhält dann den schlechtesten Wert −2.
Die Regel verhindert einen Vorteil durch das Verstummen von
Vergleichsmustern. Eigen- und Fremdähnlichkeit, Stille und
Resultate an der alten Grenze 0,85 werden separat erfasst.

Ein schwacher Probegegenstand hat eine nachweisbare Wirkung,
wenn seine Ausgabe in mindestens einer Zelle und einem Zeitbin
von der Ausgabe bei bloßem Hintergrund abweicht. Die
Unterscheidbarkeit dieser Differenzantwort, die
Eingangstrefferquote, die Empfänger-Spikezahl und die
Antwortlatenz dienen als getrennte Diagnostik.

Der primäre Effekt ist die Änderung der mittleren Abrufmarge
bei schwachen Proben mit Hintergrund gegenüber dem eigenen
Pool derselben Stärke und Laufzeit. Technisches Ziel sind
mindestens +0,01 Marge und im Bestätigungsdatensatz eine
untere gepaarte 95%-Grenze über null. Gegenüber beiden
Kontrollarmen dürfen die Quoten für richtige schwache Abrufe
und nachweisbare schwache Wirkung um höchstens fünf
Prozentpunkte zurückgehen und Stille darf um höchstens fünf
Punkte zunehmen. Das gilt mit und ohne Hintergrund. Starke
Abrufe unter Hintergrund dürfen ebenfalls um höchstens fünf
Punkte zurückgehen. Der Eingang muss im primären Vergleich
mindestens 90 % richtige Abrufe zulassen. Die Belegungs- und
Netzachsen werden gepaart und getrennt resampelt. In der Bestätigung
müssen auch die jeweiligen einseitig relevanten Grenzen des
gepaarten 95%-Intervalls innerhalb der Verlusttoleranz liegen.
Für die Auswahlserie gelten die Punktschätzungen.

Für die Bestätigung wird unter den lateralen Armen derjenige
mit dem höchsten mittleren primären Margengewinn unter den
beschriebenen Schutzgrenzen ausgewählt. Falls kein Arm die
Schutzgrenzen erfüllt, wird der mit dem höchsten Gewinn als
Diagnosevariante weiter geprüft und die Auswahlserie als
verfehlt ausgewiesen. Gleiche Gewinne werden mit kleinerem
Versatz, geringerer Stärke und früherer Laufzeit aufgelöst.
Die Bestätigung benutzt nur diese Variante, die gleich
dosierte Kontrolle und die ursprüngliche Kontrolle. Alle
18 Effekte der Auswahlserie werden unabhängig davon berichtet.

## Lokale Gegenprobe

Eine zusätzliche Kontrastprobe reizt eine Empfängeradresse
A isoliert schwach. Dazu kommt bei anderen Durchgängen
ein früher starker Reiz in dem Pool, der A in der gewählten
lateralen Variante hemmen kann, oder in einem gleich weit
entfernten Pool ohne diese Kante. Die Pulsmengen der
beiden starken Reize sind gleich. Verglichen wird die
Änderung der R- und O-Spikes an Adresse A. Jeder Arm und
Durchgang beginnt aus Ruhe. Diese geometrisch festgelegte
Messung überprüft den lokalen Eingriff und ist kein
Klassifikator.
