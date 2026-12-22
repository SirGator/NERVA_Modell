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
Schritt aus.

Der gepaarte Bericht kann mit `--from-step` zusätzlich
ein Intervall nach einem früheren gesicherten Checkpoint
ausweisen. Er zählt sichtbare Nutzungen je Funktion,
erstmals und bereits vorher beobachtete Funktionen,
Aktionen und blockierte Bewegungen. Die Intervallgrenze
liegt direkt nach dem angegebenen Schritt.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --from-step 25000 --at-step 150000 \
  --motor-adaptation --include-controls
```

Die Intervallauswertung bei Schritt 10.000 bis 15.000
zählte für die Motoranpassung acht sichtbare Aufrufe,
alle für Farbe. Die Zufallskontrolle erreichte 593
Aufrufe über zehn zuvor beobachtete Funktionen. Diese
Zählung erfasst erneute Aufrufe im gewählten Intervall.
Die zielgerichtete Wiederverwendung ist separat zu
prüfen.
 Die alten VM- und Modelldateien können durch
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

Der gemeinsame Messpunkt eines Seeds lässt sich
per `checkpoint_report` prüfen. Der Bericht
akzeptiert nur die drei erwarteten Arme mit
derselben Gastkonfiguration und demselben
Startbild und Netzbestand. Er prüft die
committeten Journale und gibt je Arm die
Kennzahlen zum gewählten Schritt aus.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" --seed 90601 --at-step 25000
```

## Lokale Rückmeldung über eine blockierte Bewegung

Der native plastische Host verarbeitet pro Schritt
das Gastbild. Die bisherige Eingabe enthält
keinen eigenen Messwert für blockierte Bewegungen.
In einer gepaarten Probe übermittelt
`--motor-feedback` deshalb nach jeder quittierten
Blockade deren Bewegungsrichtung. Der native Host
plant einen hemmenden Eingang von −0,5 pro Zelle
in der betroffenen Motorgruppe bei Beginn
des nächsten Modellschritts. Die aktive Gruppe
des nächsten Schritts wird weiterhin aus den
nativen Quoren bestimmt. Es gibt keine
Positions- oder Quorumfilterung durch den Host.

Die ausstehende Rückmeldung liegt im Ereignisplan
des gemeinsamen Modellkerns und wird mit dem
Modellcheckpoint gespeichert. Das VM-Journal
verknüpft den Impuls mit der blockierten
Bewegung. Das Replay stellt ihn an derselben
Stelle wieder her. Der Vergleich nutzt Seed
90602, denselben nativen Build und die Gastdateien
des Branches `sensory-long-run-display`. Beide
Arme führen 2.500 Schritte aus. Der Rückmeldearm
setzt nach Schritt 1.250 aus einem Checkpoint fort.

## Zwischenstand der nativen Motorrückmeldung

Beide Arme starteten mit demselben Bildhash
und derselben ersten blockierten Bewegung
bei Schritt 35. Nach 1.250 geprüften Schritten
reduzierte die Rückmeldung die Zahl
blockierter Bewegungen von 1.201 auf 139.
Sichtbare Funktionsaufrufe stiegen von eins
auf 213. Der Host änderte keine der
nativen Entscheidungen.

Alle 213 sichtbaren Aufrufe betrafen
Schreiben. Das Modell klickte mit
Rückmeldung 331-mal auf Schreiben und
einmal auf Lesen. Der Aufruf von Lesen
hatte keine sichtbare Wirkung. Die Probe
zeigt damit mehr Interaktion mit einer
einzelnen Funktion. Die Zahl verschiedener
sichtbar genutzter Funktionen blieb bei
eins. Der Rückmeldearm setzte nach dem
geprüften Checkpoint bei Schritt 1.250
fort.

## Erste Modellminute mit nativer Motorrückmeldung

| Arm | Schritte | Blockierte Bewegungen | Sichtbare Aufrufe | Verschiedene sichtbare Funktionen |
| --- | ---: | ---: | ---: | ---: |
| Ohne Rückmeldung | 2.500 | 2.451 | 1 | 1 |
| Mit Rückmeldung | 2.500 | 276 | 430 | 1 |

Das Audit prüfte den Neustart des Rückmeldearms
nach Schritt 1.250 sowie alle 276 quittierten
Rückmeldungen. Kein Hostfilter ersetzte eine
native Aktion. Der einzige sichtbar genutzte
Funktionsbereich blieb Schreiben. Die höhere
Zahl von Aufrufen belegt deshalb keine höhere
Funktionsvielfalt.

Beide Arme setzen ihre geprüften Checkpoints bei
Schritt 2.500 bis Schritt 150.000 fort. Sie
verwenden dieselbe Folge von Ausgangspositionen,
denselben nativen Build und dieselbe
Gastkonfiguration wie in der ersten Minute.
Der Zehn-Minuten-Vergleich erfasst, ob die
Rückmeldung auch über Positionswechsel hinweg
mehrere sichtbare Funktionen erschließt.

## Zusammenhängende Bedienfolgen

Das Journal rekonstruiert Texteingabe, Löschen,
Speichern und Laden aus den bestätigten
Gastaktionen. Ein Ladevorgang zählt, wenn
er einen zuvor gespeicherten Text wiederherstellt,
der vom aktuellen Text abweicht. Ein vollständiger
Ablauf zählt erst, wenn der Gast diesen
wiederhergestellten Text anschließend tatsächlich
sendet, ohne dass das Modell ihn in der Zwischenzeit
bearbeitet oder neu speichert. Der Sendebeleg
enthält den genauen Text und wird gegen den
rekonstruierten Zustand geprüft.

Bei Seed 90601 nach 25.000 Schritten zählte
das Audit 165 Wiederherstellungen und einen
vollständigen Ablauf im Zufallsarm. Beide
neuronalen Arme erreichten null. Bei Seed
90602 unter der neuen Gastkonfiguration
zählte der Zufallsarm nach 7.500 Schritten
31 Wiederherstellungen und keinen vollständigen
Ablauf. Beide neuronalen Arme lagen bei null.
Auch in der Rückmeldeprobe gab es bis Schritt
2.500 in beiden Armen keine Wiederherstellung.
Der einzelne Ablauf im Zufallsarm zeigt, warum
die Messung eine Zufallsreferenz benötigt.
Die Auswertung erfasst beobachtete Abfolgen.
Eine vorgegebene Aufgabe mit einem Zieltext
ist Teil eines späteren Versuchs.

## Gepaarte Auswertung nach zwei und fünf Minuten

Für die Motorrückmeldung prüft derselbe Bericht jetzt das
gemeinsame Ausgangsbild, die Netzinventur und die Konfiguration.
Die Rückmeldung ist der einzige erlaubte Konfigurationsunterschied.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$FEEDBACK_STUDY" \
  --seed 90602 --at-step 5000 --motor-feedback
```

| Arm | Schritte | Blockierte Bewegungen | Sichtbare Aufrufe | Verschiedene sichtbare Funktionen |
| --- | ---: | ---: | ---: | ---: |
| Ohne Rückmeldung | 5.000 | 4.951 | 1 | 1 |
| Mit Rückmeldung | 5.000 | 548 | 894 | 1 |

In der zweiten Minute kamen mit Rückmeldung 464 sichtbare
Aufrufe hinzu. Alle 894 Aufrufe betrafen Schreiben. Beide
Arme hatten null Wiederherstellungen und null vollständige
Notizabläufe. Der Messpunkt liegt vor dem ersten Positionswechsel.

Der getrennte Dreiarmvergleich unter der neuen Gastkonfiguration
erreichte bei Seed 90602 einen gemeinsamen Checkpoint nach 12.500
Schritten. Der plastische Arm ohne Rückmeldung erzielte acht
sichtbare Aufrufe über drei Funktionen, der eingefrorene Arm
keinen und der Zufallsarm 1.557 über zwölf Funktionen. Im
Zufallsarm gab es 82 Wiederherstellungen. Ein vollständiger
Notizablauf wurde in diesem Zeitfenster in keinem Arm erfasst.

## Zieltext für eine vollständige Bedienfolge

`--note-target ab` zeigt dem Modell zu Beginn im
Nachrichtenfeld der Gastoberfläche die Aufgabe
„Speichern, lesen und senden: ab“. Als Ziel sind zwei
bis sechzehn Zeichen aus `a` und `b` möglich. Der
Modellprozess erhält die Aufgabe über den Bildsensor.
Die Gastquittung und der Bildwechsel werden im Journal
verknüpft. Beim Fortsetzen bleibt die Nachricht im
gespeicherten Gastzustand bestehen.

Die Auswertung unterscheidet zwei Ergebnisse.
`target_posts` zählt alle bestätigten Sendungen des
exakten Zieltexts. `target_restored_posts` zählt
davon nur Sendungen, bei denen zuvor ein abweichender
Eingabetext durch Laden der gespeicherten Notiz
korrigiert wurde und das Modell den Text bis zum
Senden nicht mehr bearbeitet oder neu speichert.
So lassen sich direkt getippte Antworten von
vollständigen Bedienfolgen unterscheiden. Unter
derselben Aufgabe werden plastischer, eingefrorener
und zufälliger Arm verglichen.

```sh
for arm in joint-tie-break frozen random; do
  python3 -B -m baby1_workbench.study "$WORK/90602-$arm" \
    --seed 90602 --arm "$arm" --note-target ab \
    --block-steps 8333 --steps 150000 --every 2500
done
python3 -B -m baby1_workbench.checkpoint_report "$WORK" --seed 90602 --at-step 150000
```

Der Abschlussnachweis erfordert einen Vorteil über die
Zufallsreferenz. Derselbe Zieltext in allen Armen hält
die optische Aufgabe konstant. Weitere Zieltexte müssen
in eigenen gepaarten Durchläufen geprüft werden.

Der VM-Funktionstest mit Seed 90602 und Ziel `ab` erreichte
in allen drei Armen den 24-Schritte-Checkpoint. Der
plastische Arm startete nach Schritt 12 neu. Das Audit
bestätigte den gemeinsamen Aufgabenstart und den Zieltext
in allen drei Journalen. Alle Arme erzielten null
Zielsendungen. Die Probe belegt die Funktionsfähigkeit
des Versuchsaufbaus. Der längere Vergleich startet mit
25.000 Schritten pro Arm und Positionsblöcken zu 8.333
Schritten. Die drei Gäste laufen dafür nacheinander.

## Funktionsvielfalt nach dem ersten Positionswechsel

Am gemeinsamen Messpunkt nach 12.500 Schritten (fünf
Minuten Modellzeit) hatte der Arm mit Motorrückmeldung
1.518 sichtbare Aufrufe, weiterhin ausschließlich
Schreiben. Der Arm ohne Rückmeldung erzielte acht
Aufrufe über Schreiben, Licht und Zeichnen.
Blockierte Bewegungen sanken mit Rückmeldung von
8.918 auf 1.716. Beide Arme hatten null bestätigte
Wiederherstellungen und null vollständige Notizabläufe.
Die erhöhte Interaktion blieb in diesem Seed auch
über den ersten Positionswechsel auf eine Funktion
konzentriert.

Der getrennte Dreiarmvergleich unter der neuen
Gastkonfiguration wurde nach 20.000 Schritten (acht
Minuten Modellzeit) geprüft. Der plastische Arm blieb
bei acht sichtbaren Aufrufen über drei Funktionen.
Der eingefrorene Arm blieb bei null. Der Zufallsarm
erzielte 2.462 sichtbare Aufrufe über zwölf Funktionen
und 84 Wiederherstellungen. Keiner der drei Arme
vollendete einen Notizablauf in diesem Zeitfenster.

## Auflösung des Zieltexts im Bildsensor

Eine getrennte VM-Probe hielt den Zeiger auf der
ersten Ausgangsposition (340, 194) fest und erfasste
stabile RGB-Bilder mit leerer Nachricht sowie den
Zieltexten `ab`, `ba`, `aa` und `bb`. Eine
erneute Anzeige von `ab` ergab dasselbe RGB-Bild.
Die aufgezeichneten Bilder wurden mit der Rust-Funktion
`transduce` des nativen Modells ausgewertet, einschließlich
der 8-mal-8-RGB-Mittelung, Kontrastschwellen und
Impulszeiten.

| Bildpaar | Unterschiedliche Ereignisse (Zeit, Adresse) | Unterschiedliche aktive Adressen |
| --- | ---: | ---: |
| Leere Nachricht und `ab` | 38 | 11 |
| `ab` und `ba` | 2 | 0 |
| `ab` und `aa` | 14 | 0 |
| `ab` und `bb` | 15 | 1 |

Gezählt wurde die symmetrische Differenz der jeweiligen
Mengen. Bei `ab` und `ba` unterscheidet sich nur der
Zeitpunkt eines einzelnen Impulses. Das zeigt, wie schwach
die Reihenfolge der beiden Buchstaben in diesem Bildpaar
am nativen Eingang vertreten ist. Die Probe erfasst die
Sensoreingabe für vier kurze Zieltexte an einer festen
Position. Sie misst keinen Lern- oder Erkennungserfolg.

## Zwei sichtbare Zeichenfelder für den Zieltext

Mit `--note-target ab --note-symbols` zeigt derselbe
Offline-Gast zusätzlich zwei große Felder oben rechts.
Ein bernsteinfarbenes Feld steht für A, ein blaues
für B. Die Position der Felder trägt die Reihenfolge.
Die Nachricht, die Bedienmöglichkeiten und die
Bewertung des tatsächlich gesendeten Texts bleiben
gleich. Die Option gilt für genau zwei Buchstaben.

Die VM-Probe wiederholte am selben Zeigerstand beide
Darstellungen in derselben Gastversion. Ohne Felder
ergaben leere Nachricht, `ab` und `ba` jeweils
dieselben RGB-Hashes wie in der vorherigen Probe.

| Zielpaar | Ereignisdifferenz, nur Text | Ereignisdifferenz, mit Feldern | Adressdifferenz, nur Text | Adressdifferenz, mit Feldern |
| --- | ---: | ---: | ---: | ---: |
| `ab` / `ba` | 2 | 57 | 0 | 6 |
| `ab` / `aa` | 14 | 41 | 0 | 3 |
| `ab` / `bb` | 15 | 55 | 1 | 5 |
| `ba` / `aa` | 14 | 54 | 0 | 3 |
| `ba` / `bb` | 15 | 46 | 1 | 3 |
| `aa` / `bb` | 15 | 70 | 1 | 2 |

Alle sechs Zielpaare unterscheiden sich nun in
mindestens zwei aktiven Rezeptoradressen. Die Messung
beschreibt die Eingabe am Sensor bei einer festen
Ausgangsposition. Ein Lernerfolg muss im Vergleich
mit denselben sichtbaren Aufgaben und Kontrollarmen
gemessen werden.

Der plastische VM-Funktionstest mit Feldern setzte bei
Seed 90602 nach Schritt 12 fort. Nach 24 Schritten
bestätigte das Audit dieselbe Aufgabe, vier sichtbare
Zeichenaufrufe und null Sendungen des Zieltexts. Der
gepaarte Explorationslauf beginnt mit 25.000 Schritten
pro Arm. Der Lauf mit reinem Text verwendet weiterhin
die zuvor festgehaltene Gastversion.

## Vollständiger Explorationsabschnitt für Seed 90602

Unter der Gastkonfiguration `sensory-long-run-display`
haben alle drei Kontrollarme den gemeinsamen Checkpoint
nach zehn Minuten Modellzeit erreicht. Der Vergleich
prüfte die gepaarten Startbedingungen und die Journale
bei 25.000 und 27.500 Schritten. Diese Läufe verwenden
weder Motorrückmeldung noch einen vorgegebenen Zieltext.

| Arm | Sichtbare Aufrufe bis Schritt 25.000 | Verschiedene sichtbare Funktionen | Blockierte Bewegungen | Wiederherstellungen |
| --- | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 8 | 3 | 17.832 | 0 |
| Eingefroren | 0 | 0 | 8.315 | 0 |
| Zufall | 3.098 | 12 | 649 | 84 |

Nach dem Positionswechsel bei Schritt 24.999 blieb
der plastische Arm bis Schritt 27.500 ohne sichtbaren
Funktionsaufruf. Zwischen den beiden Checkpoints
wählte er 1.419-mal nach oben und 1.081-mal nach
unten. Davon waren 338 Bewegungen blockiert.
Der eingefrorene Arm blieb ebenfalls ohne
Funktionsaufruf. Der Zufallsarm erzielte 290
weitere Aufrufe, darunter zehn zuvor beobachtete
Funktionen. Er schloss zudem erstmals in diesem
Seed einen vollständigen Notizablauf ab. Das belegt,
dass auch eine zusammenhängende Bedienfolge zufällig
auftreten kann.

Der gemessene Engpass im plastischen Arm liegt in dieser
Minute bei der Aktionswahl. Er klickte in diesem Zeitraum
überhaupt nicht. Die VM lieferte in allen drei Armen
beide Checkpoints. Die Läufe setzen bis zur Einstundenmarke
fort.

## Früher Messpunkt der Zieltextläufe

Die beiden plastischen Zieltextläufe für Seed 90602
sind bei 7.500 Schritten (drei Minuten Modellzeit)
ausgewertet. Dieser Messpunkt liegt vor dem ersten
Positionswechsel. Beide Aufgaben verlangten `ab`.
Die Läufe verwenden zwei Gastversionen, weil die
optischen Felder erst in die zweite Version
aufgenommen wurden. Die Sensorprobe in derselben
Gastversion bestätigte zuvor unveränderte Textbilder
ohne Felder.

| Anzeige | Sichtbare Aufrufe | Genutzte Funktionen | Blockierte Bewegungen | Zielsendungen |
| --- | ---: | --- | ---: | ---: |
| Zieltext | 2.098 | Schreiben | 17 | 0 |
| Zieltext mit Feldern | 1.292 | Zeichnen und Folge | 2.459 | 0 |

Mit Feldern wechselte das beobachtete Verhalten.
Es gab zwei sichtbar genutzte Funktionen und eine
Phase wiederholt blockierter Aufwärtsbewegung.
Der Textarm klickte 7.417-mal und nutzte als einzige
sichtbare Funktion Schreiben. Keiner der beiden Arme
stellte eine Notiz wieder her oder sendete den
Zieltext. Die Beobachtung vergleicht zwei frühe
plastische Läufe. Die passenden Zufalls- und
eingefrorenen Arme der Zieltextaufgaben stehen
an diesem Messpunkt noch aus.

Am gemeinsamen Messpunkt nach 12.500 Schritten
blieb das Muster auch über den ersten Positionswechsel
hinweg sichtbar. Der Textarm hatte 3.021 sichtbare
Schreibaufrufe und 19 blockierte Bewegungen. Der Arm
mit Feldern hatte 1.439 sichtbare Aufrufe über Zeichnen
und Folge sowie 4.785 blockierte Bewegungen. Keiner
der beiden Arme sendete den Zieltext oder stellte ihn
aus einer Notiz wieder her. Beide Läufe setzen bis
zum Zehn-Minuten-Checkpoint fort.

## Lokale Anpassung nach Motoraktivität

Der optionale native Modus `joint-motor-adaptation`
plant nach einer ausgewählten Motoraktion einen
kurzen hemmenden Eingang für genau diese Motorgruppe
zu Beginn des nächsten Modellschritts. Die Amplitude
beträgt −0,5 pro Zelle, der Eingang liegt 250 µs
nach Schrittbeginn. Warten erzeugt keinen Impuls.
Die Adaptation verwendet den vorhandenen Ereignisplan
und wird damit gemeinsam mit der neuronalen Aktivität
gespeichert. Die lokalen Lernregeln und die
Entscheidung aus dem frühesten Quorum mit Losregel
bleiben bestehen. Die Gastquittung und die
Zeigerposition gehen in diese Anpassung nicht ein.

Die gepaarte Probe aus zwei identischen Offline-Gästen
vergleicht den nativen Arm mit dem Anpassungsarm.
Ausgewertet werden blockierte Bewegungen,
Funktionsvielfalt, zusammenhängende Bedienfolgen
und Wiederverwendung. Der Bericht prüft dieselbe
Konfiguration, dasselbe Startbild und dieselbe
anfängliche Netzinventur und erwartet im
Anpassungsarm genau die tatsächlich ausgewählte
Motorgruppe im nativen Ereignisprotokoll.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 2500 --motor-adaptation
```

Die native Prüfung bestätigte, dass der Eingang nur
die ausgewählte Gruppe erreicht, für Warten ausbleibt
und einen serialisierten Neustart übersteht. Die
VM-Probe läuft mit Seed 90602 und gemeinsamen
Messpunkten bei 2.500 und 25.000 Schritten. Der
Anpassungsarm verwendet `--arm joint-motor-adaptation`,
der Vergleichsarm `--arm joint-tie-break`.

## Wiederverwendungsphase bis Minute 19

Unter der stabilisierten Gastkonfiguration erreichten
alle drei Arme für Seed 90602 Schritt 47.500
(19 Minuten Modellzeit). Der Vergleich unten
verwendet nur Aktionen nach dem gemeinsamen
Explorationscheckpoint bei Schritt 25.000.

| Arm | Sichtbare Aufrufe im Intervall | Zuvor beobachtete Funktionen erneut genutzt | Blockierte Bewegungen im Intervall |
| --- | ---: | ---: | ---: |
| Plastisch mit Losregel | 0 | 0 | 15.314 |
| Eingefroren | 0 | 0 | 7.062 |
| Zufall | 2.659 | 12 | 459 |

Der plastische Arm wählte 18.915-mal aufwärts,
3.584-mal abwärts und einmal links. Es gab keinen
Klick. Der Zufallsarm setzte im selben Abschnitt
2.741 Klicks. Damit blieb die Verhaltenslücke bis
Minute 19 bei der Aktionswahl sichtbar, auch
nach weiteren Positionswechseln. In diesem
Vergleich gibt es weiterhin keinen Nachweis
eines Vorteils gegenüber Zufall. Die native
Motoranpassung läuft als separater Versuch.

## Erste Modellminute mit nativer Motoranpassung

Das gepaarte Audit bestätigte für Seed 90602 dieselbe
anfängliche Netzinventur und dasselbe Startbild.

| Arm | Blockierte Bewegungen | Sichtbare Aufrufe | Verschiedene sichtbare Funktionen |
| --- | ---: | ---: | ---: |
| Ohne Anpassung | 2.451 | 1 | 1 |
| Native Motoranpassung | 5 | 1.036 | 4 |

Mit Anpassung betrafen 1.020 Aufrufe Farben,
acht Licht, sechs Zählen und zwei Zeichnen.
Die längste Folge identischer Aktionen sank
von 19 auf zwei. Das Journal enthielt 2.494
native Anpassungsereignisse, jeweils für die
tatsächlich ausgewählte Motorgruppe. Der
Schwerpunkt lag weiterhin auf einer einzelnen
Funktion. Die Messung liegt vor dem ersten
Positionswechsel. Beide Arme setzen bis zum
Zehn-Minuten-Checkpoint fort.

## Journalbudget für sechs und 24 Stunden

Bei 24 ms Modellzeit pro Schritt entsprechen sechs
Stunden 900.000 Schritten, 24 Stunden 3.600.000
Schritten. Der plastische Lauf bei Seed 90602 hatte
nach 57.500 committeten Schritten 38.279.308 Byte
im Journal. Eine lineare Hochrechnung ergibt rund
2,23 GiB für 24 Stunden. Das bisherige Limit von
2 GiB hätte damit für diesen Verlauf voraussichtlich
nicht ausgereicht.

Baby-1 verwendet für neue Läufe und Fortsetzungen
8 GiB als maximales Journalbudget. Bei der
vorhandenen Grenze von 2.048 Byte je Eintrag
passen 3,6 Millionen Aktionsschritte, die
Positionswechsel alle 8.333 Schritte, ein
Checkpoint samt möglicher Bildberuhigung alle
2.500 Schritte und zwei Start- beziehungsweise
Aufgabenereignisse rechnerisch in rund 6,87 GiB.
Zusätzliche Neustarts verwenden den verbleibenden
Platz. Der gemeinsame Journalcode behält sein
bisheriges Standardlimit für andere Anwendungen.

Die Prüfung bei 52.500 Schritten ergab für alle
drei bestehenden Baby-1-Arme byteidentische
Berichte vor und nach der Anpassung. Das
Journalformat und die bereits gespeicherten
Checkpoints waren dabei unverändert nutzbar.
Die Langzeitmessungen selbst bleiben ausstehend.

## Zieltextaufgabe nach zehn Modellminuten

Beide Zieltextoberflächen wurden für Seed 90602 mit
plastischem, eingefrorenem und zufälligem Arm bis
25.000 Schritte geprüft. Das Journal-Audit bestätigte
null Eingriffe in allen sechs Armen.

| Oberfläche | Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Zieltext `ab` gesendet | Zieltext nach Wiederherstellung gesendet |
| --- | --- | ---: | ---: | ---: | ---: |
| Text | Plastisch | 5.871 | 1 | 0 | 0 |
| Text | Eingefroren | 0 | 0 | 0 | 0 |
| Text | Zufall | 3.108 | 12 | 5 | 0 |
| Farbfelder | Plastisch | 1.439 | 2 | 0 | 0 |
| Farbfelder | Eingefroren | 1.110 | 5 | 0 | 0 |
| Farbfelder | Zufall | 3.101 | 12 | 5 | 0 |

Die eingefrorene Farbfeldkontrolle rief die
Zählfunktion in einem späteren Block erneut auf.
Wiederholte Aufrufe können damit auch ohne
Gewichtsänderungen auftreten. Die Zufallskontrollen
stellten jeweils 84 Notizen wieder her und sendeten
jeweils fünfmal den Zieltext. Kein Zieltexttreffer
folgte auf eine passende Wiederherstellung. Die
Farbfelder verbesserten das definierte Aufgaben-
ergebnis des plastischen Arms in diesem Seed nicht.

## Native Motoranpassung nach zwei Modellminuten

Für Seed 90602 wurden beide Arme nach Schritt 2.500
aus ihrem jeweiligen Checkpoint fortgesetzt und bei
Schritt 5.000 erneut gemeinsam geprüft. Die Werte
sind kumulativ seit Laufbeginn.

| Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Blockierte Bewegungen | Geprüfte Wiederverwendungen |
| --- | ---: | --- | ---: | ---: |
| Native Losregel | 1 | Schreiben | 4.951 | 0 |
| Native Motoranpassung | 2.286 | Farbe, Zählen, Zeichnen, Licht | 5 | 0 |

Zwischen den beiden Checkpoints kamen im Anpassungsarm
1.250 sichtbare Aufrufe hinzu. Beide Journale melden
null Eingriffe. Die Motoranpassung verringerte die
Bewegungsblockaden und ermöglichte in diesem Seed eine
breitere Erkundung. Die Prüfung fand in diesem
Intervall keine Wiederverwendung einer Funktion unter
den dafür definierten Bedingungen. Dieser Versuch
vergleicht zwei native Arme desselben Seeds. Ein
Vorteil gegenüber der Zufallskontrolle oder über
längere Modellzeit bleibt offen.

Der Prüfbericht lässt sich mit dem obigen Befehl und
`--at-step 5000` reproduzieren.

## Gastoberfläche bei langen Phasen ohne wirksame Eingabe

Der Vergleichsarm der Motoranpassung verlor die
Gastoberfläche bei zwei Fortsetzungen des älteren
Gasts. Im erhaltenen Journal des ersten Versuchs
war das letzte gültige Bild bei Schritt 7.055 und
611,730 Sekunden protokollierter Laufzeit. Beim
zweiten Versuch war es bei Schritt 7.023 und
609,591 Sekunden. Beide letzten Bilder stimmen
bytegenau mit dem Bild-Hash des Checkpoints bei
Schritt 5.000 überein. Die letzte Bewegung war
jeweils am Rand blockiert. Beide Prozesse endeten
mit `lost active GTK surface`. Der gemeinsame
Checkpoint blieb bei Schritt 5.000. Die ähnliche
Laufzeit stützt die Vermutung einer zeitabhängigen
Abschaltung. Ihre genaue Ursache bleibt offen.

Der Standardstart des privaten Offline-Gasts
übernimmt jetzt die deaktivierten Autostarts
von Light Locker und Xfce Power Manager aus
der Langlaufkonfiguration. Zusätzlich werden
die Xorg-Zeiten für Blanking und DPMS beim Start
des X-Servers auf null gesetzt. Die Prüfung
der aktiven Oberfläche bleibt als
Voraussetzung für jede Modellaktion erhalten.

Eine neue Leerlaufprobe ohne Eingaben erfasst
stabile Gastbilder vor, während und nach der
bisher auffälligen 600-Sekunden-Marke. Bestehende
Checkpoints gehören zu der Gastversion, unter
der sie erzeugt wurden. Die Probe startet
deshalb in einem separaten Gast mit der neuen
Startkonfiguration.

Der VM-Funktionstest mit nativer Motoranpassung
erreichte Schritt 12, stellte den modell- und
gastseitigen Checkpoint wieder her und setzte bis
Schritt 24 fort. Das Audit bestätigte den Neustart
und das fortgesetzte Journal. Die separate
Leerlaufprobe endete erfolgreich nach 720 Sekunden.
Auch an den Messpunkten bei 600, 610 und 660
Sekunden lieferte der Gast jeweils ein gültiges,
stabiles Bild. Damit blieb die neue Konfiguration
im frischen Gast über die beiden früheren
Ausfallzeiten hinaus aktiv. Die Überprüfung eines
längeren gepaarten Lernlaufs steht noch aus.

Beide frischen Vergleichsgäste erreichten Schritt
2.500. Die sichtbaren Aufrufe, entdeckten Funktionen
und Blockaden stimmten je Arm mit dem früheren Lauf
desselben Seeds überein. Im Anpassungsarm änderte sich
die Tastenverteilung von 354 A- und 1.046 B-Aktionen
auf 472 A- und 928 B-Aktionen. Die Anzahl protokollierter
Gewichtsänderungen wich in beiden Armen ab. Die
Wiederholung bestätigt damit die beobachteten
Explorationseffekte am ersten Messpunkt, während sich
die Lernverläufe im Detail unterschieden.

Das Audit bei Schritt 5.000 bestätigte auch im
frischen Gast dieselben sichtbaren Aufrufe und
Blockaden wie beim früheren gemeinsamen Messpunkt.
Die Losregel erreichte 1 sichtbaren Aufruf und
4.951 blockierte Bewegungen. Die Motoranpassung
erreichte 2.286 Aufrufe und 5 Blockaden. Beide
Arme kamen ohne Neustart und protokollierten
keine gezielte Wiederverwendung. Die Losregel
lieferte bei Schritt 7.250 nach 637,759 Sekunden
protokollierter Laufzeit noch ein gültiges Bild
und überschritt damit beide früheren Ausfallzeiten
auch im laufenden Modellversuch.

Beide Arme speicherten und bestanden das Audit
bei Schritt 7.500, drei Minuten Modellzeit. Für die
Losregel ist das der erste gesicherte Messpunkt
jenseits der beiden früheren Abbrüche. Sie erreichte
einen sichtbaren Aufruf und 7.451 Blockaden. Die
Motoranpassung erreichte 3.536 sichtbare Aufrufe
und blieb bei fünf Blockaden. Seit Schritt 5.000
kamen in diesem Arm genau 1.250 Klicks und 1.250
Tastenaktionen hinzu. Die Zahl der entdeckten
Funktionen blieb bei vier. Gezielte Wiederverwendung
wurde weiterhin in keinem Arm beobachtet.

Für den Vergleich bis 25.000 Schritte laufen zusätzlich
ein eingefrorener und ein zufälliger Arm im frischen
Gast mit identischem Seed, gleicher Gastkonfiguration
und demselben nativen Host. Das gemeinsame Audit prüft
auch für diese Arme das Startbild und die anfängliche
Netzinventur. Die beiden Kontrollverzeichnisse heißen
`frozen` und `random`.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 25000 --motor-adaptation --include-controls
```

Das gemeinsame Audit bei Schritt 2.500 bestätigte
identische Startbilder und anfänglich 1.539 Neuronen
sowie 26.852 Verbindungen in allen vier Armen.

| Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Losregel | 1 | 1 | 2.451 |
| Motoranpassung | 1.036 | 4 | 5 |
| Eingefroren | 0 | 0 | 0 |
| Zufall | 321 | 6 | 36 |

Die Motoranpassung erzielte mehr Aufrufe als Zufall,
während Zufall mehr unterschiedliche Funktionen
erreichte. Kein Arm erfüllte am ersten Messpunkt
das Kriterium für Wiederverwendung. Die höhere
Aufrufzahl allein belegt daher keine breitere
Exploration oder einen Lernvorteil gegenüber Zufall.
Der gemeinsame Explorationsendpunkt bleibt Schritt
25.000.

Das Audit bei Schritt 10.000 erfasst den ersten
Positionswechsel bei Schritt 8.333. Die Werte sind
seit Laufbeginn kumuliert. Alle Arme liefen ohne
protokollierte Eingriffe.

| Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Losregel | 8 | 3 | 8.541 |
| Motoranpassung | 4.044 | 4 | 313 |
| Eingefroren | 0 | 0 | 824 |
| Zufall | 1.274 | 12 | 283 |

Die Motoranpassung blieb bei vier entdeckten
Funktionen, während die Zufallskontrolle inzwischen
alle zwölf erreichte. Die zuvor niedrige Zahl
blockierter Bewegungen stieg bei der Motoranpassung
nach dem Positionswechsel über die der Zufallskontrolle.
Für den formalen Wiederverwendungsvergleich ist der
Explorationsendpunkt bei 25.000 Schritten maßgeblich.

Bis Schritt 15.000 kamen bei der Motoranpassung
nur acht sichtbare Aufrufe hinzu. Sie erreichte
4.052 Aufrufe über vier Funktionen und 352
Bewegungsblockaden. Die Zufallskontrolle erreichte
1.867 Aufrufe über zwölf Funktionen und 393
Blockaden. Die Aufrufrate der Motoranpassung ist
nach dem ersten Positionswechsel deutlich
eingebrochen. Alle vier Journale bestanden das
gemeinsame Audit ohne protokollierte Eingriffe.

Alle vier Arme erreichten den Explorationscheckpoint
bei 25.000 Schritten und bestanden das gemeinsame
Audit für Seed 90602. In den Journalen sind keine
Eingriffe verzeichnet.

| Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Losregel | 8 | 3 | 17.832 |
| Motoranpassung | 8.204 | 5 | 352 |
| Eingefroren | 0 | 0 | 8.315 |
| Zufall | 3.105 | 12 | 649 |

Die Motoranpassung rief nach der formalen
Explorationsgrenze bei Schritt 24.999 die
Zählfunktion erneut auf. Der einzelne Aufruf
belegt keine gezielte Wiederverwendung. Die
Zufallskontrolle erreichte über die Exploration
mehr unterschiedliche Funktionen. Alle vier
Fortsetzungen starteten aus den geprüften
Checkpoints bei Schritt 25.000 und laufen bis
150.000 Schritte. Der Abschlussbericht kann das
Intervall nach dem Explorationscheckpoint
gesondert ausweisen.

### Leerlaufprobe wiederholen

Aus `research` mit vorbereitetem Offline-Gast ausführen.
Die Probe sendet während der Messung keine Eingabe.
`settled_frame()` prüft bei jedem Messpunkt, ob die
aktive GTK-Fläche erkennbar ist und zwei aufeinanderfolgende
Bilder übereinstimmen. Änderungen gegenüber dem ersten
Bild sind zulässig.

```sh
WORK=$(mktemp -d)
python3 -B - "$WORK" <<'PYTHON'
import sys
import time
from pathlib import Path

from baby0.vm import guest
from context_desktop_loop.study import ORIGIN

with guest(Path(sys.argv[1]), None, ORIGIN) as vm:
    start = time.monotonic()
    initial, _ = vm.settled_frame()
    for seconds in (30, 60, 120, 240, 360, 480, 570, 590, 600, 610, 660, 720):
        time.sleep(max(0, start + seconds - time.monotonic()))
        frame, reads = vm.settled_frame()
        elapsed = time.monotonic() - start
        print(f"{elapsed:.3f}s reads={reads} initial_frame={frame == initial}", flush=True)
PYTHON
```

## Gemeinsamer Kontrollpunkt nach 23 Modellminuten

Das Journal-Audit bei Schritt 57.500 bestätigte alle
23 Checkpoints für Seed 90602 in den drei Armen der
ursprünglichen Langlaufstudie. Die Werte sind seit
Laufbeginn kumuliert. Alle drei Arme meldeten null
Eingriffe.

| Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Erneut aufgerufene Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 8 | 3 | 0 | 36.711 |
| Eingefroren | 0 | 0 | 0 | 16.626 |
| Zufall | 6.982 | 12 | 12 | 1.318 |

Der Abstand zur Zufallskontrolle blieb über die
bisherige Wiederverwendungsphase bestehen. Die
12 erneut aufgerufenen Funktionen im Zufallsarm
zeigen, dass wiederholte Aufrufe allein noch keine
gezielte Wiederverwendung belegen. Dieser Messpunkt
betrifft die ursprüngliche Losregel. Die native
Motoranpassung wird in einem eigenen Versuch geprüft.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" --seed 90602 --at-step 57500
```

## Erste eingefrorene Kontrolle über eine Modellstunde

Im ursprünglichen Dreiervergleich erreichte der
eingefrorene Arm mit Seed 90602 Schritt 150.000.
Das Audit bestätigte alle 60 Checkpoints und null
Neustarts, Eingriffe oder Gewichtsänderungen. Der
Arm verzeichnete 42.794 blockierte Bewegungen und
keinen sichtbaren Funktionsaufruf. Die aufgezeichnete
Hostzeit lag bei rund 9.898 Sekunden.

Die beiden anderen Arme des Dreiervergleichs
laufen zur selben Modellzeit weiter. Der neuere
Vierarmvergleich mit Motoranpassung ist davon
getrennt und hat seinen Stundenendpunkt noch
nicht erreicht.

## Ursprünglicher Dreiervergleich bis Minute 40

Alle drei Arme des ursprünglichen Vergleichs mit
Seed 90602 wurden bei Schritt 100.000 geprüft.
Die Werte umfassen ausschließlich die Aktionen nach
dem Explorationscheckpoint bei Schritt 25.000.

| Arm | Sichtbare Aufrufe | Zuvor beobachtete Funktionen erneut aufgerufen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Plastisch mit Losregel | 0 | 0 | 53.532 |
| Eingefroren | 0 | 0 | 22.269 |
| Zufall | 9.001 | 12 | 1.403 |

Bis Minute 40 rief der plastische Arm nach der
Exploration keine Funktion erneut auf. In diesem
Vergleich blieb die Zufallskontrolle bei derselben
Modellzeit deutlich aktiver. Der Stundenlauf mit
Motoranpassung und passenden Kontrollen ist ein
separater Versuch.

## Erste zwei Modellminuten nach der Wiederaufnahme

Alle vier Arme des Motoranpassungsvergleichs
bestanden das Audit bei Schritt 30.000. Jedes
Journal bestätigte genau einen Neustart bei Schritt
25.000. Die Tabelle enthält ausschließlich die
5.000 Aktionen nach der Wiederaufnahme.

| Arm | Sichtbare Aufrufe | Zuvor beobachtete Funktionen erneut aufgerufen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Losregel | 0 | 0 | 711 |
| Motoranpassung | 11 | 3 | 9 |
| Eingefroren | 0 | 0 | 2.481 |
| Zufall | 587 | 12 | 108 |

Die Motoranpassung rief Farbe dreimal, Zählen
sechsmal und Licht zweimal auf. Damit sind Aufrufe
zuvor beobachteter Funktionen nach der Wiederaufnahme
belegt. Die Zufallskontrolle erreichte im selben
Intervall mehr Aufrufe und eine größere Vielfalt.
Die Aufrufe allein belegen weiterhin keine
zielgerichtete Wiederverwendung.

## Motoranpassungsvergleich bis Modellminute 18

Alle vier Arme bestanden das Journalaudit bei Schritt 45.000.
Die Tabelle umfasst die acht Modellminuten seit der
Wiederaufnahme bei Schritt 25.000.

| Arm | Sichtbare Aufrufe | Zuvor beobachtete Funktionen erneut aufgerufen | Neu beobachtete Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: | ---: |
| Losregel | 0 | 0 | 0 | 12.814 |
| Motoranpassung | 13 | 3 | 1 | 22 |
| Eingefroren | 0 | 0 | 0 | 8.860 |
| Zufall | 2.337 | 12 | 0 | 403 |

Zwischen Modellminute 12 und 18 rief die Motoranpassung
Licht erneut und Schreiben erstmals auf. Über das
gesamte Intervall entfielen 19.908 von 20.000 Aktionen
auf Aufwärts- und Abwärtsbewegungen. Die Anpassung
reduzierte blockierte Bewegungen gegenüber der Losregel,
während die Zufallskontrolle bei Funktionsaufrufen
und Wiederverwendung vorne blieb.

## Bewegungszyklus nach Modellminute 18

Im Motoranpassungsvergleich wurden alle vier Arme von
Schritt 45.001 bis 47.500 geprüft. Der Arm mit Anpassung
wechselte bei jedem Schritt zwischen den Bildschirmpositionen
(940, 394) und (940, 426). Die tatsächlich gewählte Aktion und
der native Motorvorschlag stimmten bei allen 2.500 Schritten
überein. Das Journal enthält in diesem Intervall weder
blockierte Bewegungen noch sichtbare Funktionsaufrufe.
Die Zufallskontrolle rief 303-mal eine Funktion auf und nutzte
alle zwölf bereits beobachteten Funktionen erneut.
Losregel und eingefrorener Arm hatten keine sichtbaren Aufrufe.

Im ursprünglichen Dreiervergleich setzte sich das Muster bis
Modellminute 50 fort. In den zehn Modellminuten nach Schritt
100.000 hatten Losregel und eingefrorener Arm keine sichtbaren
Aufrufe. Die Zufallskontrolle verzeichnete 2.953 Aufrufe und
nutzte alle zwölf zuvor beobachteten Funktionen erneut.

Der Zweierzyklus zeigt einen konkreten Engpass für die
Weiterentwicklung der Motoranpassung. Die Anzahl blockierter
Bewegungen allein erfasst keine Exploration.

Der Intervallbericht zählt jetzt erneute Eintritte in einen
Positionszyklus und die darunter verfügbaren Ausweichbewegungen
nach der bestehenden Pendelregel. Dazu verwendet er die
bereits protokollierten Motorquoren. Beim erneuten Audit
der Schritte 45.001 bis 47.500 hatte die Motoranpassung
für alle 2.500 Wiedereintritte ein Linksquorum, das aus
dem Zyklus geführt hätte. In jedem Schritt gewann das
Aufwärts- oder Abwärtsquorum allein. Eine andere Losregel
für Gleichstände könnte diese Entscheidungen daher
nicht ändern. Die Auswertung prüft verfügbare Aktionen,
keine Folgezustände nach einer Ausweichbewegung.

## Kontrolllauf zur Motoranpassung

Die vorhandene Erreichbarkeits- und Pendelregel ist jetzt
auch mit Motoranpassung ausführbar. Der neue Kontrollarm
läuft in derselben VM-Umgebung mit Seed 90602 und denselben
Startpositionen und Checkpoint-Intervallen bis Modellminute
zehn. Die Vergleichsgruppe ist der vorhandene Arm mit
Motoranpassung ohne Hoststeuerung.

Der native Motorvorschlag löst weiterhin die interne
Anpassung aus. Die Hostregel kann die tatsächlich an
die VM gesendete Aktion ändern. Beide Aktionen werden
im Journal erfasst. Dieser Vergleich misst die kombinierte
Wirkung der Erreichbarkeits- und Pendelregel. Eine Verbesserung
der autonomen Aktionswahl lässt sich daraus allein
nicht ableiten.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 25000 --cycle-control
```

### Kontrolllauf bei Modellminute eins

Beide Arme bestanden das gemeinsame Audit bei Schritt 2.500
mit identischem Startbild und gleicher Netzwerktopologie.

| Arm | Sichtbare Aufrufe | Beobachtete Funktionen | Blockierte Bewegungen | Längster Positionswechselzyklus |
| --- | ---: | ---: | ---: | ---: |
| Motoranpassung | 1.036 | 4 | 5 | 5 |
| Motoranpassung mit Hostregeln | 12 | 1 | 0 | 3 |

Die neun Eingriffe der Hostregel waren Erreichbarkeitskorrekturen.
Die Pendelregel löste noch keinen Eingriff aus. Die beobachtete
Abnahme der Funktionsaufrufe fällt damit bereits vor dem ersten
expliziten Ausweichen aus einem Positionszyklus an. Der
Kontrolllauf läuft bis zur gemeinsamen Explorationsgrenze weiter.

## Erste zehn Modellminuten nach der Wiederaufnahme

Der Motoranpassungsvergleich wurde für alle vier Arme von
Schritt 25.001 bis 50.000 auditiert. Damit ist das erste
Intervall nach dem Neustart genauso lang wie die Exploration.

| Arm | Sichtbare Aufrufe | Zuvor beobachtete Funktionen erneut aufgerufen | Zykluseintritte | Verfügbare Ausweichbewegungen |
| --- | ---: | ---: | ---: | ---: |
| Losregel | 0 | 0 | 4.171 | 1.486 |
| Motoranpassung | 13 | 3 | 24.859 | 21.307 |
| Eingefroren | 0 | 0 | 367 | 0 |
| Zufall | 2.954 | 12 | 1.524 | 11 |

Die 13 Aufrufe mit Motoranpassung traten bis Schritt 45.000
auf. Danach kamen bis Schritt 50.000 keine hinzu. Fast alle
Aktionen des Arms führten im gesamten geprüften Intervall
erneut in einen Zweierzyklus. Die Zufallskontrolle blieb bei
erneut aufgerufenen Funktionen vorne. Eine Wirkung der
verfügbaren Ausweichbewegungen auf spätere Aufrufe wird im
separaten Kontrollarm untersucht.

## Erster plastischer Arm am Stundenendpunkt

Der plastische Arm des ursprünglichen Dreiervergleichs
mit Losregel und Seed 90602 hat Schritt 150.000 erreicht.
Das Audit bestätigte 60 Checkpoints, keine Neustarts und
keine Hosteingriffe. Über die erste Modellstunde wurden
2.558.817 Gewichtsänderungen und acht sichtbare
Funktionsaufrufe protokolliert. Alle acht Aufrufe fielen
in die ersten zehn Modellminuten.

Über die 125.000 Schritte nach der Exploration gab es
keinen erneuten Funktionsaufruf. Der Arm verzeichnete
89.230 blockierte Bewegungen und 20.842 Wiedereintritte
in Zweierzyklen, darunter 7.364 mit verfügbarer
Ausweichbewegung. Der eingefrorene Arm hatte seinen
Stundenendpunkt bereits erreicht. Die Zufallskontrolle
läuft bis zum gemeinsamen Endpunkt weiter.

### Zweite Modellminute des zusätzlichen Kontrollarms

Zwischen Schritt 2.501 und 5.000 hatte die native
Motoranpassung 1.250 sichtbare Farbwechsel, der Arm mit
Hostregeln keinen sichtbaren Funktionsaufruf. Beide Arme
waren in diesem Intervall frei von blockierten Bewegungen
und erneuten Eintritten in einen Positionszyklus. Der Arm
mit Hostregeln führte 1.250 Klicks aus. Es gab in diesem
Intervall keinen weiteren Hosteingriff. Die unterschiedlichen
Verläufe begannen nach den neun Erreichbarkeitskorrekturen
der ersten Modellminute. Eine getrennte Wirkung der
Pendelregel wurde an diesen beiden Checkpoints noch
nicht beobachtet.

### Stationäre Aktionsschleife nach drei Modellminuten

Im gemeinsamen Intervall zwischen den Checkpoints 2.500 und
7.500 blieb der Arm mit Hostregeln an Position (340, 679).
Er wechselte bei allen 5.000 Schritten zwischen der Taste B
und einem Klick auf Lesen. Alle 2.500 Klickquittungen
meldeten `used: false`. Nach den Aktionen wurden nur zwei
verschiedene Bildschirmzustände protokolliert. Das
Positionsaudit allein meldet hier keinen Bewegungszyklus,
weil der Zeiger auf derselben Stelle bleibt.

Die native Motoranpassung blieb im selben Intervall an
Position (80, 280). Ihre 2.500 Klicks lösten jeweils den
Farbwechsel aus. Die Aufrufe messen hier die Wiederholung
derselben Funktion an einer festen Position. Sie liefern
keinen Nachweis zielgerichteter Wiederverwendung. Beide
Arme änderten lokale Gewichte. Im Arm mit Hostregeln
löste die Pendelregel weiterhin keinen Eingriff aus.

Der Intervallbericht erfasst jetzt auch stationäre
Wechsel zwischen zwei unterschiedlichen Aktionen.
Ein Wiedereintritt zählt ab der dritten Aktion derselben
Wechselfolge. Zeigerbewegungen und Positionswechsel
durch das Versuchsprotokoll beenden die Folge.
Zwischen den Checkpoints 2.500 und 7.500 meldet das
Audit im Kontrollarm 4.998 Wiedereintritte in einer
einzigen Folge von 5.000 Aktionen. Die native
Motoranpassung hatte 3.332 Wiedereintritte und eine
längste Folge von fünf Aktionen. Die Kennzahl erfasst
gewählte Aktionen am selben Ort. Sie misst keine
Periodizität des gesamten neuronalen Zustands.

### Kontrollarm nach dem ersten Positionswechsel

Zwischen den Checkpoints 7.500 und 10.000 verzeichnete
der Arm mit Hostregeln 833 Zeichnen-Aufrufe, die native
Motoranpassung 508 Aufrufe über drei zuvor beobachtete
Funktionen. In diesem Intervall führte das Protokoll
bei Schritt 8.333 den geplanten Positionswechsel durch.
Der Kontrollarm wechselte weiterhin durchgehend zwischen
Klick und Taste B. Die längste stationäre Folge nach dem
Positionswechsel umfasste 1.667 Aktionen. Es gab in
diesem Intervall keinen Hosteingriff durch die
Erreichbarkeits- oder Pendelregel. Die sichtbaren
Zeichnen-Aufrufe folgten somit auf eine Änderung der
Position durch das Versuchsprotokoll bei fortgesetztem
Aktionsmuster.

## Native Motoranpassung über zwei Schritte

Die bisherigen Audits zeigen sowohl Ortswechsel zwischen
zwei Positionen als auch stationäre Wechsel zwischen zwei
Aktionen. Die bisherige Motoranpassung hemmt die zuletzt
gewählte Gruppe zu Beginn des nächsten Modellschritts.
Bei alternierenden Entscheidungen ist der betreffende
Motor beim übernächsten Schritt wieder verfügbar.

Ein optionaler nativer Arm legt dieselbe Hemmungsdosis
von −0,5 pro Zelle zusätzlich an den Anfang des
übernächsten Schritts. Die bestehenden Sensoren, die
lokale Lernregel und die Anordnung der Motorgruppen
werden gemeinsam verwendet. Die zusätzliche Hemmung
ist eine Hypothese zur Unterbrechung kurzer
Aktionsfolgen. Der Vergleich variiert gleichzeitig
die Dauer und die gesamte Hemmungsdosis.

Der Test bestätigt Zeitpunkt, Zielgruppe und
Fortsetzung nach dem Laden eines Checkpoints.
Die beiden VM-Arme laufen mit Seed 90602 und
identischer Gastkonfiguration bis Schritt 25.000.
Die Aktionswahl bleibt in beiden Armen beim Modell.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 25000 --motor-duration
```

### Erste Modellminute mit zweistufiger Motoranpassung

Beide nativen Arme bestanden bei Schritt 2.500 das
gemeinsame Audit mit gleichem Startbild und gleicher
Netzwerktopologie. Die einstufige Anpassung rief 1.036-mal
eine von vier Funktionen auf. Die zweistufige Anpassung
rief dreimal Zählen auf. Die längste gemessene
Positionsalternation betrug fünf beziehungsweise drei
Schritte. Der zweistufige Arm führte 815 Links- und 810
Rechtsaktionen aus, der einstufige Arm 16 und sieben.
Die stärkere und längere Hemmung veränderte damit bereits
die Verteilung der Aktionen. An diesem Messpunkt ging
die kürzere Alternation mit weniger Funktionsvielfalt
einher. Der Vergleich läuft bis Schritt 25.000 weiter.

## Gemeinsamer Stundenendpunkt des ursprünglichen Dreiervergleichs

Der Abschlussbericht für Seed 90602 prüfte bei Schritt 150.000
alle drei VM-Arme. Jeder Arm hatte 60 Checkpoints und eine
durchgehende Modellstunde ohne Neustart oder Hosteingriff.
Die Tabelle umfasst die 50 Modellminuten nach der
Exploration bei Schritt 25.000.

| Arm | Sichtbare Aufrufe | Zuvor beobachtete Funktionen erneut aufgerufen | Blockierte Bewegungen | Eintritte in Positionszyklen |
| --- | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 0 | 0 | 89.230 | 20.842 |
| Eingefroren | 0 | 0 | 34.479 | 1.204 |
| Zufall | 15.001 | 12 | 2.249 | 7.512 |

Die Zufallskontrolle erreichte über die volle Stunde 18.099
Funktionsaufrufe. Der plastische Arm änderte 2.558.817-mal
lokale Gewichte. Alle acht Aufrufe lagen vor dem
Explorationscheckpoint und verteilten sich auf drei
unterschiedliche Funktionen. Der geplante einstündige
Lauf ist für diesen Aufbau abgeschlossen. Das
Wiederverwendungsziel verfehlte der plastische Arm.
Längere Laufzeit mit diesem Aufbau allein hat bis
zu diesem Endpunkt keine Wiederverwendung gezeigt.

### Zweite Modellminute mit zweistufiger Motoranpassung

Zwischen den Checkpoints 2.500 und 5.000 rief der
einstufige Arm 1.250-mal den Farbwechsel auf.
Der zweistufige Arm führte 834 Linksaktionen,
833 Rechtsaktionen und 833 Drucke der Taste B
aus, ohne sichtbaren Funktionsaufruf. Der
Intervallbericht zählte bei ihm 834 Wiedereintritte
in Positionszyklen und keine stationäre
Zwei-Aktionen-Alternation. Der einstufige Arm
hatte keine Wiedereintritte in Positionszyklen
und 1.666 stationäre Wiedereintritte. Die
zweistufige Hemmung veränderte damit die Form
der wiederholten Aktionen. Sie zeigte in diesem
Intervall keinen Gewinn bei der Funktionsnutzung.

## Phase C ab dem geprüften Stundencheckpoint

Die drei Arme des ursprünglichen Vergleichs mit Seed 90602
wurden bei Schritt 150.000 wiederaufgenommen. Der jeweilige
VM- und Modellcheckpoint sowie der Journalstand wurden vor
der Wiederaufnahme lokal gesichert und gegen das Original
geprüft. Der Lauf verwendet denselben nativen Host-Build,
dieselben Gastkomponenten und dieselbe Positionsfolge
wie der Stundenvergleich. Alle drei Arme haben nach der
Wiederaufnahme weitere Modellschritte ausgeführt.

Das Ziel sind 900.000 Schritte beziehungsweise sechs
Stunden gesamte Modellzeit. Für diese Phase wird jeder
25.000. Schritt gesichert. Nach einem ersten Audit an
Schritt 175.000 folgen gepaarte Berichte bei zwei, drei,
vier, fünf und sechs Modellstunden. Der Berichtszeitraum
beginnt bei Schritt 150.000. Der einstündige Vergleich
hatte beim plastischen Arm nach der Exploration keine
erneute Funktionsnutzung gezeigt. Die Fortsetzung prüft
daher, ob sich das Verhalten später ändert. Eine
Gedächtniserhaltungsleistung ist bisher nicht belegt.

```sh
for arm in joint-tie-break frozen random; do
  python3 -B -m baby1_workbench.study "$WORK/90602-$arm" \
    --seed 90602 --arm "$arm" --block-steps 8333 \
    --steps 900000 --every 25000 --resume >"$WORK/$arm-six-hour.log" 2>&1 &
done
wait
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --from-step 150000 --at-step 900000
```

### Native Motoranpassung bis Modellminute fünf

Das gemeinsame Intervall von Schritt 2.501 bis
12.500 umfasst einen geplanten Positionswechsel.

| Arm | Sichtbare Aufrufe | Zuvor beobachtete Funktionen erneut aufgerufen | Eintritte in Positionszyklen | Stationäre Wiedereintritte |
| --- | ---: | ---: | ---: | ---: |
| Einstufige Hemmung | 2.930 | 3 | 11 | 7.958 |
| Zweistufige Hemmung | 0 | 0 | 1.951 | 0 |

Von den 2.930 Aufrufen der einstufigen Hemmung
waren 2.927 Farbwechsel. Die zweistufige Variante
zeigte weiterhin wiederkehrende Ortswechsel.
Die Reduktion der stationären Schleifen ging bis
zu diesem Checkpoint mit weniger sichtbaren
Funktionsaufrufen einher. Der Explorationslauf
beider Arme ist noch nicht abgeschlossen.

### Abschluss des Host-Kontrollarms nach zehn Modellminuten

Der Host-Kontrollarm und sein nativer Vergleichsarm
bestanden das gemeinsame Audit bei Schritt 25.000.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Native Motoranpassung | 8.204 | 5 | 352 |
| Motoranpassung mit Hostregeln | 3.868 | 7 | 0 |

Für das gleich lange Intervall nach Schritt 2.500
zählte das Audit 6.875 Eintritte in Positionszyklen
bei nativer Motoranpassung und 373 im Host-Kontrollarm.
Stationäre Wiedereintritte traten in beiden Armen
häufig auf (13.170 beziehungsweise 14.446).
Der Kontrollarm hatte insgesamt 737
Erreichbarkeitskorrekturen und keinen Eingriff
durch die Pendelregel. Die Unterschiede in Aufrufen
und Funktionsvielfalt wurden daher mit
Erreichbarkeitskorrekturen beobachtet.

### Abschluss des nativen Motorvergleichs nach zehn Modellminuten

Beide Arme mit Seed 90602 erreichten 25.000 Schritte
ohne Neustart und ohne Eingriff in die native Aktionswahl.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen | Längste Positionsalternation |
| --- | ---: | ---: | ---: | ---: |
| Einstufige Hemmung | 3.971 | 6 | 4.131 | 5 |
| Zweistufige Hemmung | 3 | 1 | 8.265 | 3 |

Die zweistufige Hemmung änderte 1.425.880 lokale Gewichte
gegenüber 1.198.477 im einstufigen Arm. Die drei
Funktionsaufrufe der zweistufigen Variante fanden bereits
in der ersten Modellminute statt. Dieser Aufbau zeigt
damit keinen Vorteil für Exploration. Der Einstufenarm
erzielte im früheren Vierarmversuch 8.204 Aufrufe bei
demselben Seed. Die Anzahl der Aufrufe ist über diese
getrennten Ausführungen nicht stabil. Dauer und Dosis
wurden im Zweistufenarm gemeinsam verändert.

## Langsamere intrinsische Motorschwelle

Die zweistufige Motorhemmung verschob Schleifen und
verringerte die sichtbare Funktionsnutzung. Der neue
native Arm variiert stattdessen die vorhandene lokale
Schwellenanpassung der Motorneuronen. Die Zeitkonstante
beträgt 66 statt 22 ms und der Schwellenanstieg pro
Spike ist ein Drittel des bisherigen Werts. Für eine
isolierte exponentiell abklingende Schwellenänderung
bleibt damit die Fläche unter der Impulsantwort gleich.
Der zeitliche Verlauf und damit auch sein Zusammenspiel
mit weiteren Spikes ändern sich.

Der Test bestätigt dieselbe Graphstruktur und denselben
einmaligen Hemmimpuls im Schritt nach der Aktion.
Beide VM-Arme nutzen Seed 90602 und dieselbe
Gastkonfiguration. Gepaarte Audits sind bei Schritt
2.500 und bei der gemeinsamen Explorationsgrenze von
25.000 eingerichtet. Bewegungszyklen und sichtbare
Funktionsaufrufe werden getrennt erfasst.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 25000 --motor-threshold
```

### Erste Modellminute mit langsamer Motorschwelle

Beide Arme bestanden das gepaarte Audit bei Schritt 2.500
mit identischem Startbild und gleicher Graphstruktur.
Die Aktionswahl war in beiden Armen nativ.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen | Längste Positionsalternation |
| --- | ---: | ---: | ---: | ---: |
| Standard-Motorschwelle | 1.036 | 4 | 5 | 5 |
| Langsame Motorschwelle | 119 | 8 | 497 | 12 |

Die langsamere Schwelle ging mit einer breiteren
Funktionsauswahl und weniger Aufrufen einher. Der Arm
rief Buch, Zählen, Zeichnen, Radieren, Seite, Muster,
Senden und Form auf. Er bewegte sich häufiger und
traf dabei häufiger eine Randbegrenzung. Die gemessene
Vielfalt beschreibt die Exploration dieser ersten
Modellminute. Eine nachhaltige Wiederverwendung ist
an diesem Checkpoint noch nicht belegt.

### Zweite Modellminute mit langsamer Motorschwelle

Das gepaarte Checkpoint-Audit für Schritte 2.501 bis
5.000 zeigt, dass sich die breitere erste Exploration
im nächsten Intervall nicht fortsetzte.

| Arm | Sichtbare Aufrufe | Zuvor benutzte Funktionen | Blockierte Bewegungen | Längster stationärer Aktionswechsel |
| --- | ---: | --- | ---: | ---: |
| Standard-Motorschwelle | 1.250 | Farbe | 0 | 47 |
| Langsame Motorschwelle | 0 | keine | 593 | 23 |

Der Standardarm wechselte zwischen Klicks und
Tastendrücken und rief ausschließlich Farbe auf.
Der langsamere Arm führte 593 Aufwärtsbewegungen
aus, die alle blockiert waren. Der Rückgang der
stationären Alternation ging in diesem Intervall
mit weniger Funktionsaufrufen einher. Der Vergleich
läuft bis Schritt 25.000 weiter.

## Erster gemeinsamer Messpunkt der Sechs-Stunden-Fortsetzung

Das Checkpoint-Audit bestätigte für Seed 90602 bei
Schritt 175.000 genau einen Neustart je Arm am
Stunden-Snapshot. Die folgende Tabelle umfasst die
zehn Modellminuten nach der Wiederaufnahme.

| Arm | Sichtbare Aufrufe | Zuvor benutzte Funktionen | Blockierte Bewegungen | Eintritte in Positionszyklen |
| --- | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 0 | 0 | 17.815 | 4.250 |
| Eingefroren | 0 | 0 | 4.154 | 1 |
| Zufall | 2.986 | 12 | 483 | 1.505 |

Der plastische Arm wählte 21.416-mal Aufwärtsbewegung
und 3.583-mal Abwärtsbewegung. Bei 1.557 Eintritten
in Positionszyklen meldete das Journal eine
Ausweichoption. Der eingefrorene Arm erreichte
8.308 stationäre Aktionswechsel am Stück. Der
Stunden-Snapshot setzte damit beide beobachteten
Verhaltensmuster fort. Ein Vorteil bei der
Wiederverwendung bleibt an diesem Messpunkt aus.

Am nächsten gemeinsamen Checkpoint bei Schritt 7.500
blieb das Muster bestehen. Im Intervall ab Schritt 5.000
rief der Standardarm erneut ausschließlich Farbe auf
(1.250 Aufrufe). Der langsamere Arm rief keine Funktion
auf und alle 600 Aufwärtsbewegungen wurden blockiert.
Die acht in der ersten Modellminute beobachteten
Funktionen wurden damit in den beiden folgenden
Intervallen im langsameren Arm nicht wieder aufgerufen.

### Erreichbare Bewegungsalternativen bei blockierten Aktionen

Das Intervallaudit zählt blockierte Richtungen und
prüft die aufgezeichneten Motorquoren am jeweiligen
Cursorstand. Ein bewegendes Alternativquorum erfordert
eine tatsächlich andere erreichbare Position.

| Intervall und Arm | Blockiert | Erreichbares Alternativquorum | Bewegendes Alternativquorum |
| --- | ---: | ---: | ---: |
| 5.000–7.500, Standard-Motorschwelle | 0 | 0 | 0 |
| 5.000–7.500, langsame Motorschwelle | 600 | 600 | 600 |
| 150.000–175.000, plastisch mit Losregel | 17.815 | 17.815 | 17.815 |
| 150.000–175.000, eingefroren | 4.154 | 0 | 0 |
| 150.000–175.000, Zufall | 483 | 294 | 248 |

Im plastischen Arm und bei langsamer Motorschwelle
war jede blockierte Aktion eine Aufwärtsbewegung
mit einer bereits vorhandenen bewegenden Alternative.
Im eingefrorenen Arm fehlte bei jeder blockierten
Abwärtsbewegung ein erreichbares Alternativquorum.
Die Daten grenzen den Engpass in diesen Intervallen
auf die Aktionswahl beziehungsweise die Verfügbarkeit
von Quoren ein. Die Auswertung verändert die
Aktionswahl und die lokalen Lernregeln nicht.

### Funktionsaufrufe nach dem ersten Positionswechsel

Das Intervall von Schritt 7.500 bis 10.000 enthält
den ersten regulären Positionswechsel bei Schritt
8.333. Der Standardarm kam auf 462 Funktionsaufrufe
(Farbe 459, Licht 2, Zeichnen 1). Der langsamere
Arm kam auf 39 (Farbe 37, Licht 1, Zeichnen 1).
Farbe und Licht waren für diesen Arm neu. Zeichnen
war die einzige zuvor beobachtete Funktion, die er
in diesem Intervall erneut aufrief.

Bei allen blockierten Bewegungen beider Arme lag
weiterhin ein Quorum für eine andere Position vor
(109 von 109 im Standardarm, 272 von 272 im
langsameren Arm). Die langsamere Variante zeigte
acht Wiedereintritte in Positionszyklen gegenüber
1.044 im Standardarm. Die beobachteten Aufrufe
belegen einzelne Wiederholungen und die Nutzung
weiterer Funktionen. Das Intervall enthält keine
Aufgabenprobe für situationsgerechte Auswahl.

### Zeitabstand zum ersten bewegenden Alternativquorum

Das Audit misst pro blockierter Bewegung die
Differenz zwischen dem global frühesten Quorum und
dem frühesten Quorum für eine andere erreichbare
Position. Ein Abstand von null bedeutet einen
exakten Gleichstand.

| Intervall und Arm | Bewegende Alternativen | Gleichstände | Median, µs | Maximum, µs |
| --- | ---: | ---: | ---: | ---: |
| 7.500–10.000, Standard-Motorschwelle | 109 | 0 | 5 | 67 |
| 7.500–10.000, langsame Motorschwelle | 272 | 1 | 37 | 82 |
| 150.000–175.000, plastisch mit Losregel | 17.815 | 1.154 | 12 | 15 |
| 150.000–175.000, eingefroren | 0 | 0 | – | – |
| 150.000–175.000, Zufall | 248 | 138 | 0 | 3.052 |

Eine Losregel für exakte Gleichstände kann im
plastischen Arm nur bei 1.154 der 17.815 blockierten
Schritte eine bewegende Alternative berücksichtigen.
Eine Auswahl aus Quoren innerhalb von 15 µs nach dem
ersten Quorum hätte in diesem aufgezeichneten
Intervall alle bewegenden Alternativen erfasst.
Das ist eine Aussage über gespeicherte Quorumszeiten.
Die Wirkung einer solchen Auswahl auf nachfolgende
Sensorbilder und lokale Gewichtsänderungen bleibt
im geschlossenen VM-Lauf zu prüfen.

## Nativer Vergleich mit 15 µs Quorumsfenster

Der Arm `joint-quorum-window` verwendet dieselbe
lokale Lernkonfiguration wie `joint-tie-break`.
Er lost unter allen Quoren bis einschließlich
15 µs nach dem ersten aus. Bei einem einzigen
Kandidaten wählt er ihn direkt. Ohne Quorum wartet er.
Der Abstand folgt aus dem vorherigen Audit des
plastischen Arms. Der Modus verwendet bei der
Auswahl weder Cursorposition noch Funktionsbelege.

Der Vergleich verwendet Seed 90602, identische
Gastkomponenten und denselben nativen Build für beide
Arme. Beide Läufe zielen auf 25.000 Schritte. Das
gepaarte Audit prüft alle 2.500 Schritte, vergleicht
Startbild und Graphinventar und validiert die
gewählte Aktion gegen die aufgezeichneten
Quorumszeiten. Das lokale Versuchsverzeichnis
`baby1-quorum-window.0rrutttj` enthält den verwendeten
Build und beide Kommandozeilen.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 25000 --from-step 22500 --quorum-window
```

## Vierarmvergleich mit Motoranpassung bis Minute 40

Der separate Vierarmvergleich mit Seed 90602 wurde
für Schritte 25.001 bis 100.000 gemeinsam geprüft.
Alle Arme hatten genau einen Neustart am
Explorationscheckpoint.

| Arm | Sichtbare Aufrufe | Zuvor benutzte Funktionen | Neue Funktionen | Blockierte Bewegungen | Eintritte in Positionszyklen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 0 | 0 | 0 | 53.532 | 12.545 |
| Native Motoranpassung | 31 | 3 | 1 | 5.446 | 63.294 |
| Eingefroren | 0 | 0 | 0 | 19.675 | 3.134 |
| Zufall | 8.962 | 12 | 0 | 1.403 | 4.529 |

Der Motoranpassungsarm rief Farbe, Zählen und Licht
erneut auf und nutzte Schreiben erstmals. Die
geringere Zahl blockierter Bewegungen ging mit
häufigeren Positionszyklen einher. Sichtbare
Funktionsaufrufe und Funktionsvielfalt blieben
deutlich unter der Zufallskontrolle. Eine
situationsgerechte Wiederverwendung ist an diesem
Zwischenstand nicht belegt.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 100000 --from-step 25000 \
  --motor-adaptation --include-controls
```

### Halbzeit des Motorvergleichs nach fünf Modellminuten

Im gemeinsamen Checkpoint bei Schritt 12.500 hatte
der langsamere Arm zehn Funktionen aufgerufen.
Im Standardarm waren es vier. Der langsamere Arm
hatte zugleich deutlich weniger sichtbare Aufrufe
und mehr blockierte Bewegungen.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen | Längste Positionsalternation |
| --- | ---: | ---: | ---: | ---: |
| Standard-Motorschwelle | 3.998 | 4 | 114 | 3.537 |
| Langsame Motorschwelle | 158 | 10 | 1.962 | 12 |

Von Schritt 10.001 bis 12.500 rief keiner der Arme
eine Funktion auf. Der Standardarm wechselte
durchgehend zwischen Aufwärts- und Abwärtsbewegung.
Der langsamere Arm verteilte seine Aktionen auf
Taste B und die beiden vertikalen Richtungen.
Die kumulierte Funktionsvielfalt erfasst damit die
bisherige Exploration. Sie sagt wenig über die
Aktivität im jeweils letzten Intervall aus.

### Erste Modellminute mit 15 µs Quorumsfenster

Der erste gepaarte Checkpoint bei Schritt 2.500
bestätigte dieselbe Startaufnahme und dasselbe
Graphinventar. Keiner der beiden Arme wurde
neugestartet oder vom Host in der Aktionswahl
korrigiert.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Losregel für exakte Gleichstände | 1 | 1 | 2.451 |
| 15 µs Quorumsfenster | 219 | 2 | 4 |

Der Standardarm rief Schreiben auf. Der Fensterarm
rief Zählen und Zeichnen auf. Bei Seed 90602
beseitigte das Fenster damit den größten Teil der
blockierten Bewegungen in der ersten Modellminute.
Ob sich die Funktionsnutzung über weitere Positionen
hält und in gezielte Wiederverwendung übergeht,
prüfen die folgenden Intervalle.

### Zweite Modellminute mit 15 µs Quorumsfenster

Von Schritt 2.501 bis 5.000 rief keiner der Arme
eine Funktion auf. Der Fensterarm wählte in allen
2.500 Schritten Taste B. Der Standardarm wählte
1.261-mal Abwärts- und 1.239-mal Linksbewegung.
Alle diese Bewegungen wurden blockiert. Das jeweils
früheste bewegende Alternativquorum lag in diesem
Intervall durchgehend 34 µs hinter dem ersten Quorum.

Das Zeitfenster war aus einem anderen Intervall des
plastischen Arms abgeleitet. Die neuen Daten zeigen
eine größere zeitliche Lücke im Standardarm und eine
starre Tastenwiederholung im Fensterarm. Das Fenster
verhinderte hier beobachtete Randkollisionen im
behandelten Arm. Die anfängliche Funktionsnutzung
setzte sich in der zweiten Modellminute nicht fort.

## Zieltextaufgabe nach zehn Modellminuten

Die vollständigen Checkpoints der beiden früheren
Zieltextversuche mit Seed 90602 wurden erneut geprüft.
In jedem Versuch zeigte die kontrollierte VM das
Ziel `ab`. Die Tabelle unterscheidet sichtbare
Funktionsaufrufe und bestätigte Zielsendungen.

| Anzeige | Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Zielsendungen | Zielsendungen nach Wiederherstellung |
| --- | --- | ---: | ---: | ---: | ---: |
| Text | Plastisch mit Losregel | 5.871 | 1 | 0 | 0 |
| Text | Eingefroren | 0 | 0 | 0 | 0 |
| Text | Zufall | 3.108 | 12 | 5 | 0 |
| Text mit Zeichenfeldern | Plastisch mit Losregel | 1.439 | 2 | 0 | 0 |
| Text mit Zeichenfeldern | Eingefroren | 1.110 | 5 | 0 | 0 |
| Text mit Zeichenfeldern | Zufall | 3.101 | 12 | 5 | 0 |

Im plastischen Arm entfielen die sichtbaren Aufrufe
bei reiner Textanzeige auf Schreiben und bei
Zeichenfeldern auf Zeichnen und Muster. Der
Zufallsarm stellte in beiden Versuchen 84 Notizen
wieder her. Keine dieser Wiederherstellungen führte
zu einer gewerteten Zielsendung. Die fünf
Zielsendungen je Zufallslauf zeigen, dass der
Zieltext auch ohne vollständige Bedienfolge
erreicht werden kann. Die plastischen Arme
hatten in keinem der beiden Aufbauten einen
Vorteil bei der Zielerfüllung.

Das Audit verglich die drei Arme jeweils innerhalb
derselben Gastversion. Die beiden Anzeigen liefen
mit unterschiedlichen Gastversionen. Die Werte
zwischen diesen Versionen beschreiben daher zwei
getrennte Versuche. Die lokalen Berichte liegen in
den Verzeichnissen `baby1-note-task.uQ1yUcqc` und
`baby1-note-symbols.OIBIlFwp` jeweils unter
`exploration/target-checkpoint-25000.json`.

### Quorumsfenster am ersten Positionswechsel

In der dritten Modellminute ohne Positionswechsel
blieben beide Arme ohne Funktionsaufruf. Der
Fensterarm wählte weiterhin ausschließlich Taste B.
Das nächste geprüfte Intervall von Schritt 7.501
bis 10.000 enthält den ersten regulären
Positionswechsel bei Schritt 8.333.

| Arm | Sichtbare Aufrufe | Zuvor benutzte Funktionen | Neue Funktionen | Blockierte Bewegungen |
| --- | ---: | --- | --- | ---: |
| Losregel für exakte Gleichstände | 7 | keine | Zeichnen, Licht | 1.090 |
| 15 µs Quorumsfenster | 382 | Zeichnen | Schreiben | 1.038 |

Von den 382 Aufrufen im Fensterarm entfielen 349
auf Schreiben und 33 auf Zeichnen. Im Standardarm
entfielen sechs auf Zeichnen und einer auf Licht.
Beide Arme nutzten nach dem Wechsel wieder
Funktionen. Der Fensterarm kam häufiger zum Aufruf,
blieb in diesem Intervall aber ähnlich oft an
Bewegungsgrenzen hängen wie der Standardarm.

### Halbzeit des Quorumsvergleichs

Bei Schritt 12.500 waren fünf Modellminuten
abgeschlossen. Beide Arme hatten drei unterschiedliche
Funktionen aufgerufen. Der Fensterarm kam insgesamt
auf 1.147 sichtbare Aufrufe bei 2.680 blockierten
Bewegungen. Der Standardarm kam auf acht Aufrufe
bei 8.918 blockierten Bewegungen.

Im Intervall von Schritt 10.001 bis 12.500 rief der
Fensterarm 546-mal Schreiben auf. Alle sichtbaren
Aufrufe betrafen dieselbe Funktion. Der Standardarm
rief in diesem Intervall keine Funktion auf.
Das Fenster erhöhte in diesem Lauf die Aufrufzahl.
Die Zahl unterschiedlicher Funktionen war am
Halbzeitpunkt in beiden Armen gleich.

### Abschluss des Schwellenvergleichs nach zehn Modellminuten

Beide Arme erreichten den gemeinsamen Checkpoint
bei Schritt 25.000. Die kumulierten Werte erfassen
die drei vorgesehenen Positionen.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen | Längste Positionsalternation |
| --- | ---: | ---: | ---: | ---: |
| Standard-Motorschwelle | 8.080 | 6 | 114 | 7.703 |
| Langsame Motorschwelle | 186 | 11 | 6.065 | 12 |

Der letzte Funktionsaufruf des langsameren Arms
lag vor dem Checkpoint bei Schritt 17.500. Die
abschließenden drei Modellminuten blieben ohne
sichtbaren Aufruf. Der Standardarm rief Seite
auch in den späteren Intervallen wiederholt auf.
Die langsamere Schwelle erweiterte die bisher
beobachtete Funktionsauswahl und verkürzte
Positionsalternationen. Die seltenen Aufrufe und
häufigeren Randkollisionen zeigen den Zielkonflikt
dieses Aufbaus. Eine gezielte Wiederverwendung
wurde im Vergleich nicht nachgewiesen.

### Zweiter gemeinsamer Messpunkt der Sechs-Stunden-Fortsetzung

Alle drei Arme erreichten Schritt 200.000
(80 Minuten gesamte Modellzeit). Die Tabelle
umfasst Schritte 175.001 bis 200.000.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen | Blockierungen mit bewegendem Alternativquorum |
| --- | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 0 | 0 | 17.873 | 17.873 |
| Eingefroren | 0 | 0 | 9.680 | 4.832 |
| Zufall | 3.020 | 12 | 481 | 276 |

Der plastische Arm blieb auch im zweiten Intervall
ohne Funktionsaufruf. Bei jeder blockierten Bewegung
war weiterhin ein anderes Bewegungsquorum vorhanden.
Beim eingefrorenen Arm trat nun in etwa der Hälfte
der blockierten Schritte eine solche Alternative
auf. Im vorigen Intervall gab es dort keine.
Die beobachtete Quorumslage hängt damit auch vom
Intervall ab. Die Zufallskontrolle nutzte erneut
alle zwölf Funktionen.

## Quorumsfenster mit lokaler Motorrückmeldung

Im ursprünglichen Quorumsvergleich rief der
Fensterarm zwischen Schritt 15.001 und 17.500
351-mal eine Funktion auf, darunter erstmals
Buch und Radieren. Gleichzeitig verzeichnete er
1.927 blockierte Bewegungen. Der Standardarm
rief in diesem Intervall keine Funktion auf
und verzeichnete 1.057 Blockierungen.

Die bestehende lokale Motorrückmeldung kann
jetzt mit dem nativen Quorumsfenster kombiniert
werden. Nur eine in der VM als blockiert erfasste
Bewegung löst den Hemmimpuls für die betroffene
Motorgruppe im Folgeschritt aus. Die Auswahl der
Aktion bleibt beim Modell. Der gepaarte Versuch
vergleicht das gleiche 15-µs-Fenster mit und ohne
Rückmeldung bei Seed 90602 und identischer
Gastumgebung bis Schritt 25.000. Das Audit
prüft die Rückmeldung und lehnt zusätzliche
Hostkorrekturen in beiden Armen ab.

Der Aufbau liegt lokal unter
`baby1-quorum-feedback.FAkkz1An`. Das native
Binary wird aus festgehaltenen Git-Ständen
gebaut. Der Versuch startet nach dem gemeinsamen
Endpunkt des laufenden Quorumsfenster-Vergleichs.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 25000 --quorum-feedback
```

### Quorumsvergleich nach acht Modellminuten

Bei Schritt 20.000 hatte der Fensterarm kumuliert
2.056 sichtbare Aufrufe über fünf Funktionen,
der Standardarm acht Aufrufe über drei Funktionen.
Im jüngsten Intervall von Schritt 17.501 bis 20.000
hatten beide Arme weder sichtbare Funktionsaufrufe
noch erfolgreiche Bewegungen. Alle 2.500 Bewegungen
je Arm wurden blockiert. Ein bewegendes Quorum
lag im Standardarm durchgehend 12 µs, im
Fensterarm durchgehend 31 µs hinter dem ersten Quorum.

Der Zeitpunktunterschied beruht auf zwei bereits
auseinandergelaufenen Zustandsverläufen. Im
Fensterarm fiel die Alternative in diesem Intervall
außerhalb der 15-µs-Auswahl. Der Befund ergänzt
den geplanten Vergleich mit Rückmeldung aus der
Umgebung. Er belegt keine Wirkung dieser Rückmeldung.

## Laufzeitprofil der geschlossenen VM-Schleife

Ein eigener Durchlauf mit dem bereits verwendeten
nativen Quorumsfenster-Build und Seed 90602 erfasste
128 Modellschritte. Der Checkpoint wurde mit dem
regulären Journal-Audit geprüft. Die Zeiten sind
inklusiv je Phase gemessen. Boot und Checkpoint-
Speicherung sind aus der Schleifenzeit ausgeschlossen.

| Phase | Hostzeit für 128 Schritte | Anteil an der Schleifenzeit |
| --- | ---: | ---: |
| Modellschritt einschließlich Übergabe des Bilds | 4,789 s | 32,8 % |
| Aktionsausführung einschließlich frischer Bildprüfung | 1,397 s | 9,6 % |
| Prüfung auf stabiles Folgebild | 8,412 s | 57,6 % |
| Gesamte gemessene Schleife | 14,599 s | 100 % |

Die Folgebildprüfung las 434 Bilder, im Mittel 3,39
pro Modellschritt. Die vorgesehenen Warteintervalle
zwischen diesen Abfragen summierten sich auf
6,120 s. Bei 24 ms Modellzeit pro Schritt
entsprach die gemessene Schleife 3,072 s Modellzeit.
Die größte gemessene Phase war damit die
Folgebildprüfung. Die Messung gilt für diesen
kurzen Lauf unter Hintergrundlast. Sie verändert
weder die Bildprüfung noch die VM-Eingaben.
Der lokale Rohbericht liegt unter
`baby1-vm-timing.ubbt9lc5/timing.json`.

## Optische Positionsprüfung für Folgebilder

Zwei Läufe mit identischem Seed, Build und
Gastmanifest unterschieden sich erstmals bei
Schritt 35 im Folgebild. Eingangsbild, native
Abwärtsaktion und protokollierte Zielposition
stimmten an diesem Schritt überein. In einem Lauf
galten zwei gelesene Bilder als stabil, im anderen
waren vier Abfragen nötig. Über 128 Schritte
unterschieden sich 90 Folgebilder, 47 Funktions-
oder Tastenquittungen und 27 Cursorpositionen.

Mit `--verify-rendered-cursor` akzeptiert der
VM-Treiber ein Folgebild erst nach zwei gleichen
Abfragen, wenn auch die gezeichnete Cursorposition
im Bild der erwarteten Position entspricht. Der
Modus wird im Manifest erfasst und prüft beim
Audit die Cursorposition im gespeicherten
Checkpoint. Bestehende Läufe verwenden ihre
ursprüngliche Abfragebedingung.

Zwei weitere 128-Schritte-Läufe mit der optischen
Prüfung erreichten den gemeinsamen Endpunkt.
Alle Aktionen im Hinblick auf Cursorposition und
Gastquittung stimmten überein. Vier Folgebilder
wichen ab, und native Modellresultate blieben in
76 Schritten verschieden. Beide Läufe zählten
29 sichtbare Funktionsaufrufe. Die Prüfung
verhindert die Akzeptanz eines stabilen Bilds
mit alter Cursorposition. Vollständige
Reproduzierbarkeit der Bilder und der
Modellcheckpoint-Bytes wurde noch nicht erreicht.
Die lokalen Journale liegen unter
`baby1-optical-cursor.zo3vw9ms`.

### Abschluss des Quorumsvergleichs nach zehn Modellminuten

Beide Arme erreichten Schritt 25.000. Ein
Zustandswechsel im Monitor meldete zunächst einen
vorzeitigen Stopp, weil ein Arm bereits regulär
fertig war, während der andere noch lief. Die
abschließenden Checkpoints wurden danach direkt
aus den beiden vorhandenen Journalen geprüft.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Losregel für exakte Gleichstände | 8 | 3 | 17.832 |
| 15 µs Quorumsfenster | 2.056 | 5 | 13.755 |

In den letzten drei Modellminuten rief keiner der
Arme eine Funktion auf. Der Fensterarm kam über
die gesamte Exploration häufiger zu Aufrufen,
beendete das Zeitfenster aber ohne weitere
Funktionsnutzung. Der Abschlussbericht schaltet
den separat vorbereiteten Vergleich mit lokaler
Motorrückmeldung frei.

Der Abschlussaudit kann jetzt mit `--wait-seconds`
auf die einzeln publizierten Checkpoints warten.
Ein Arm, der seinen Zielcheckpoint bereits erreicht
hat, gilt als fertig, während das Audit weiter auf
die ausstehenden Arme wartet. Es liest die
Checkpoint-Marker und prüft anschließend alle
zugehörigen Journale. Ein abgelaufenes Zeitlimit
benennt die noch ausstehenden Arme. Der Audit
stoppt oder startet keine VM-Prozesse.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 25000 --from-step 22500 \
  --quorum-feedback --wait-seconds 14400
```

### Systemzeiger als Quelle verbleibender Bildabweichungen

Bei zwei weiteren 128-Schritte-Läufen mit
Cursorprüfung wichen fünf Folgebilder voneinander
ab. Die erste Abweichung lag bei Schritt 38
innerhalb von 16 × 23 Pixeln an der Cursorposition
(404, 664). Im Differenzbild war die Form des
weißen Systemzeigers sichtbar. Die gezeichnete
Cursorposition, gewählte Aktion und Gastquittung
stimmten in diesem Schritt überein.

In einem getrennten Gast-Build blendet ein
GTK-`realize`-Handler den Systemzeiger des
Zeichenfensters aus:

```python
window = widget.get_window()
cursor = Gdk.Cursor.new_for_display(window.get_display(), Gdk.CursorType.BLANK_CURSOR)
window.set_cursor(cursor)
```

Der Baby-1-Cursor wird weiter vom Gast gezeichnet
und mit der optischen Positionsprüfung kontrolliert.
Zwei Läufe dieses Builds mit Seed 90602 und je
128 Schritten reproduzierten alle Eingangs- und
Folgebilder, Aktionen, Gastquittungen, nativen
Resultate sowie den Modellcheckpoint exakt.
In beiden Läufen trat ein sichtbarer
Funktionsaufruf auf. Damit ist die Wiederholung
innerhalb dieses Gast-Builds geprüft. Die
Laufresultate sind wegen des geänderten
Sensorbilds nicht direkt mit den bisherigen
Gastversionen vergleichbar.

Bildpaare und Differenzbild liegen lokal unter
`baby1-optical-frames.ngeisg84`. Der alternative
Gast und die beiden wiederaufgenommenen Läufe
bis Schritt 2.500 liegen unter
`baby1-painted-cursor.39DZlcW9`. Laufende
Vergleiche behalten ihren bisherigen Gast-Build.

### Erste Modellminute mit kombinierter Motorrückmeldung

Beide Arme mit 15-µs-Quorumsfenster erreichten
Schritt 2.500 und bestanden den gepaarten Audit.
Die Variante mit Rückmeldung quittierte 493
Hemmimpulse nach blockierten Bewegungen.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Quorumsfenster | 1.203 | 2 | 4 |
| Quorumsfenster mit Motorrückmeldung | 5 | 3 | 493 |

Die erste Rückmeldung folgte auf eine blockierte
Aufwärtsbewegung bei Schritt 9. Die erste
abweichende Modellaktion erschien bei Schritt 15
bei noch gleichem Eingangsbild. Die Eingangsbildfolge
wich ab Schritt 16 ab. Der Rückmeldungsarm nutzte
zusätzlich Schreiben, hatte aber deutlich weniger
sichtbare Aufrufe und mehr blockierte Bewegungen.
Dieser erste Messpunkt zeigt damit keinen Vorteil
bei der Aufrufzahl. Der abschließende Vergleich
umfasst alle drei vorgesehenen Positionen.

## Geplante Fortsetzung bis 24 Stunden Modellzeit

Die drei Arme des ursprünglichen Langzeitvergleichs
laufen weiterhin zur Sechs-Stunden-Marke
(900.000 Schritte). Der lokale Fortsetzungsprozess
`continue-day.py` wartet auf diese drei Checkpoints.
Er startet Phase D erst nach dem Abschluss der
bisherigen Prozesse und dem gemeinsamen Audit von
Schritt 900.000. Vor der Wiederaufnahme kopiert und
vergleicht er alle drei Laufverzeichnisse unter
`six-hour-snapshots`.

Phase D setzt dieselben VM- und Modellzustände mit
dem bereits verwendeten nativen Build bis Schritt
3.600.000 fort. Das sind 24 Stunden gesamte
Modellzeit. Je 25.000 Schritte wird ein Checkpoint
gesichert. Gemeinsame Audits sind für 12, 18 und
24 Stunden Modellzeit vorgesehen und werten die
Aktionen ab dem Sechs-Stunden-Checkpoint aus.
Der Vergleich prüft, ob die Funktionsnutzung und
Wiederverwendung bei fortgesetztem lokalen Lernen
über längere Zeiträume auftreten. Die 24-Stunden-
Auswertung hat noch nicht begonnen.

### Wiederaufnahme ohne Systemzeiger bis Schritt 2.500

Beide optisch kontrollierten Läufe wurden bei
Schritt 128 aus den jeweiligen Modell- und
VM-Checkpoints wiederaufgenommen. Der Audit
bestätigte in beiden Läufen genau diesen
Neustart und den Endpunkt bei Schritt 2.500.

Über alle 2.500 Schritte stimmten Eingangs- und
Folgebild-Hashes, native Modellresultate,
Aktionsquittungen und Cursorpositionen exakt
überein. Die abschließenden Modellcheckpoint-
Dateien hatten denselben Hash. Beide Läufe
erzielten genau einen sichtbaren Aufruf
(Schreiben) und 794 blockierte Bewegungen.
Damit ist die Reproduzierbarkeit über eine
Modellminute mit einer Wiederaufnahme für
diesen Seed und diesen Gast-Build bestätigt.
Ein Lernerfolg geht daraus nicht hervor.

### Systemzeiger über die reguläre CLI ausblenden

Die Option `--painted-cursor-only` erzeugt für
den jeweiligen VM-Start dieselbe Gastquelle wie
der geprüfte separate Build. Bootskript und
Standardgast bleiben bytegleich. Das Manifest
identifiziert die erzeugte Gastquelle und die
Wiederaufnahme verwendet dieselbe Variante.
Mit `--verify-rendered-cursor` bleibt die
Kontrolle des gezeichneten Cursors aktiv.

```sh
python3 -B -m baby1_workbench.study "$WORK/guest" \
  --seed 90602 --arm joint-quorum-window --block-steps 8333 \
  --steps 2500 --every 2500 --painted-cursor-only --verify-rendered-cursor
```

### Zweite Modellminute mit kombinierter Motorrückmeldung

Im laufenden Vergleich mit der bisherigen
Gastversion rief der Arm ohne Motorrückmeldung
zwischen Schritt 2.501 und 5.000 insgesamt
834-mal Zeichnen auf. Er verzeichnete keine
blockierte Bewegung. Der Rückmeldungsarm rief
in diesem Intervall keine Funktion auf. Er
verzeichnete 535 blockierte Bewegungen und
1.241 Wiedereintritte in Positionszyklen.
Der Unterschied der ersten Minute setzte
sich bei unveränderter Ausgangsposition fort.

## Einstündige Zieltextaufgabe im Gast ohne Systemzeiger

Drei gepaarte VM-Läufe mit Seed 90602 prüfen die
Aufgabe „Speichern, lesen und senden: ab“ über
150.000 Schritte. Der plastische Arm verwendet
das native 15-µs-Quorumsfenster. Ihm stehen ein
ab dem Start eingefrorener Arm und ein Zufallsarm
gegenüber. Alle drei sehen dieselbe Aufgabe mit
denselben Zeichenfeldern. Der Systemzeiger ist
ausgeblendet, und die gemalte Cursorposition
wird in Folgebildern geprüft.

Der gemeinsame Audit prüft die Aufgabe im Manifest,
die identische anfängliche Anzeige und das gleiche
Graphinventar. Die Messpunkte liegen bei 2.500,
25.000 und 150.000 Schritten. Der Stundenbericht
zählt Zielsendungen und Zielsendungen nach
erfolgreicher Wiederherstellung zusätzlich im
Intervall nach dem Explorationscheckpoint. Damit
bleiben frühe Zufallstreffer von der späteren
Aufgabenausführung unterscheidbar.

Die laufenden Gäste und ihre Startbefehle liegen
lokal unter `baby1-painted-task-hour.fpz5rhmo`.
Ergebnisse dieses Vergleichs stehen noch aus.

```sh
python3 -B -m baby1_workbench.checkpoint_report "$WORK" \
  --seed 90602 --at-step 150000 --from-step 25000 --quorum-controls
```

### Vierarmvergleich bis Minute 52

Das nächste gemeinsame Intervall des separaten
Motoranpassungsversuchs umfasst Schritte
100.001 bis 130.000. Die Aufrufe wurden vom
vorherigen Audit abgegrenzt.

| Arm | Sichtbare Aufrufe | Genutzte Funktionen | Blockierte Bewegungen | Eintritte in Positionszyklen |
| --- | ---: | --- | ---: | ---: |
| Plastisch mit Losregel | 0 | – | 18.566 | 6.654 |
| Native Motoranpassung | 2 | Licht | 0 | 29.988 |
| Eingefroren | 1 | Zeichnen | 0 | 2 |
| Zufall | 3.589 | alle zwölf | 496 | 1.788 |

Der plastische Arm mit Motoranpassung benutzte
Licht erneut. Er verbrachte nahezu das ganze
Intervall in Positionszyklen, obwohl keine
Bewegung blockiert wurde. Der eingefrorene Arm
nutzte Zeichnen in diesem Lauf erstmals.
Der Stundenendpunkt wird weiterhin für alle
vier Arme gemeinsam geprüft.

### Erste Modellminute der Zieltextaufgabe ohne Systemzeiger

Der gemeinsame Checkpoint bei Schritt 2.500 bestätigte
die gleiche Aufgabenanzeige und das gleiche
Graphinventar in allen drei Armen.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen | Notiz-Wiederherstellungen | Zielsendungen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plastisch mit Quorumsfenster | 5 | 1 | 2.263 | 0 | 0 |
| Eingefroren | 0 | 0 | 0 | 0 | 0 |
| Zufall | 298 | 6 | 36 | 30 | 0 |

Der plastische Arm nutzte ausschließlich Muster.
Die Zufallskontrolle erreichte bereits mehrere
Wiederherstellungen, aber keine Sendung des exakten
Zieltexts. Keiner der Arme vollendete die gewertete
Bedienfolge. Der einstündige Vergleich läuft weiter.

### Halbzeit des Quorumsfensters mit und ohne Motorrückmeldung

Beide Arme erreichten Schritt 12.500. Die
Rückmeldungsvariante nutzte bisher sechs
Funktionen, die Kontrollvariante drei.

| Arm | Sichtbare Aufrufe | Unterschiedliche Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Quorumsfenster | 2.143 | 3 | 4 |
| Quorumsfenster mit Motorrückmeldung | 1.617 | 6 | 1.787 |

Im Intervall von Schritt 10.001 bis 12.500 rief
der Rückmeldungsarm 971-mal Form auf. Der
Kontrollarm rief keine Funktion auf. In diesem
Intervall war in beiden Armen keine Bewegung
blockiert. Die größere bisherige Funktionsvielfalt
des Rückmeldungsarms ging mit einer starken
Konzentration auf Form im jüngsten Intervall
einher. Der Vergleich läuft bis Schritt 25.000
weiter.

### Zieltextaufgabe nach vier Modellminuten

Im gemeinsamen Intervall zwischen Schritt 2.500
und 10.000 riefen der plastische Quorumsfenster-Arm
und der eingefrorene Arm keine Funktion auf.
Beim plastischen Arm wurden 7.464 der 7.500
Aktionsschritte durch eine Bewegungsgrenze
blockiert. Die Zufallskontrolle erreichte 938
sichtbare Aufrufe über elf Funktionen und
sendete dreimal den Zieltext `ab`. Keine
dieser Zielsendungen erfüllte das Kriterium
einer vorherigen Wiederherstellung.

Der Messpunkt enthält den ersten regulären
Positionswechsel. Der plastische Arm setzte die
Aufgabe im geprüften Intervall nicht erfolgreich
um. Die Zufallskontrolle zeigt erneut, dass die
Zielsendung und die vollständige Notizfolge
unterschiedliche Erfolgsmaße sind.

### Quorumsfenster nach sieben Modellminuten

Der gepaarte Zwischenstand bei Schritt 17.500 umfasst weiterhin Seed 90602.
Beide Arme verwenden dasselbe feste Quorumsfenster. Nur der zweite Arm
erhält lokale Motorrückmeldung bei blockierter Bewegung.

| Arm | Sichtbare Aufrufe insgesamt | Entdeckte Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Quorumsfenster | 2.583 | 4 | 4 |
| Quorumsfenster mit Motorrückmeldung | 3.288 | 6 | 1.787 |

Zwischen Schritt 15.001 und 17.500 entfielen alle 440 sichtbaren Aufrufe
des Kontrollarms auf die neu entdeckte Funktion Radieren. Alle 670
sichtbaren Aufrufe des Rückmeldungsarms entfielen auf die zuvor
entdeckte Funktion Form. In diesem Intervall war in beiden Armen
keine Bewegung blockiert. Beide Arme blieben damit in diesem Abschnitt
bei jeweils einer Funktion. Der Endpunkt der Exploration liegt bei
Schritt 25.000. Die Wiederverwendung nach der Exploration wird separat
gemessen.

Bei Schritt 20.000 meldete die Intervallauswertung zwischen
Schritt 17.501 und 20.000 in beiden Armen null tatsächliche
Cursorbewegungen. Der Kontrollarm rief 1.184-mal Radieren auf.
Der Rückmeldungsarm drückte in allen 2.500 Schritten B und rief
keine sichtbare Funktion auf. Das gleiche Audit zählte im
vorherigen Intervall sechs Bewegungen im Rückmeldungsarm
und keine im Kontrollarm. Die Intervallberichte zählen
Positionswechsel anhand der validierten Cursorposition vor
und nach jeder Aktion.

### Zieltext-Aufgabe nach sechs Modellminuten

Im Vergleich mit softwaregezeichnetem Mauszeiger wurden die
Schritte 10.001 bis 15.000 aus den gemeinsamen Checkpoints
ausgewertet. Der Gast zeigte das Ziel weiterhin an.

| Arm | Cursorwechsel | Blockierte Bewegungen | Sichtbare Aufrufe | Exakte Zielsendungen | Wiederhergestellte Zielsendungen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lokale Plastizität und Quorumsfenster | 0 | 5.000 | 0 | 0 | 0 |
| Eingefroren | 2.500 | 0 | 0 | 0 | 0 |
| Zufall | 2.372 | 110 | 503 | 1 | 0 |

Im plastischen Arm scheiterte in diesem Intervall jede Bewegung
an der Positionsgrenze. Der eingefrorene Arm bewegte den Cursor
in der Hälfte der Schritte und erreichte keine sichtbare Funktion.
Die Zufallskontrolle erzeugte eine exakte Zielsendung ohne
Wiederherstellung. In keinem Arm wurde die vollständige
Zielsequenz im Intervall beobachtet. Der Stundenlauf läuft weiter.

### Gemeinsamer Messpunkt bei 90 Modellminuten

Die Sechs-Stunden-Fortsetzung erreichte in allen drei Armen
Schritt 225.000. Die Tabelle umfasst die 25.000 Schritte seit
dem Messpunkt bei 80 Modellminuten.

| Arm | Sichtbare Aufrufe | Zuvor benutzte Funktionen im Intervall | Cursorwechsel | Blockierte Bewegungen |
| --- | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 0 | 0 | 7.201 | 17.799 |
| Eingefroren | 0 | 0 | 4.165 | 8.314 |
| Zufall | 2.998 | 12 | 11.739 | 684 |

Die beiden Modellarme bewegten den Cursor während des
Intervalls wiederholt. Beide erzeugten null Klicks. Die
Zufallskontrolle erzeugte 3.158 Klicks und rief alle zwölf
bereits beobachteten Funktionen auf.

Im separaten Quorumsversuch zwischen Modellminute acht
und neun blieb der Cursor erneut in beiden Armen stehen.
Der Kontrollarm rief 1.253-mal Radieren auf. Der Arm mit
Motorrückmeldung drückte zum zweiten Mal in Folge an allen
2.500 Schritten B und erzielte keinen sichtbaren Aufruf.

Die Audit-Ausgabe unterscheidet ein beliebiges Klick-Quorum
von einem Klick-Quorum innerhalb des Auswahlfensters. Zwischen
Schritt 200.001 und 225.000 bildete der plastische Arm 8.325
Klick-Quoren. In jedem dieser Schritte war ein anderes Quorum
früher. Damit lag kein Klick-Quorum in der exakten frühesten
Gruppe. Im eingefrorenen Arm entstand kein Klick-Quorum.
Die Zufallskontrolle verwendet eine unabhängige Aktionsauswahl.

Zwischen Schritt 20.001 und 22.500 lag Klick bei der
Quorumsfenster-Kontrolle in allen 2.500 Schritten im
15-Mikrosekunden-Fenster und wurde 1.276-mal gewählt.
Mit Motorrückmeldung entstand in diesem Intervall kein
Klick-Quorum. Die Messung unterscheidet das zeitliche
Verdrängen eines vorhandenen Quorums vom Ausbleiben des
Quorums selbst.

Alle 8.325 Klick-Quoren im plastischen 80–90-Minuten-Intervall
lagen genau 22 Mikrosekunden hinter dem ersten Quorum. In allen
diesen Schritten wurde Aufwärts gewählt. Auf den aufgezeichneten
Quoren hätte das bereits erprobte Fenster von 15 Mikrosekunden
keines dieser Klick-Quoren erfasst. Ein Fenster ab 22 Mikrosekunden
erfasst sie und behält gleichzeitig das frühere Aufwärts-Quorum.
Je nach Schritt kommen weitere Richtungen hinzu. Diese Auswertung
hält die aufgezeichneten Quoren fest. Die Aktionsfolge und das
Lernverhalten bei einem tatsächlich veränderten Fenster bleiben
experimentell zu prüfen.

### Gepaarter Stundenlauf mit 15 und 22 Mikrosekunden

Beide Arme beginnen mit Seed 90602 und verwenden denselben
nativen Build, dieselbe Zieltextaufgabe `ab` und denselben
Gast mit überprüftem softwaregezeichnetem Mauszeiger.
Die Fensterbreite ist der einzige Unterschied im
Versuchsaufbau. Je Arm sind 150.000 Schritte und
Checkpoints in Abständen von 2.500 Schritten vorgesehen.
Die Versuchsargumente und die Framework-Revision liegen
im lokalen Verzeichnis `baby1-window-22.Tzkya4Fg`.

```sh
PYTHONPATH=research python3 -B -m baby1_workbench.checkpoint_report \
  "$WORK" --seed 90602 --at-step 2500 --quorum-widths --wait-seconds 1800
```

Der gepaarte Bericht prüft die Manifeste, das erste
gemeinsame Gastbild und die Netzwerktopologie. Er
meldet Funktionsaufrufe und exakte Zielsendungen.
Für spätere Checkpoints kann `--from-step` die
Auswertung auf das Intervall nach der Exploration begrenzen.

### Abschluss der Exploration mit Motorrückmeldung

Beide Arme mit demselben 15-Mikrosekunden-Fenster erreichten
Schritt 25.000. Die lokale Rückmeldung bei blockierter
Bewegung änderte den Verlauf der Exploration.

| Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: |
| Quorumsfenster | 6.205 | 4 | 4 |
| Quorumsfenster mit Motorrückmeldung | 3.288 | 6 | 1.787 |

In den letzten drei Modellminuten stand der Cursor in beiden
Armen. Im Kontrollarm lag Klick bei allen 7.500 Schritten
im Auswahlfenster und führte zu 3.622 sichtbaren Aufrufen
von Radieren. Im Rückmeldungsarm entstand in demselben
Intervall kein Klick-Quorum. Er wählte 7.500-mal B. Die
zusätzlichen Entdeckungen des Rückmeldungsarms gingen
mit weniger sichtbaren Aufrufen und Stillstand gegen Ende
der Exploration einher. Der Vergleich umfasst Seed 90602.

### Zieltext-Aufgabe nach neun Modellminuten

Zwischen Schritt 17.501 und 22.500 blieb der plastische Arm
an der Positionsgrenze. In allen 5.000 Schritten bildete
er ein Klick-Quorum. Je 2.500-mal lag es 154 beziehungsweise
167 Mikrosekunden hinter dem ersten Quorum. Deshalb wäre
auch mit dem 22-Mikrosekunden-Fenster auf diesen aufgezeichneten
Schritten kein Klick in die Auswahl gekommen.

Der eingefrorene Arm bewegte den Cursor 2.500-mal. Seine
1.250 Klick-Quoren folgten mit 45 beziehungsweise 120
Mikrosekunden Abstand. Beide Modellarme erzeugten in diesem
Intervall null sichtbare Funktionsaufrufe. Die Zufallskontrolle
erreichte 597 Aufrufe. Keiner der drei Arme sendete in diesem
Intervall den exakten Zieltext. Die Messung betrifft den
vorher begonnenen Dreiarm-Lauf. Der neue Vergleich der beiden
Fensterbreiten verwendet eigene VM-Instanzen.

Der erste gemeinsame Checkpoint bei Schritt 2.500 bestätigt
das gleiche Startbild, dieselbe Netzwerktopologie und identische
Versuchsparameter abgesehen von der Fensterbreite.

| Fenster | Sichtbare Aufrufe | Entdeckte Funktionen | Blockierte Bewegungen | Exakte Zielsendungen |
| --- | ---: | --- | ---: | ---: |
| 15 µs | 5 | Muster | 2.263 | 0 |
| 22 µs | 6 | Muster | 2.258 | 0 |

Die beiden Arme wählten bei Schritt 115 erstmals
unterschiedliche Aktionen bei identischem Bild und identischen
Quorumszeiten. Am Ende der ersten Modellminute lag die Zahl
der blockierten Bewegungen in beiden Armen über 90 Prozent
aller Schritte. Der Stundenvergleich läuft weiter.

### Vollständiges Wiederverwendungsintervall im Vierarm-Lauf

Alle vier Arme erreichten den Stundencheckpoint bei Schritt
150.000. Die folgende gepaarte Auswertung umfasst die
50 Modellminuten nach der Exploration, von Schritt 25.001
bis 150.000, mit Seed 90602.

| Arm | Sichtbare Aufrufe | Aus der Exploration erneut genutzte Funktionen | Positionswechsel | Wiedereintritte in Positionszyklen |
| --- | ---: | ---: | ---: | ---: |
| Native Losregel | 0 | 0 | 35.771 | 20.843 |
| Lokale Motoranpassung | 33 | 3 | 119.477 | 113.276 |
| Eingefroren | 1 | 0 | 24.395 | 3.136 |
| Zufall | 14.962 | 12 | 60.377 | 7.512 |

Die Motoranpassung ermöglichte in diesem Seed einzelne
erneute Funktionsaufrufe. Gemessen an Aufrufen und abgedeckten
Funktionen blieb sie deutlich hinter der Zufallskontrolle.
Rund 95 Prozent ihrer Positionswechsel waren Wiedereintritte
in Zweierzyklen. Wiederverwendung ist hier über erneut
beobachtete Funktionsaufrufe operationalisiert. Gezielte
Auswahl und ein Vorteil gegenüber Zufall bleiben offen.

### Ende der Exploration im Dreiarm-Zieltextlauf

Der gemeinsame Checkpoint bei Schritt 25.000 fasst die
ersten zehn Modellminuten der Zieltextaufgabe zusammen.

| Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Exakte Zielsendungen | Wiederhergestellte Zielsendungen |
| --- | ---: | ---: | ---: | ---: |
| Lokale Plastizität und Quorumsfenster | 5 | 1 | 0 | 0 |
| Eingefroren | 0 | 0 | 0 | 0 |
| Zufall | 2.963 | 12 | 5 | 0 |

In der letzten Minute bildete der plastische Arm weiter
2.500 Klick-Quoren, je zur Hälfte mit 154 und 167 µs
Verzögerung. Er bewegte den Cursor einmal und löste keine
sichtbare Funktion aus. Die Zufallskontrolle erreichte
329 sichtbare Aufrufe und eine exakte Zielsendung in
diesem Intervall. Der Stundenlauf prüft weiter, ob ein Arm
die vollständige Zielsequenz nach der Exploration ausführt.

Am zweiten gemeinsamen Checkpoint bei Schritt 5.000
hatten beide Arme seit Schritt 2.500 jeweils 2.500
blockierte Bewegungen und keinen Positionswechsel.
Jeder Arm bildete 2.500 Klick-Quoren, davon je 1.250
mit 154 µs und 167 µs Abstand zum ersten Quorum.
Keines fiel in das jeweilige Auswahlfenster.
Beide Arme blieben in dieser Modellminute ohne
sichtbaren Funktionsaufruf und ohne exakte Zielsendung.
Die zuvor in der Dreiarm-Aufgabe beobachteten Abstände
traten damit auch im laufenden Fenstervergleich auf.

Die erneute Auswertung der aufgezeichneten Quoren zeigt,
warum das breitere Fenster den Stillstand in dieser Minute
nicht auflöste. Beide Cursor standen bei (1199, 679).
Bei beiden Armen lag das erste Quorum für eine tatsächlich
bewegende Aktion in je 1.250 Schritten 42 µs beziehungsweise
55 µs nach dem ersten Quorum. Bei 22 µs gab es in keiner
der beiden Folgen eine bewegende Auswahloption. Bei 55 µs
wäre je Schritt eine solche Option hinzugekommen. Das Klick-Quorum
wäre weiterhin außerhalb des Fensters geblieben. Ein Klick an
der beobachteten Cursorposition würde im Gast das Feld Seite
treffen. Die Rechnung verwendet die aufgezeichnete Position
und Quorumsfolge. Eine Änderung der Aktionsauswahl kann in
einem erneuten Lauf auch folgende Positionen und Quoren verändern.

### Erste Modellminute nach der Exploration in der Zieltextaufgabe

Von Schritt 25.001 bis 27.500 erzielten der plastische und
der eingefrorene Arm weiterhin keinen sichtbaren Funktionsaufruf.
Die Zufallskontrolle erreichte 279 Aufrufe und benutzte
zehn in der Exploration beobachtete Funktionen erneut.
Keiner der drei Arme erstellte in diesem Intervall eine
exakte Zielsendung.

Der plastische Arm bewegte den Cursor 42-mal. Die übrigen
2.458 Bewegungen waren blockiert. Die Klick-Quoren blieben
154 beziehungsweise 167 µs hinter dem ersten Quorum.
Im eingefrorenen Arm gab es ein Klick-Quorum zum frühesten
Zeitpunkt. Ein weiteres Quorum zur selben Zeit führte in
diesem Schritt zum Warten. Die Aufzeichnung unterscheidet
damit verspätete Klick-Quoren im plastischen Arm und einen
frühesten Gleichstand im eingefrorenen Arm.

Am gemeinsamen Checkpoint bei Schritt 10.000 hatten
beide Arme nach dem curriculumgesteuerten Positionswechsel
dieselben Intervallwerte. Jeder Arm bewegte den Cursor
in 36 Schritten und verzeichnete 2.464 blockierte Bewegungen.
Je 1.254 Klick-Quoren folgten dem ersten Quorum um 154 µs
und je 1.246 um 167 µs. Keines fiel in das jeweilige
Fenster. Beide Arme blieben seit Schritt 7.500 ohne
sichtbaren Funktionsaufruf oder exakte Zielsendung.
Die neue Startposition unterbrach die Blockierung kurz.
Das bisherige Aktionsmuster trat danach erneut auf.

### Gemeinsamer Messpunkt bei 100 Modellminuten

Im Sechs-Stunden-Lauf erreichten alle drei Arme Schritt
250.000. Die Tabelle umfasst die zehn Modellminuten seit
dem vorigen gemeinsamen Checkpoint.

| Arm | Sichtbare Aufrufe | Erneut verwendete Funktionen | Cursorwechsel | Blockierte Bewegungen |
| --- | ---: | ---: | ---: | ---: |
| Plastisch mit Losregel | 0 | 0 | 7.120 | 17.880 |
| Eingefroren | 0 | 0 | 4.184 | 12.478 |
| Zufall | 2.954 | 12 | 12.056 | 526 |

Der plastische Arm bildete 8.326 Klick-Quoren, wiederum
alle genau 22 µs nach dem ersten Quorum. Der eingefrorene
Arm bildete keines. Beide Modellarme erzeugten null Klicks.
Der Zeitabstand des plastischen Arms blieb gegenüber dem
Intervall von Modellminute 80 bis 90 unverändert.

Im separaten Zieltextlauf blieben beide Modellarme in der
zweiten Minute nach der Exploration ohne sichtbare Aufrufe.
Die Zufallskontrolle erreichte 238 sichtbare Aufrufe und eine
exakte Zielsendung. Dabei wurde der Zieltext zuvor nicht
aus einer gespeicherten Notiz wiederhergestellt.

Die Zieltext-Auswertung zählt jetzt getrennt, wie oft
der exakte Zieltext gespeichert, aus der Notiz wiederhergestellt,
gesendet oder nach der Wiederherstellung gesendet wurde.
Die Zähler sind kumulativ und für Checkpoint-Intervalle
verfügbar. Ausgewertet werden die validierten Gastbelege.

Bis Schritt 30.000 führte keiner der drei Arme eine
Speicherung oder Wiederherstellung des exakten Zieltexts aus.
Die Zufallskontrolle erzeugte sechs exakte Sendungen,
davon eine zwischen Schritt 25.001 und 30.000. Die Sendungen
lieferten damit keinen Beleg für die geforderte Verwendung
des Notizgedächtnisses.

Die Zieltext-Auswertung unterscheidet jetzt außerdem, ob
der exakte Zieltext durch Tippen oder Löschen im Eingabefeld
entstanden ist. Das Wiederherstellen aus einer Notiz zählt
weiter separat. Bis Schritt 32.500 stellte die Zufallskontrolle
den Zieltext 23-mal im Eingabefeld her. Sechs exakte
Sendungen und keine exakte Speicherung wurden beobachtet.
In den ersten drei Minuten nach der Exploration ergaben
sich acht Textbildungen, eine Sendung und keine Speicherung.
In beiden Modellarmen entstand der exakte Text bis zu
diesem Checkpoint keinmal. Damit lässt sich in diesem
Versuch fehlende Textbildung von fehlendem Speichern
bei bereits vorhandenem Zieltext unterscheiden.

### Erste sichtbare Aufrufe im eingefrorenen Zieltextarm

Nach dem Positionswechsel bei Schritt 33.332 rief der
eingefrorene Arm bei Schritt 33.341 und 33.357 erstmals
sichtbar Zeichnen auf. Bei beiden Klicks erreichte Klick
das früheste Quorum. Der plastische Arm blieb im gleichen
Intervall ohne sichtbare Funktion und verzeichnete 2.464
blockierte Bewegungen. Die Zufallskontrolle erreichte
260 sichtbare Aufrufe. Zwischen Schritt 32.501 und 35.000
entstand der exakte Zieltext in keinem Arm durch Tippen
oder Löschen. Es gab auch keine exakte Zielsendung.

Im separaten Fenstervergleich erreichten beide Arme den
gemeinsamen Checkpoint bei Schritt 15.000. Im letzten
Intervall lagen wieder alle Klick-Quoren außerhalb des
jeweiligen Fensters. Beide Cursor blieben an der Grenze,
und keine sichtbare Funktion wurde ausgelöst.

### Fortsetzung der Erreichbarkeits- und Pendelkontrolle

Der Host-Kontrollarm mit lokaler Motoranpassung wurde
aus seinem geprüften Explorationscheckpoint bei Schritt
25.000 bis zum Stundenendpunkt gestartet. Der Startcheck
bestätigte den ursprünglichen Modell-Build und dieselbe
Gastumgebung. Die vorhandenen vier Stundenarme liefern
die eingefrorenen Vergleichsarchive.

Die Erreichbarkeits- und Pendelregel bleiben in diesem
Arm aktiv. Der gemeinsame Vergleich mit dem nativen
Motoranpassungsarm wertet die Schritte 25.001 bis
150.000 aus. Er erfasst Funktionswiederverwendung,
Positionszyklen und Hosteingriffe. Die Messung dient
als Referenz mit expliziter Hoststeuerung für die
Frage, wie stark die Aktionsauswahl den Funktionsabruf
begrenzt.

Am gemeinsamen Checkpoint bei Schritt 20.000 blieb
der Cursor im 15- und im 22-µs-Arm seit Schritt
17.500 an der Positionsgrenze. Jeweils 2.500
Klick-Quoren fielen außerhalb des Auswahlfensters.
Beide Arme blieben in diesem Intervall ohne sichtbaren
Aufruf und ohne exakten Zieltext.

Im separaten Dreiarm-Zieltextlauf blieb der plastische
Arm zwischen Schritt 37.501 und 40.000 ebenfalls an
der Positionsgrenze. Der eingefrorene Arm bewegte den
Cursor 2.083-mal. In diesem Intervall entstand dort
kein Klick-Quorum. Die Zufallskontrolle erreichte 255
sichtbare Aufrufe und erzeugte den Zieltext einmal.
Keiner der drei Arme speicherte oder sendete den
Zieltext in diesem Intervall.

Am gemeinsamen Checkpoint bei Schritt 22.500 hatten die
beiden Fensterarme im jüngsten 2.500-Schritte-Intervall wieder
keine Positionsänderung und keinen sichtbaren Funktionsaufruf.
Alle Klick-Quoren fielen außerhalb des jeweiligen Fensters.

Im Dreiarm-Zieltextlauf rief der eingefrorene Arm zwischen
Schritt 40.001 und 42.500 viermal sichtbar Muster auf.
In genau vier Schritten war Klick im frühesten Quorum.
Der plastische Arm unternahm 18 Positionswechsel, blieb
bei 2.482 blockierten Bewegungen und löste keine Funktion aus.
Die Zufallskontrolle erreichte 266 sichtbare Aufrufe.
Keiner der drei Arme erzeugte in diesem Intervall
durch Tippen oder Löschen den exakten Zieltext.

Der erste gemeinsame Checkpoint nach der Wiederaufnahme
liegt bei Schritt 27.500. Im Intervall seit Schritt
25.000 rief der Host-Kontrollarm 28-mal eine sichtbare
Funktion auf, der native Arm elfmal. Beide verwendeten
je drei zuvor entdeckte Funktionen erneut.

| Arm | Sichtbare Aufrufe | Positionswechsel | Wiedereintritte in Positionszyklen | Blockierte Bewegungen |
| --- | ---: | ---: | ---: | ---: |
| Native Motoranpassung | 11 | 2.446 | 2.410 | 9 |
| Motoranpassung mit Hostregeln | 28 | 80 | 7 | 0 |

Im Kontrollarm änderte der Host 571 Entscheidungen
nach dem Explorationscheckpoint. Ein Eingriff kam von
der Pendelregel. Die Ergebnisse beziehen sich auf die
erste Minute des Wiederverwendungsintervalls und
Seed 90602. Der vollständige Stundenvergleich läuft.

### Zweiter Seed für den einstündigen Zieltextvergleich

Seed 90603 wiederholt die Zieltextaufgabe mit den gleichen
drei Armen, demselben Ziel `ab`, denselben Startpositionen
und 150.000 Schritten pro Arm. Der Lauf verwendet den
festgehaltenen Quellstand `e3dac39`. Modellbinary, VM,
Gastquelle und Startskript wurden gegen das Manifest
von Seed 90602 geprüft und stimmen überein.

Die Wiederholung startet automatisch, sobald alle drei
Prozesse aus Seed 90602 ihren Stundencheckpoint
veröffentlicht und den Lauf beendet haben. Der
Endpunktbericht vergleicht die 50 Modellminuten nach
der Exploration und prüft Zieltextbildung, Speicherung,
Wiederherstellung und Sendung. Die Laufbefehle liegen in
`baby1-painted-task-seed90603.8FNwxZSf`.

### Abschluss der Exploration im Vergleich der Fensterbreiten

Die beiden Arme erreichten Schritt 25.000. Das
15-µs-Fenster erzielte fünf sichtbare Aufrufe, das
22-µs-Fenster sechs. Beide entdeckten ausschließlich
Muster. Seit dem ersten Checkpoint bei Schritt 2.500
kam in keinem Arm ein sichtbarer Aufruf hinzu.
Die Summen der blockierten Bewegungen lagen bei
24.708 beziehungsweise 24.703.

Beide Arme blieben am Explorationsende bei null exakten
Textbildungen, Speicherungen, Wiederherstellungen und
Sendungen. In der letzten Modellminute bewegte sich der
Cursor einmal pro Arm. Alle 2.500 Klick-Quoren fielen
erneut außerhalb des jeweiligen Fensters. Beide Läufe
setzen bis zur Modellstunde fort. Die gepaarte
Endpunktauswertung ist für das Intervall nach der
Exploration eingerichtet.

### Native Reaktion auf eine blockierte Bewegung

Der Modus `joint-blocked-quorum-recovery` verwendet dieselbe
lokale Rückmeldung über eine blockierte Bewegung wie der
bestehende Hemmungsarm. Bei der nächsten Auswahl lässt er
nur die zuletzt blockierte Richtung aus. Das 15-µs-Fenster
beginnt dann beim frühesten Quorum unter den verbleibenden
Aktionen. Die Wahl verwendet weiterhin die nativen
Motorquoren und dieselbe Losregel. Die Entscheidung
verwendet keine Cursorposition und keinen Zieltext.
Der ausstehende Richtungsfilter gehört zum Checkpoint
dieses Modus und wird nach einer Entscheidung verbraucht.

Der gepaarte Versuch mit konventioneller Hemmung und
dieser Variante ist für Seed 90602, die Zieltextaufgabe
`ab` und je 150.000 Schritte eingerichtet. Beide Arme
erhalten dieselbe physische Rückmeldung. Der Endpunktbericht
prüft die 50 Modellminuten nach der Exploration mit
`--quorum-recovery`. Die Befehle und die gepinnte
Framework-Revision liegen unter
`baby1-native-blocked-recovery.628UDFAw`.

Im zweiten Intervall des Host-Kontrollarms, von
Schritt 27.501 bis 30.000, lieferten beide Arme null
sichtbare Funktionsaufrufe und je 2.500 zu späte
Klick-Quoren. Der native Arm wechselte 2.500-mal die
Position innerhalb seines vertikalen Zweierzyklus.
Im Host-Kontrollarm blieb die Position stehen. Er
wählte je 1.250-mal A und B bei 642 zusätzlichen
Hosteingriffen. Die Positionszyklen wurden in diesem
Intervall durch alternierende Tastenaktionen abgelöst.
Die geringere Zahl von Positionszyklen ging damit in
dieser Minute ohne zusätzlichen Funktionsabruf einher.

Im neuen nativen Versuch bestätigte das Live-Protokoll
bei Schritt 40 eine erste Reaktion auf eine blockierte
Aufwärtsbewegung. Der Arm mit Richtungsfilter nahm das
Abwärtsquorum und änderte seine Position. Der
Hemmungsarm wählte in diesem Schritt ebenfalls abwärts.
Der Vergleich des vollständigen ersten Checkpoints
läuft noch.

### Erste Minute nach der Exploration im Fenstervergleich

In den Schritten 25.001 bis 27.500 bewegten beide Fensterarme
den Cursor 42-mal. Je 2.458 Bewegungen waren blockiert. Alle
2.500 Klick-Quoren pro Arm traten außerhalb des jeweiligen
Fensters auf. Beide Arme blieben ohne sichtbaren Aufruf und
ohne exakten Zieltext.

Im separaten Dreiarm-Zieltextlauf blieben beide Modellarme
zwischen Schritt 42.501 und 47.500 ohne sichtbaren Aufruf.
Der plastische Arm bildete in allen 5.000 Schritten ein
verspätetes Klick-Quorum. Die Zufallskontrolle erreichte
497 sichtbare Aufrufe und erzeugte den exakten Zieltext
zweimal. In diesem Intervall wurde er in keinem Arm
gespeichert, wiederhergestellt oder gesendet.

Die Audit-Zählung für den Richtungsfilter verwendet jetzt
das Auswahlfenster nach dem Ausschluss. Der Klickabstand
wird weiterhin relativ zum ersten ungefilterten Quorum
protokolliert. Der Bericht zählt zusätzlich Entscheidungen
mit aktivem Richtungsfilter und Entscheidungen, bei denen
sich dadurch die Kandidatengruppe ändert.

In den ersten 1.974 aufgezeichneten Schritten des neuen
Arms war der Filter 1.722-mal aktiv. In 794 dieser
Schritte änderte sich die Kandidatengruppe. Der
Klick lag fünfmal in der Gruppe, sowohl mit als auch
ohne den Filter in der Rechnung auf denselben Quoren.
Das ist eine Auswertung des laufenden Protokolls vor
dem ersten gemeinsamen Checkpoint.

### Erster gepaarter Checkpoint mit nativem Richtungsfilter

Nach 2.500 Schritten hatten Richtungsfilter und motorische
Hemmung dasselbe Startbild und dieselbe Netzwerktopologie.

| Arm | Sichtbare Aufrufe | Entdeckte Funktionen | Blockierte Bewegungen | Exakte Zieltextbildungen |
| --- | ---: | --- | ---: | ---: |
| Motorische Hemmung | 0 | – | 1.210 | 0 |
| Richtungsfilter | 5 | Muster | 2.249 | 0 |

Die fünf Aufrufe mit Richtungsfilter gingen in dieser
Modellminute mit mehr blockierten Bewegungen einher.
Beide Arme blieben ohne Speicherung, Wiederherstellung
oder Sendung des exakten Zieltexts. Der Stundenversuch
läuft weiter.

Im separaten Host-Kontrollversuch blieb der Cursor von
Schritt 30.001 bis 32.500 erneut stehen, während der
Kontrollarm je 1.250-mal A und B drückte. Der native
Vergleich blieb überwiegend im Positionszyklus und
erzielte zwei sichtbare Aufrufe. Die Anwendung der
Hostregeln führte in diesem Intervall zu 579 weiteren
Eingriffen und keinem sichtbaren Aufruf.

### Zehn Modellminuten nach der Exploration im Zieltextlauf

Der gemeinsame Checkpoint bei Schritt 50.000 schließt
das erste Zehn-Minuten-Intervall der Wiederverwendungsphase
im Dreiarm-Lauf ab.

| Arm | Sichtbare Aufrufe | Aus der Exploration erneut verwendete Funktionen | Exakte Textbildungen | Exakte Sendungen |
| --- | ---: | ---: | ---: | ---: |
| Lokale Plastizität und Quorumsfenster | 0 | 0 | 0 | 0 |
| Eingefroren | 7 | 0 | 0 | 0 |
| Zufall | 2.571 | 12 | 17 | 3 |

Keiner der drei Arme speicherte oder restaurierte den
exakten Zieltext in diesem Intervall. Der eingefrorene
Arm löste Zählen, Zeichnen und Muster aus. Alle drei
Funktionen wurden in diesem Arm erstmals nach der
Exploration beobachtet. Der plastische Arm blieb bei
98 Positionswechseln und 24.902 blockierten Bewegungen.

Im separaten Fenstervergleich erreichten beide Arme
Schritt 30.000. Seit Schritt 25.000 bewegten beide
ihren Cursor je 42-mal. Keiner der beiden Arme führte
einen sichtbaren Aufruf aus oder erzeugte den Zieltext.

### Funktionsabruf nach einem weiteren Positionswechsel

Zwischen Schritt 32.501 und 35.000 rief der Host-Kontrollarm
dreimal eine sichtbare Funktion auf. Nach dem Positionswechsel
bei Schritt 33.332 löste er zweimal Licht und einmal Farbe
aus. In zwei Fällen ersetzte die Erreichbarkeitsregel den
nativen Links-Vorschlag durch Klick. Die aufgezeichneten
Klick-Quoren folgten dem ersten Quorum um 18 beziehungsweise
4 µs. Beim dritten Aufruf fiel Klick von selbst in die
früheste Gruppe und wurde ohne Hosteingriff ausgeführt.

Der Kontrollarm verzeichnete drei Wiedereintritte in
Positionszyklen. Der native Vergleich verzeichnete
2.473 und rief in diesem Intervall keine Funktion auf.
Im separaten Vergleich der Fensterbreiten blieb der
Cursor in beiden Armen zwischen Schritt 30.001 und
32.500 unbewegt. Beide Fensterarme hatten keinen
sichtbaren Aufruf und keine exakte Zieltextbildung.

### Zweite Modellminute des nativen Richtungsfilters

Von Schritt 2.501 bis 5.000 löste keiner der gepaarten
Arme einen sichtbaren Funktionsaufruf aus. Der
Hemmungsarm änderte 1.324-mal die Position und
verzeichnete 1.176 blockierte Bewegungen. Der
Richtungsfilterarm bewegte sich in keinem Schritt und
wechselte zwischen je 1.250 blockierten Abwärts- und
Rechtsaktionen.

Der Filter war in allen 2.500 Entscheidungen aktiv
und änderte die mögliche Kandidatengruppe 1.250-mal.
Keines der 2.500 Klick-Quoren gelangte in das effektive
Auswahlfenster. Beide Arme blieben ohne exakte
Zieltextbildung. Die Beobachtung zeigt, dass das Auslassen
einer einzelnen Richtung den Wechsel zwischen zwei
blockierten Richtungen in diesem Intervall zuließ.

### Richtungsfilter mit zwei Schritten Rückmeldung

Auf den aufgezeichneten 2.500 Schritten der beobachteten
Blockade hätte das Auslassen beider letzten blockierten
Richtungen bei unveränderten Quoren in jedem Schritt ein
bewegendes Aufwärtsquorum einbezogen. In 1.250 Schritten
wäre auch B im Auswahlfenster gewesen. Klick hätte
weiterhin außerhalb des Fensters gelegen.

Der neue Modus behält die blockierten Richtungen der
letzten zwei Entscheidungen. Jede Meldung verfällt nach
zwei neuen Entscheidungen. Der Filter benutzt dieselben
Motorquoren und dieselbe lokale Rückmeldung wie der
Ein-Schritt-Modus. Der gepaarte Stundenversuch mit beiden
Filtertiefen ist unter `baby1-recovery-depths.NITnvZ1b`
vorbereitet. Er startet nach dem laufenden Vergleich
zwischen Motorhemmung und Ein-Schritt-Filter. Die
Auswertung mit `--recovery-depths` prüft die
Wiederverwendungsphase bei identischer Zieltextaufgabe.

### Gemeinsamer Messpunkt bei 110 Modellminuten

Im Sechs-Stunden-Lauf erreichten alle drei Arme Schritt
275.000. Von Schritt 250.001 bis 275.000 änderte der
plastische Arm 7.181-mal seine Position und bildete 8.325
Klick-Quoren, die außerhalb der frühesten Gruppe lagen.
Der eingefrorene Arm änderte 4.184-mal seine Position und
bildete kein Klick-Quorum. Beide blieben ohne sichtbaren
Funktionsaufruf. Die Zufallskontrolle erreichte 2.955
Aufrufe und verwendete alle zwölf Funktionen erneut.

Im separaten nativen Rückmeldungsversuch war der Filter
zwischen Schritt 5.001 und 7.500 auf allen 2.500 Schritten
aktiv und änderte bei 1.250 die Kandidatengruppe.
Der Filterarm blieb an der Positionsgrenze. Der Arm
mit motorischer Hemmung bewegte den Cursor 1.290-mal.
Kein Klick-Quorum lag bei einem der Arme innerhalb
des wirksamen Auswahlfensters. Sichtbare Funktionsaufrufe
und exakte Zieltextbildungen blieben aus.

### Zieltext bei 23 Modellminuten und nativer Richtungsfilter bei vier Minuten

Im Zieltext-Stundenlauf mit Seed 90602 blieb der plastische Arm
zwischen Schritt 50.001 und 57.500 ohne sichtbaren Funktionsaufruf.
Er änderte 41-mal die Position, und 7.459 Bewegungen endeten an
einer Grenze, obwohl jeweils ein anderes bewegendes Quorum vorlag.
Alle 7.500 Klick-Quoren lagen außerhalb des Auswahlfensters.
Der eingefrorene Arm verwendete `count` einmal erneut, die
Zufallskontrolle erreichte 745 Aufrufe über alle zwölf Funktionen.
Nur die Zufallskontrolle bildete in diesem Intervall den Zieltext
(zwölfmal) und sendete ihn (dreimal). In keinem Arm wurde der
Zieltext gespeichert oder wiederhergestellt.

Im getrennten nativen Rückmeldungsversuch rief der Hemmungsarm
zwischen Schritt 7.501 und 10.000 erstmals `pattern` auf, insgesamt
73-mal. Er änderte 713-mal die Position. Der Ein-Schritt-Richtungsfilter
änderte 36-mal die Position, blieb ohne Funktionsaufruf und wählte
2.464-mal eine blockierte Bewegung. Der Filter veränderte die
Kandidatengruppe bei 1.234 Entscheidungen. Beide Arme blieben ohne
exakte Zieltextbildung. Der Befund stammt aus der Explorationsphase.
Die Stundenläufe prüfen, ob auf frühe Funktionsaufrufe eine spätere
Wiederverwendung folgt.

Die verifizierten Intervallberichte liegen in den Messverzeichnissen
als `checkpoint-57500-quorum-controls.json` und
`checkpoint-10000-quorum-recovery.json`.

### Fünfte Modellminute der Motorstudie und 24 Minuten Zieltext

Zwischen Schritt 10.001 und 12.500 blieb der Cursor in beiden
Armen des Motorversuchs stehen. Nach den 73 `pattern`-Aufrufen
im vorigen Intervall wählte der Hemmungsarm je 1.250-mal B und
eine blockierte Aufwärtsbewegung. Der Ein-Schritt-Richtungsfilter
wählte je 1.250-mal blockierte Abwärts- und Rechtsbewegungen.
Kein Arm rief in diesem Intervall eine Funktion auf oder bildete
den exakten Zieltext. Die Aufrufe des Hemmungsarms setzten sich
damit in der folgenden Modellminute nicht fort.

Im parallelen Zieltext-Stundenlauf rief der plastische Arm
zwischen Schritt 57.501 und 60.000 keine Funktion auf.
Der eingefrorene Arm rief erstmals `write` auf und die
Zufallskontrolle erreichte 236 Aufrufe verteilt über alle
zwölf Funktionen. Die Zufallskontrolle bildete den exakten
Zieltext sechsmal und sendete ihn einmal. In keinem Arm
wurde er gespeichert oder wiederhergestellt.

Die Reports heißen `checkpoint-12500-quorum-recovery.json`
und `checkpoint-60000-quorum-controls.json`.

### Motorische Rückmeldung bei acht Modellminuten

Zwischen Schritt 12.501 und 20.000 änderten beide Arme je
18-mal die Position. Der Hemmungsarm verzeichnete 3.742
blockierte Bewegungen, der Ein-Schritt-Richtungsfilter 7.482.
Der Richtungsfilter änderte die wirksame Kandidatengruppe
3.744-mal. Beide Arme blieben ohne wirksames Klick-Quorum,
Funktionsaufruf oder exakte Zieltextbildung. Die frühen
`pattern`-Aufrufe des Hemmungsarms setzten sich damit auch
bis zur achten Modellminute nicht fort. Der verifizierte
Intervallbericht liegt als `checkpoint-20000-quorum-recovery.json`
beim laufenden Stundenversuch.

### Zieltext bei 28 Modellminuten

Zwischen Schritt 60.001 und 70.000 riefen der plastische und
der eingefrorene Arm keine Funktion auf. Der plastische Arm
änderte 18-mal die Position und wählte 9.982 blockierte
Bewegungen. Der eingefrorene Arm änderte die Position in allen
10.000 Schritten, erreichte aber ebenso kein wirksames
Klick-Quorum. Die Zufallskontrolle erreichte 1.028 Aufrufe
über alle zwölf Funktionen und bildete den exakten Zieltext
viermal. Keiner der drei Arme speicherte, restaurierte oder
sendete ihn in diesem Intervall. Damit zeigt sich in diesem
Versuch, dass Bewegungsaktivität allein keinen Funktionsaufruf
vorhersagt. Der Bericht liegt unter
`checkpoint-70000-quorum-controls.json`.

Auch bei der getrennten Untersuchung der motorischen Rückmeldung
blieben die Cursor zwischen Schritt 20.001 und 22.500 stehen.
Keines der je 2.500 Klick-Quoren gelangte in das Auswahlfenster.
Beide Arme blieben ohne Funktionsaufruf. Der Bericht liegt
unter `checkpoint-22500-quorum-recovery.json`.

Am Ende der zehnminütigen Exploration standen 73 Aufrufe im
Hemmungsarm und fünf im Ein-Schritt-Filterarm. Beide entdeckten
ausschließlich `pattern`. Zwischen Schritt 22.501 und 25.000
änderte sich die Position in beiden Armen je einmal, ohne
sichtbaren Funktionsaufruf. Bis zum gemeinsamen Checkpoint
bildete, speicherte oder sendete keiner der beiden Arme den
exakten Zieltext. Die Wiederverwendungsphase läuft weiter.
Der verifizierte Bericht liegt unter
`checkpoint-25000-quorum-recovery.json`.

### Zieltext bei 31 Modellminuten

Zwischen Schritt 70.001 und 77.500 riefen der plastische und
der eingefrorene Arm keine Funktion auf. Der plastische Arm
änderte 43-mal die Position und wählte 7.457 blockierte
Bewegungen. Der eingefrorene Arm änderte 7.488-mal die Position
ohne blockierte Bewegung. In beiden Armen lag kein Klick-Quorum
im wirksamen Fenster.

Die Zufallskontrolle erreichte 865 sichtbare Aufrufe. Sie
bildete den Zieltext viermal und sendete ihn dreimal. In
diesem Intervall wurde der Zieltext in keinem Arm gespeichert
oder restauriert. Der gemeinsame Stand ist in
`checkpoint-77500-quorum-controls.json` verifiziert.

### Wiederaufnahme nach vollem temporärem Dateisystem

Der Host-Tmpfs unter `/tmp` erreichte seine Kapazität.
QEMU konnte einzelne Bildschirmdateien nicht mehr schreiben,
und mindestens ein Modellerzeuger scheiterte beim Speichern
des nächsten RGB-Frames. Sieben Arme wurden mit den
bisherigen Modellbinaries, Bootskripten und Laufparametern
von ihren letzten verifizierten Checkpoints wiederaufgenommen.

| Lauf | Wiederaufnahmeschritte |
| --- | --- |
| Sechs-Stunden-Lauf | Plastisch 275.000, eingefroren 350.000, Zufall 275.000 |
| Zieltext-Stundenlauf | Plastisch 85.000, eingefroren 87.500 |
| Motorische Rückmeldung | Beide Arme bei 32.500 |

Der Zufallsarm des Zieltext-Stundenlaufs lief weiter.
Die wiederaufgenommenen Arme verwenden jetzt `TMPDIR` auf
dem Workspace-Dateisystem für temporäre VM- und Modelldaten.
Ein kurzer Pfad unter `/tmp` verweist auf das private
Arbeitsverzeichnis. Damit bleiben der vorhandene Bootpfad
und die Prüfsumme des Gast-Startskripts erhalten. Alle
sieben Journale enthalten einen bestätigten Wiedereinstieg
sowie neue Modellschritte nach dem jeweiligen Checkpoint.
Die 24-Stunden-Fortsetzung und die beiden Wiederholungen
sind erneut an ihre verifizierten Vorgänger-Endpunkte
gebunden.

### Gemeinsame Messpunkte nach der Wiederaufnahme

Der Zieltext-Stundenlauf ist bis Schritt 85.000 verifiziert
(34 Modellminuten). Seit Schritt 77.500 rief der plastische
Arm keine Funktion auf und wählte 7.464 blockierte Bewegungen.
Der eingefrorene Arm änderte die Position in allen 7.500
Schritten, ohne eine Funktion auszulösen. Die Zufallskontrolle
erreichte 841 Aufrufe, bildete den Zieltext zwölfmal und
sendete ihn viermal. In keinem Arm wurde der Zieltext im
Intervall gespeichert oder wiederhergestellt.

Im getrennten Motorversuch erreichten beide Arme Schritt
35.000. In den ersten vier Modellminuten nach der
Exploration änderten beide die Position je 78-mal. Der
Ein-Schritt-Richtungsfilter veränderte die Kandidatengruppe
4.967-mal und wählte 9.922 blockierte Bewegungen. Die
motorische Hemmung wählte 4.959 blockierte Bewegungen.
Beide blieben ohne wirksames Klick-Quorum und ohne
Funktionsaufruf. Die verifizierten Berichte heißen
`checkpoint-85000-quorum-controls.json` und
`checkpoint-35000-quorum-recovery.json`.

### Lokale Handlungsregulation im nativen Motorpfad

Der Modus `joint-motor-regulation` ergänzt das 15-µs-Quorum
um einen eigenen hemmenden Zustand pro Aktuator. Jede
ausgewählte Handlung erhöht die lokale Hemmung ihres Kanals.
Eine physisch blockierte Bewegung erhöht sie zusätzlich und
behält die bisherige lokale Hemmungsrückmeldung an die
Motorneuronen bei. Alle Kanäle bauen ihre Hemmung bei der
nächsten Beobachtung wieder ab. Das Modell addiert die aktuelle
Hemmung zur Quorumszeit des jeweiligen Kanals, bevor es den
Aktuator auswählt. Fehlende Quoren bleiben fehlend. Die Werte
8, 48, 96 und höchstens 512 µs dienen als Startparameter.

Die Auswahl verwendet weder Cursorpositionen zur Suche nach
Ersatzhandlungen noch Kenntnis des Zieltexts. Der Host
liefert nur die beobachtete Blockade der ausgeführten
Bewegung. Das Journal enthält die Rohquoren und die
angewandten Hemmungswerte. Die Audit-Auswertung rekonstruiert
die Hemmung aus den aufeinanderfolgenden Entscheidungen und
Rückmeldungen. Ein serialisierter Test zeigt, dass bei
wiederholt blockierten Richtungen ein vorhandenes spätes
Klickquorum in der Auswahl berücksichtigt werden kann.
Das belegt die Mechanik für dieses Eingangsmuster.

Der gepaarte 150.000-Schritte-Lauf liegt unter
`baby1-motor-regulation.5jquEG`. Beide Arme verwenden
Seed 90602, denselben Graphen, dieselbe Zieltextaufgabe,
dieselben lokalen Lernregeln und dieselbe physische
Hemmungsrückmeldung. Der Versuchsarm ergänzt ausschließlich
die kanalweise Regulation. Gemessen werden blockierte
Bewegungen, Positionszyklen, wirksame Klickquoren, sichtbare
Funktionsaufrufe und Wiederverwendung nach der Exploration.
Beide VM-Arme haben ihre ersten Modellschritte aufgezeichnet.

### Erste Modellminute mit lokaler Handlungsregulation

Beide Arme erreichten mit gleichem Ausgangsbild, gleichem
Graphen und Seed 90602 Schritt 2.500. Die gepaarte Prüfung
verifiziert die Aktuatorwahl sowie die empfangenen
Blockaderückmeldungen. Beim regulierten Arm rekonstruiert
sie zusätzlich den lokalen Hemmungszustand für jeden Schritt.

| Messgröße | Motorhemmung | Mit lokaler Regulation |
| --- | ---: | ---: |
| Erzeugte Klickquoren | 2.497 | 2.497 |
| Klickquoren im wirksamen Fenster | 0 | 678 |
| Blockierte Bewegungen | 1.210 | 344 |
| Sichtbare Funktionsaufrufe | 0 | 422 |
| Unterschiedliche sichtbare Funktionen | 0 | 4 |

Die Regulation veränderte die Kandidatengruppe 2.103-mal
und ließ 676 zuvor zu späte Klickquoren ins Auswahlfenster.
Von den 422 sichtbaren Aufrufen entfielen 399 auf `erase`,
zehn auf `count`, neun auf `book` und vier auf `draw`.
Beide Arme blieben ohne exakte Zieltextbildung oder Sendung.
Der erste Messpunkt zeigt, dass die Auswahl vorhandene
Klickquoren häufiger in sichtbare Handlungen umsetzt.
Ob diese Handlungen später gezielt wiederverwendet werden,
prüft der laufende Stundenvergleich. Der gemeinsame
Intervallbericht liegt als `paired-first-minute.json`
beim Versuch `baby1-motor-regulation.5jquEG`.

#### Zweite Modellminute mit lokaler Handlungsregulation

Der Bericht `paired-minute-two.json` prüft die Schritte 2.501
bis 5.000 mit denselben Paar- und Zustandsprüfungen. Beide Arme
erzeugten in diesem Abschnitt 2.500 Klickquoren.

| Messgröße | Motorhemmung | Mit lokaler Regulation |
| --- | ---: | ---: |
| Klickquoren im wirksamen Fenster | 0 | 617 |
| Blockierte Bewegungen | 1.176 | 416 |
| Positionswechsel | 1.324 | 834 |
| Wiedereintritte in Positionszweierzyklen | 1.009 | 318 |
| Sichtbare Funktionsaufrufe | 0 | 417 |

Die Wiedereintritte entsprechen 76,2 beziehungsweise 38,1 Prozent
der Positionswechsel. Alle 417 sichtbaren Aufrufe im regulierten
Arm waren `erase`. Die vorab festgelegte Prüfung erkannte bei
beiden Armen weder Wiederverwendung einer Funktion noch gezielte
Textbildung oder Sendung. Der Befund grenzt das Problem ein.
Die motorische Konkurrenz lässt Klicks zu und reduziert die
Positionszyklen. Bei der Auswahl der angeklickten Funktionen
dominiert weiterhin eine einzelne Wirkung. Der gepaarte
Stundenlauf prüft, ob die Konzentration bestehen bleibt.

#### Motorquoren und Funktionswahl in den Modellminuten drei und vier

Der gepaarte Bericht `paired-minutes-three-four.json` umfasst
Schritt 5.001 bis 10.000. Die lokale Regulation führte zu
832 sichtbaren Aufrufen. 813 entfielen auf `erase`, zehn auf
`draw` und neun auf `book`. Der Hemmungsarm erreichte 73 Aufrufe,
allesamt `pattern`. Die Zieltextprüfung blieb in beiden Armen
ohne erfolgreiche Zusammensetzung oder Sendung.

Im regulierten Arm erzeugte die Links-Population in 282 der
5.000 Schritte ein Quorum. Oben, unten und Klick erzeugten
jeweils 5.000. Die Latenzregel kann ein vorhandenes Quorum
im Auswahlfenster neu gewichten. Der zusätzliche Versuch setzt
bereits bei der Aktivität der Motorneuronen an.

#### Gemeinsamer Zehn-Minuten-Checkpoint

Der Audit `paired-exploration-detail.json` in
`baby1-motor-regulation.5jquEG` prüft die ersten 25.000
Schritte für Seed 90602. Beide Arme begannen mit demselben
Netzwerk und gerenderten Ausgangsbild. Die VM führte die
jeweilige native Handlungsauswahl aus.

| Messgröße | Motorhemmung | Mit lokaler Latenzregulation |
| --- | ---: | ---: |
| Vorhandene Klickquoren | 24.947 | 24.997 |
| Klickquoren im wirksamen Fenster | 73 | 7.534 |
| Blockierte Bewegungen | 12.114 | 2.198 |
| Positionswechsel | 4.601 | 10.280 |
| Wiedereintritte in Positionszweierzyklen | 3.342 (72,6 %) | 2.480 (24,1 %) |
| Sichtbare Funktionsaufrufe | 73 | 4.171 |

Alle Aufrufe im Hemmungsarm betrafen `pattern`. Der regulierte
Arm rief `erase` 4.129-mal, `book` 18-mal, `draw` 14-mal und
`count` zehnmal auf. Damit entfielen 99,0 Prozent seiner
sichtbaren Aufrufe auf `erase`. In beiden Armen blieben
Zusammensetzung und Sendung des Zieltexts `ab` aus. Die
Latenzregulation beeinflusst die motorische Konkurrenz und
die Schleifenhäufigkeit über den gesamten gemessenen
Abschnitt. Die vielfältige und gezielte Wiederverwendung
von Funktionen bleibt im Stundenlauf zu prüfen.

### Lokale zelluläre Homöostase an den Motorneuronen

`joint-motor-homeostasis` verwendet dieselbe Quorum-Auswahl,
Latenzregulation und Blockaderückmeldung wie
`joint-motor-regulation`. Zusätzlich pflegt NERVAs vorhandene
`LocalHomeostasis` die 28 Motorneuronen. Jedes dieser Neuronen
verwendet seine eigenen Feuerraten- und Eingangsspuren. Bei
ausreichendem Eingang erhöht ein Aktivitätsdefizit den
intrinsischen Strom. Überaktivität senkt ihn.

Die Startkonfiguration verwendet 25 Hz als lokale Sollrate,
120 ms Modellzeit je Wartungsintervall und 0,12 als Verstärkung
der Stromanpassung. Der Zusatzstrom liegt innerhalb von ±8
Potentialeinheiten pro Sekunde. Die Strukturregel hat in diesem
Arm Verstärkung null. Checkpoints enthalten die lokalen
Wartungsereignisse, den Zustand der Zellen und die getrennte
Latenzregulation. Die VM liefert Frames und Blockaderückmeldung.
Der native neuronale Ausgang bestimmt die ausgeführte Aktion.

Der gepaarte Test verwendet Seed 90602 und dieselbe
Notizaufgabe mit Ziel `ab`. Die Umgebung setzt den Cursor
an den vorgegebenen Blockgrenzen im Abstand von 8.333 Schritten.
Der Zehn-Minuten-Messpunkt liegt bei Schritt 25.000, der Endpunkt
bei Schritt 150.000. Die Prüfung umfasst vorhandene
Quoren pro Aktion, Positionszyklen, die Verteilung der sichtbaren
Funktionsaufrufe und die Zieltextfolge. `--motor-homeostasis`
gleicht die Versuchsbedingungen am selben Checkpoint ab und
prüft die aufgezeichnete native Auswahl. Der Rust-Test prüft
zusätzlich, dass die Zellregel auf Motorneuronen begrenzt ist
und nach dem Wiederherstellen dieselben Antworten erzeugt.

#### Erste Modellminute mit zellulärer Homöostase

Der gepaarte Bericht `paired-2500.json` unter
`baby1-homeostasis.HgeV17he` prüft die ersten 2.500 Schritte
aus demselben gerenderten Ausgangsbild und demselben Graphen.
Der Kontrollarm reproduzierte in allen 2.500 Schritten die
nativen Antworten, Frame-Prüfsummen und Gastquittungen des
früheren Laufs `baby1-motor-regulation.5jquEG`.

| Messgröße | Lokale Latenzregulation | Zusätzlich zelluläre Homöostase |
| --- | ---: | ---: |
| Linke Motorquoren | 72 | 134 |
| Klickquoren im wirksamen Fenster | 678 | 795 |
| Blockierte Bewegungen | 344 | 229 |
| Positionswechsel | 881 | 896 |
| Wiedereintritte in Positionszweierzyklen | 265 | 127 |
| Sichtbare Funktionsaufrufe | 422 | 421 |
| Davon `erase` | 399 | 398 |
| Zusammensetzungen des Zieltexts `ab` | 0 | 1 |

Der Homöostasearm setzte `ab` in Schritt 16 durch eine
Tasteneingabe zusammen. Speichern, Wiederherstellen und Senden
des Zieltexts wurden in beiden Armen nicht beobachtet. Klicks
blieben in beiden Armen überwiegend auf `erase` konzentriert.
Ein einzelnes Vorkommen von `ab` erlaubt bei den häufigen
Tasteneingaben keinen Schluss auf zielgerichtetes Lernen.
Die nächste gepaarte Prüfung erfolgt bei Schritt 25.000.

#### Zweite Modellminute mit zellulärer Homöostase

`paired-minute-two.json` prüft die Schritte 2.501 bis 5.000
im selben Versuch. Es gab 318 Wiedereintritte in Positionszweierzyklen
im regulierten Arm und 129 mit zusätzlicher Homöostase, bei 834
beziehungsweise 833 Positionswechseln. Die blockierten Bewegungen
sanken von 416 auf 260. Das linke Motorquorum entstand in beiden
Armen in keinem der 2.500 Schritte dieses Abschnitts.

Die Regler erhielten 617 beziehungsweise 772 wirksame Klickquoren.
Alle sichtbaren Funktionsaufrufe der zweiten Minute waren `erase`
(416 beziehungsweise 417 Fälle). Der Zieltext `ab` wurde in diesem
Abschnitt in keinem Arm zusammengesetzt oder gesendet. Die Wirkung
auf Bewegungszyklen blieb sichtbar. Die Wahl der Funktionen war
weiterhin auf einen Aufruf konzentriert.

### Lokale rezeptive Adaption bei gleicher Motorregulation

`joint-sensory-adaptation` kombiniert den räumlichen Kontrast mit
dem vierfachen räumlich zentrierten Residuum der vorhandenen
Rezeptorspur. Pro RGB-Kanal und Rasterfeld aktualisiert sich die
Spur mit Faktor 1/16 pro Modellschritt. Die erste Beobachtung
initialisiert die Spur, sodass sie dieselben Impulse wie der
Kontrollarm auslöst. Die Variante verwendet den bestehenden Graphen,
die Motorregulation und lokale Plastizität. Die Impulse stammen aus
RGB und der eigenen Rezeptorspur. Der Checkpoint speichert die
Spur und die letzte Beobachtung des Rezeptors.

Die Sensorwahl stützt sich auf 2.500 archivierte Schritte aus
`baby1-painted-cursor.39DZlcW9/first`. Für dieselbe Spur wurden
echtes Folgebild und Wiederholung des Ausgangsbilds verglichen.
Bei Verstärkung vier unterschieden sich die Impulse bei 1.617
von 1.619 Bewegungen, gegenüber 1.607 ohne zeitliche Adaption.
Alle 794 blockierten Bewegungen hatten in diesem Archiv identische
Vorher-Nachher-Bilder. Die Zahl der Impulse je Bild stieg im
Median von 100 auf 110. Die Reihe enthielt einen sichtbaren
Funktionsaufruf und trägt daher vor allem eine Aussage zur
sensorischen Bewegungsantwort. Rohwerte und Analyse liegen unter
`baby1-sensory-adaptation.UFIaoBt1/archived-receptor-responses.json`.

Seed 90602 wurde in zwei Offline-Gästen bis Schritt 24 ausgeführt
und nach Schritt 12 aus den gespeicherten Zuständen fortgesetzt.
Das native Replay reproduzierte beide Journale. In beiden Armen
wurden drei sichtbare Funktionsaufrufe und null Sendungen des
Zieltexts gezählt. Der Versuch prüft die technische Integration
einschließlich Wiederaufnahme. Ein Verhaltenseffekt erfordert
einen längeren gepaarten Lauf. Der passende Bericht verwendet
`baby1_workbench.checkpoint_report --sensory-adaptation`.

### Gemeinsamer Zwei-Stunden-Checkpoint der Phase C

Die drei Arme des Versuchs `baby1-power-manager.B0kTff1v`
erreichten einen gemeinsamen überprüfbaren Checkpoint bei
Schritt 300.000. Die lokale Lernvariante und die Zufallskontrolle
hatten ihre Zustände zuvor bei Schritt 275.000 wiederhergestellt.
Der Bericht `checkpoint-300000-resumed.json` prüft das gemeinsame
Intervall bis zur zweiten Modellstunde.

| Arm | Sichtbare Funktionsaufrufe | Positionswechsel | Wiedereintritte in Positionszweierzyklen |
| --- | ---: | ---: | ---: |
| Lokales Lernen | 0 | 7.136 | 4.153 |
| Eingefroren | 0 | 4.184 | 0 |
| Zufall | 2.737 | 12.009 | 1.500 |

Die Zufallskontrolle rief zwölf verschiedene Funktionen auf.
Der Langlauf zeigt die Fortsetzbarkeit der gespeicherten Zustände.
Bei der bisherigen Lernvariante blieb sichtbare Funktionsnutzung
in diesen zehn Modellminuten aus. Die Homöostase-Paarung ist ein
eigener Versuch mit einer anderen motorischen Regelung.
