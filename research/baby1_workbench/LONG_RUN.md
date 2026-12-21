# Baby-1 über eine Stunde Modellzeit

Der erste Langzeitvergleich verwendet Seed 90601 und
drei Offline-Gäste mit Losregel und lokalen Lernregeln,
eingefrorenen Gewichten beziehungsweise Zufallsaktionen.
Alle drei Arme verwenden dieselben Funktionen und
dieselbe Folge von Ausgangspositionen. Ein zweiter
Startsamen (90602) wiederholt den Vergleich mit
identischem Modellzeitbudget und denselben Armen.
Die Reihenfolge
läuft in Blöcken zu 8.333 Schritten. Der Positionswechsel
ist Teil des kontrollierten Versuchsablaufs.

| Messpunkt | Schritte | Modellzeit |
| --- | ---: | ---: |
| Exploration | 25.000 | 10 Minuten |
| Wiederverwendung | 150.000 | 1 Stunde |

Ein Schritt entspricht 24 ms Modellzeit. Jeder Arm
speichert alle 2.500 Schritte, also je Minute Modellzeit,
einen gemeinsamen VM- und Modellcheckpoint. Das Journal
bleibt über die Checkpoints hinweg erhalten. Die zwei
Checkpoint-Slots werden abwechselnd überschrieben.

Die Auswertung erfasst sichtbare Funktionsaufrufe und
erneute Aufrufe von Funktionen aus den ersten drei
Blöcken. Die Grenze dieser Blöcke liegt bei Schritt
24.999. Wiederholte Aufrufe können auch zufällig entstehen.
Ein Vorteil muss sich deshalb im Vergleich mit den
Kontrollarmen zeigen. Zielgerichtete Wiederverwendung
erfordert zusätzlich Aufgaben mit definierten Wirkungen.
Die Phasen über sechs und 24 Stunden sowie weitere Seeds
gehören zur anschließenden Auswertung.

## Reproduktion

Aus `research` ausführen. Für alle Arme denselben
nativen Host verwenden. Das Journal hält den Hash des
Hosts und der VM-Komponenten fest. Private VM-Zustände
bleiben lokal. Diese Langläufe speichern die Bildhashes
im Journal ohne Vollbilder für ein natives Replay.

```sh
WORK=$(mktemp -d)
SEED=90601  # repeat with 90602
for arm in joint-tie-break frozen random; do
  python3 -B -m baby1_workbench.study "$WORK/$SEED-$arm" \
    --seed "$SEED" --arm "$arm" --block-steps 8333 \
    --steps 150000 --every 2500 >"$WORK/$arm.log" 2>&1 &
done
wait
```

Nach einer Unterbrechung denselben Aufruf für den
jeweiligen Arm mit `--resume` wiederholen, sobald ein
Checkpoint vorliegt und der bisherige Prozess beendet
ist. Mit `--summary` lässt sich für jeden Arm der letzte
committete Checkpoint auswerten. Die Prüfung umfasst
das Journal bis zu diesem Checkpoint und erzeugt kein
zusätzliches Archiv. Für einen vollständigen Export
steht `--audit PFAD` zur Verfügung.

Für einen Vergleich bei gleicher Modellzeit wählt
`--summary --at-step 25000` den Zehn-Minuten-Checkpoint,
sobald alle Arme ihn erreicht haben. Auch wenn ein neuerer
Checkpoint vorliegt, prüft die Auswertung das vollständige
committete Journal und gibt die Kennzahlen zum gewählten
Schritt aus. Die alten VM- und Modelldateien können durch
den Wechsel der Checkpoint-Slots bereits überschrieben sein.

## Erste Minute Modellzeit

Die Journale wurden für Seed 90601 auf demselben
committeten Stand von 2.500 Schritten geprüft.

| Arm | Warteaktionen | Bewegungsaktionen | Bewegungen ohne Positionsänderung am Rand | Klicks | Sichtbare Aufrufe |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 1 | 2.481 | 2.413 | 12 | 12 |
| Eingefroren | 2.069 | 430 | 403 | 1 | 1 |
| Zufall | 339 | 1.215 | 39 | 302 | 279 |

Der plastische Arm wählte 2.437-mal links. In 2.413
dieser Fälle befand sich der Zeiger bereits am linken
Rand. Die zwölf Klicks lösten jeweils eine sichtbare
Wirkung aus. Der Rückstand beim Funktionsaufruf fällt in
diesem Abschnitt daher vor allem bei der Aktionswahl auf.
Der eingefrorene Arm wählte überwiegend Warten und
ansonsten fast ausschließlich rechts. Diese Beobachtung
betrifft einen Seed und einen Abschnitt mit einer
Ausgangsposition. Sie trennt mögliche Ursachen im
visuellen Eingang, im Motorreadout und im lokalen Lernen
noch nicht.

Für eine gezielte Folgeprobe lässt sich ein einziges
Feedbacksignal vergleichen, das eine Bewegungsaktion
ohne Positionsänderung anzeigt. Die Kontrollarme,
Ausgangspositionen und lokalen Lernregeln können dabei
gleich bleiben. Als Messgrößen eignen sich die Rate
blockierter Bewegungen und die Zahl sichtbarer
Funktionsaufrufe je 2.500 Schritte. Die Prüfung
zielgerichteter Wiederverwendung bleibt eine eigene
Verhaltensmessung.

## Zweite Minute und Motorquoren

Nach 5.000 Schritten ist der plastische Arm weiter am
linken Rand. In der zweiten Minute wählte er in allen
2.500 Schritten links und erzielte keinen weiteren
Funktionsaufruf. In jedem dieser Schritte erreichte
ausschließlich die Linksgruppe das früheste Quorum.
Mindestens eine ausführbare Motoraktion erreichte
jeweils ein späteres Quorum innerhalb desselben
nativen Schritts. Ausführbar bedeutet hier, dass
die Aktion nach dem Bewegungsmodell am aktuellen
Zeigerstand nicht am Rand blockiert wäre. Die
Aussage betrifft die protokollierten Quoren,
während der Gast weiterhin die Linksaktion erhielt.

Auch in der ersten Minute war bei allen 2.413
blockierten Bewegungen eine ausführbare Aktion
unter den gemeldeten Quoren. Bei 2.411 davon war
die blockierte Gruppe allein zuerst. Eine andere
Losregel für Gleichstände hätte diese Entscheidungen
unverändert gelassen. Damit lässt sich in einer
kontrollierten Folgeprobe gezielt prüfen, ob eine
Entscheidung unter Berücksichtigung der ausführbaren
Quoren aus der Randblockade herausführt. Eine solche
Probe prüft die Aktionswahl und liefert für sich
keinen Nachweis erworbener Navigation.

Die Randprobe lässt sich mit `--arm joint-tie-break
--reachable-quorum` ausführen. Für den Vergleich der
ersten Modellminute gelten Seed 90601, Blocklänge
8.333 und Zielschritt 2.500. Die VM hält die Position
für die Prüfung bereit. Ist die native Entscheidung
blockiert, führt der Host das zeitlich früheste
ausführbare Quorum aus. Bei gleichem Zeitpunkt
entscheidet die feste Motorreihenfolge. Gibt es
keine ausführbare Alternative, wartet der Host.
Das Journal enthält die native und die ausgeführte
Aktion. Die Prüfung berechnet die Hostentscheidung
aus der protokollierten Positionsfolge und den
nativen Quoren erneut.

## Gepaarter Stand nach zwei Minuten

Alle drei Journale wurden mit `--summary --at-step 5000`
bis zum gemeinsamen Messpunkt ausgewertet.

| Arm | Sichtbare Aufrufe bis Schritt 2.500 | Weitere Aufrufe bis Schritt 5.000 | Verschiedene sichtbare Funktionen insgesamt |
| --- | ---: | ---: | ---: |
| Plastisch mit Losregel | 12 | 0 | 3 |
| Eingefroren | 1 | 0 | 1 |
| Zufall | 279 | 324 | 12 |

Die Vergleichsprobe zeigt für diesen Start, dass der
Rückstand im zweiten Abschnitt weiter wächst. Die
Zufallsauswahl interagiert mit allen zwölf Funktionen.
Daher ist die Funktionsvielfalt allein kein Nachweis
für Lernen. Schritt 5.000 liegt noch innerhalb des
ersten Positionsblocks und vor der Auswertung der
Wiederverwendung.

## Ergebnis der Randprobe nach 2.500 Schritten

Bei gleichem Seed und gleicher Modellzeit stiegen die
sichtbaren Aufrufe mit der Hostregel von 12 auf 34.
Die Anzahl verschiedener sichtbarer Funktionen blieb
bei drei. Blockierte Bewegungen sanken von 2.413 auf
null. Der Host griff 138-mal ein. Die Zufallsreferenz
erreichte im selben Zeitfenster 279 sichtbare Aufrufe
über zwölf Funktionen.

Alle 34 Aufrufe erfolgten in der ersten Hälfte. In den
letzten 1.250 Schritten wechselte der Zeiger nur noch
zwischen den Koordinaten (144, 386) und (176, 386).
Jede Position wurde 625-mal erreicht. Alle Entscheidungen
in diesem Abschnitt kamen direkt aus dem nativen
Motorreadout ohne Hosteingriff. Die Randregel beseitigt
in dieser Probe Stillstand am Rand, doch die native
Aktionswahl kann auch ohne blockierte Bewegung in
einer periodischen Folge verharren. Die Bewertung
weiterer Ansätze muss daher zusätzlich die Bewegung
über mehr als einen Schritt berücksichtigen.

Die Checkpoint-Auswertung misst auch die längste
ununterbrochene Folge, in der die protokollierte
Zeigerposition zwischen genau zwei verschiedenen
Punkten wechselt. Positionswechsel des Versuchsleiters
unterbrechen die Folge. Die Randprobe zeigt eine solche
Folge über 2.053 Schritte.

Im Langzeitlauf wurde der Zeiger nach Schritt 8.333
erstmals neu positioniert. Zwischen diesem Wechsel
und Schritt 10.000 erzielte der plastische Arm sechs
weitere sichtbare Aufrufe, der eingefrorene Arm vier.
Der plastische Arm blockierte in diesem Abschnitt
796-mal am Rand. Der eingefrorene Arm zeigte bis
Schritt 10.000 eine Folge von 1.644 alternierenden
Positionen ohne blockierte Bewegung im zweiten
Positionsblock. Die periodische Bewegung tritt damit
auch bei eingefrorenen Gewichten auf.

Am gemeinsamen Checkpoint bei Schritt 10.000
(vier Minuten Modellzeit) lagen die sichtbaren
Aufrufe bei 18 im plastischen Arm, fünf im
eingefrorenen Arm und 1.210 im Zufallsarm. Die
längste Folge alternierender Zeigerpositionen
umfasste 28, 1.644 beziehungsweise sieben Schritte.
Die Blockade des plastischen Arms äußerte sich
überwiegend als Stillstand am Rand, während der
eingefrorene Arm nach der ersten Neupositionierung
überwiegend zwischen zwei Punkten wechselte.

Bei Schritt 15.000 (sechs Minuten Modellzeit)
sind 18, fünf und 1.764 sichtbare Aufrufe für
plastisches Lernen, eingefrorene Gewichte und
Zufall protokolliert. Seit Schritt 10.000
erzielt nur die Zufallsreferenz weitere Aufrufe.
Die Pendelbewegung des eingefrorenen Arms blieb
über 6.644 aufeinanderfolgende Schritte bestehen.
Im plastischen Arm blockierten 11.476 von 15.000
Entscheidungen wegen einer Bewegung am Rand. Die Auswertung
betrifft weiterhin einen Seed. Der Zehn-Minuten-
Checkpoint ist der erste geplante Phasenendpunkt.

## Ausführbare Alternativen während der Pendelbewegung

Die Auswertung betrachtet die längste alternierende
Positionsfolge je Lauf. Die ersten zwei Schritte
bestimmen die beiden Positionen. Für jeden weiteren
Schritt prüft sie anhand der protokollierten Quoren,
ob eine Bewegung aus diesen beiden Positionen
heraus möglich gewesen wäre.

| Lauf | Länge der Folge | Geprüfte Schritte | Quorum für Bewegung aus der Folge | Klickquorum |
| --- | ---: | ---: | ---: | ---: |
| Randprobe mit Hostregel | 2.053 | 2.051 | 2.051 | 1.025 |
| Eingefroren bis Minute zehn | 8.310 | 8.308 | 8.308 | 4.154 |
| Plastisch bis Minute zehn | 28 | 26 | 26 | 26 |

In allen geprüften Schritten der längsten Folgen
lag eine Bewegungsalternative vor. Das Klickquorum
gibt zusätzlich an, dass die Klickgruppe die
Schwelle erreichte. Eine sichtbare Wirkung des
Klicks lässt sich aus dieser Schwelle allein
nicht ableiten. Die Auswertung rekonstruiert
Handlungsoptionen aus dem beobachteten Verlauf.
Ob eine alternative Wahl die Folgezustände
dauerhaft verändert, erfordert einen neuen Lauf.

Die Folgeprobe ergänzt zur Randregel die Option
`--avoid-position-cycle`. Nach vier Positionen
in der Folge A–B–A–B greift sie nur ein, wenn die
nächste Entscheidung wieder nach A führen würde
und ein Bewegungsquorum aus beiden Positionen
hinaus verfügbar ist. Sie verwendet das früheste
dieser Quoren. Der Checkpoint speichert die
letzten vier Positionen. Beim Positionswechsel
durch das Versuchsprotokoll beginnt die Erkennung
von vorn. Die Auditfunktion berechnet die
Entscheidungen und den gespeicherten Verlauf
aus dem Journal erneut.

Der Lauf mit Seed 90601 ist auf 2.500 Schritte
ausgelegt. Er startet nach Schritt 1.250 aus VM-
und Modellcheckpoint neu. Vergleichswert ist die
abgeschlossene 2.500-Schritte-Randprobe ohne
Pendelerkennung. Die Probe prüft eine Intervention
des Hosts. Die lokale Lernregel bleibt gleich.

Am Zwischencheckpoint bei Schritt 1.250 begrenzte
die Pendelregel die längste alternierende Folge
auf vier Schritte. Die Randprobe ohne Pendelregel
erreichte beim gleichen Schritt 803. Die zusätzliche
Regel führte 245 Ausweichbewegungen aus. Die Zahl
sichtbarer Funktionsaufrufe sank dabei von 34 auf
12, bei denselben drei sichtbaren Funktionen.
Beide Arme blieben frei von blockierten Bewegungen.
Der reduzierte Anteil an Pendelbewegungen brachte
in diesem Abschnitt keinen Vorteil beim
Funktionsaufruf. Der Lauf setzte anschließend
aus dem Zwischencheckpoint fort.

Die Pendelprobe erreichte den Endcheckpoint bei
Schritt 2.500 nach dem Neustart bei Schritt 1.250.
Die Prüfung bestätigte die Übergänge und die
gespeicherten Positionen. Der erste Eingang
nach der anfänglichen Neupositionierung war in
beiden Proben bildgleich.

| Merkmal nach 2.500 Schritten | Randregel | Rand- und Pendelregel |
| --- | ---: | ---: |
| Längste alternierende Positionsfolge | 2.053 | 4 |
| Verschiedene Zeigerpositionen | 58 | 74 |
| Verschiedene Zeigerpositionen in der zweiten Hälfte | 2 | 17 |
| Sichtbare Funktionsaufrufe | 34 | 12 |
| Verschiedene sichtbare Funktionen | 3 | 3 |
| Eingriffe des Hosts | 138 | 690 |

Von den 690 Eingriffen der kombinierten Regel
betrafen 516 den Ausstieg aus einer Pendelfolge.
In der zweiten Hälfte kam es in beiden Armen
zu keinem weiteren sichtbaren Funktionsaufruf.
Die Bewegungsvielfalt stieg, ohne dass mehr
Funktionen erreicht oder häufiger ausgelöst
wurden. Der Befund betrifft einen Netzstart.

## Erster gemeinsamer Zehn-Minuten-Checkpoint

Für Seed 90601 liegen alle drei geprüften
Checkpoints bei Schritt 25.000 vor.

| Arm | Sichtbare Aufrufe | Verschiedene sichtbare Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Plastisch mit Losregel | 19 | 4 | 20.593 |
| Eingefroren | 36 | 5 | 5.478 |
| Zufall | 2.933 | 12 | 476 |

Die plastische Variante liegt bei sichtbaren
Funktionsaufrufen in dieser Explorationsphase
hinter beiden Kontrollen. Der Checkpoint enthält
bereits den ersten Schritt nach den drei
Explorationsblöcken. Einen dort erneut sichtbaren
Aufruf wertet die Zehn-Minuten-Tabelle als
Funktionsaufruf. Ein einzelner Schritt am
Phasenübergang belegt keine gezielte
Wiederverwendung. Der einstündige Vergleich und
die Wiederholung mit Seed 90602 laufen weiter.

## Zwei Starts nach zwei Minuten Modellzeit

Alle sechs Checkpoints bei Schritt 5.000 wurden
mit denselben Regeln ausgewertet.

| Seed | Aufrufe plastisch | Aufrufe eingefroren | Aufrufe Zufall | Blockierte Entscheidungen plastisch |
| --- | ---: | ---: | ---: | ---: |
| 90601 | 12 | 1 | 603 | 4.913 |
| 90602 | 1 | 0 | 641 | 4.951 |

Die Randblockade tritt früh in beiden plastischen
Starts auf. Bei Seed 90602 war die einzige sichtbar
genutzte Funktion Schreiben. Der eingefrorene Start
hatte keine blockierte Bewegung und keinen
sichtbaren Funktionsaufruf. Dies spricht dafür,
Bewegungsblockaden und Funktionswahl getrennt
zu messen. Die Ergebnisse liegen noch vor dem
ersten geplanten Positionswechsel.

## Unterbrechung durch schwarzes Gastbild

Der plastische Arm von Seed 90601 scheiterte nach
dem gesicherten Schritt 32.500 wiederholt an der
Oberflächenprüfung. Zwei Fortsetzungen endeten
jeweils nach Schritt 32.847. Eine dieser
Fortsetzungen archivierte das Bild, an dem
die Prüfung scheiterte. Es war ein gültiges
PPM-Bild mit 1.280 × 800 Pixeln, sämtliche Pixel
waren schwarz. Der letzte gültige Bildhash war
über die blockierten Rechtsbewegungen hinweg
gleich geblieben.

Die VM erhielt nach der fehlgeschlagenen
Oberflächenprüfung keine weitere Aktion.
Der gültige Checkpoint umfasst weiterhin
32.500 Schritte beziehungsweise 13 Minuten
Modellzeit. Die ungesicherten Schritte
fließen nicht in die Versuchsstatistik ein.
Ein Bildschirmausfall ist damit belegt.
Ob der X-Server, ein Energiesparmechanismus
oder ein anderer Prozess den Ausfall auslöst,
bleibt offen.

Im zweiten plastischen Start (Seed 90602)
trat dieselbe fehlgeschlagene Oberflächenprüfung
rund 606 Sekunden nach der letzten wirksamen
Eingabe auf. Der letzte gesicherte Schritt
ist 5.000. Im ersten Start betrug der gemessene
Abstand rund 607 Sekunden.

Zwei getrennte Offline-Gäste wurden danach
ohne Eingaben beobachtet. Ein Gast verwendete
die ursprüngliche Konfiguration. Im anderen
wurden der X11-Bildschirmschoner und DPMS
mit `xset` deaktiviert. Beide lieferten bei
Sekunde 590 eine gültige Oberfläche und bei
Sekunde 600 keine gültige Oberfläche mehr.
Die Änderung allein reicht daher für den
Langzeitlauf nicht aus. Das Paketmanifest
des Debian-Live-Abbilds enthält Light Locker.
Ein weiterer isolierter Test prüft dessen
Autostart als zusätzliche Einflussgröße.

Der isolierte Gast mit zusätzlich deaktiviertem
Light-Locker-Autostart lieferte bei Sekunde 590
ein gültiges Bild und scheiterte bei Sekunde 600.
Die kombinierte Änderung behebt den Ausfall
damit ebenfalls nicht. Im verwendeten
Debian-Live-Abbild wurde die Startdatei
`etc/xdg/autostart/xfce4-power-manager.desktop`
nachgewiesen. Ein neuer Versuch deaktiviert
zusätzlich diesen Gast-Autostart. Er prüft die
Oberfläche sowohl ohne Eingaben als auch bei
einem frischen plastischen Lauf. Die alten
Checkpoints gehören weiterhin zur ursprünglichen
Gastkonfiguration.

## Gast ohne automatische Bildschirmabschaltung

Der Gast mit zusätzlich deaktiviertem Xfce Power
Manager prüfte die GTK-Oberfläche ohne Eingaben
alle zehn Sekunden. Er lieferte auch bei Sekunde
630 gültige Bilder. Die drei vorherigen Varianten
hatten die Oberfläche bei Sekunde 600 verloren.
Die Änderung besteht aus den X11-Einstellungen im
Gastprozess und zwei deaktivierten Autostart-
Einträgen im privaten Live-Abbild. Die Prüfung
der aktiven Oberfläche vor jeder Eingabe gilt
weiterhin.

Diese Gastkonfiguration liegt auf einem separaten
Branch. Der neue Vergleich mit Seed 90602 beginnt
für alle Arme mit frischen Gästen. Der plastische
Arm hat seinen Checkpoint nach 5.000 Schritten
geprüft, die Kontrollarme starten danach auf
derselben Gastkonfiguration. Ergebnisse aus
früheren Gästen bleiben als eigene Läufe erhalten.

Der Leerlauftest lieferte bis zum Endpunkt bei
Sekunde 660 gültige Bilder. Der plastische
Lauf speicherte Schritt 7.500 und überschritt
damit Schritt 7.274, an dem der frühere Lauf
mit Seed 90602 angehalten hatte.

Der erste gemeinsame Checkpoint der drei
frischen Gäste liegt bei Schritt 2.500.
Der Bericht prüfte die gemeinsame Gastkonfiguration,
das identische Startbild, den Netzbestand
und die drei committeten Journale.

| Arm | Sichtbare Aufrufe | Blockierte Bewegungen |
| --- | ---: | ---: |
| Plastisch mit Losregel | 1 | 2.451 |
| Eingefroren | 0 | 0 |
| Zufall | 318 | 36 |

Die Änderung verbessert die Verfügbarkeit der
Umgebung. Die frühe Randblockade des plastischen
Arms bleibt bei dieser Konfiguration messbar.

## Erster Positionswechsel im neuen Gast

Der geprüfte gemeinsame Stand bei Schritt
10.000 liegt nach dem Positionswechsel bei
Schritt 8.333. Der plastische Arm nutzte
vor dem Wechsel Schreiben und danach Licht
und Zeichnen. Insgesamt erreichte er acht
sichtbare Aufrufe. Die Zufallsreferenz
erreichte 1.269 Aufrufe über alle zwölf
Funktionen. Der eingefrorene Arm blieb
bei null Aufrufen. Die blockierten
Bewegungen betrugen 8.541, 283 und 824.

Der Zufallsarm stellte 56-mal eine Notiz
wieder her. Kein Arm führte die vollständige
Folge bis zum Senden einer wiederhergestellten
Notiz aus. Diese Messung prüft die Reaktion
auf die erste neue Ausgangsposition.
Sie liegt vor der vorgesehenen Prüfung
gezielter Wiederverwendung.
