# LR-0075 · Wann wird Zeitinformation intern nutzbar?

15. Dezember 2026 · Nativer CPU-Versuch · [Protokolle und Reproduktion](README.md)

**Ergebnis.** Ein längeres Warten auf die Kopie einer Handlung löst
den Zugangsengpass des 512-Zellen-Gewebes nicht. An den 64 Eingangsstellen
wird die Wirkung der Kopie erst in der Antwort auf einen zweiten Reiz
sichtbar. Außerhalb dieser Stellen gibt es schon vorher einzelne
Entladungen. Für den Effekt am Eingang genügen unveränderte Gewichte. Mit einer eigens vorgegebenen
Laufzeitgeometrie kann dieselbe lokale Paarregel hingegen zwei
anfänglich fehlende Antworten nacheinander etablieren. Bei neuen
Gewichten und Reizabständen sagt das vereinfachte Modell sowohl
Trennungen als auch Ausfälle voraus.

## E09b · Die Handlungskopie allein bleibt am Eingang stumm

Die [Vormerkung aus LR-0074](../neural_scaling/prereg/next.md) und die
[Festlegung der Nenner](PLAN.md) bestimmen die Hauptprüfung.
Die Handlungsseite stimuliert acht von 32 Stellen. Der Bildreiz trifft
1,4, 3,4 oder 6,4 ms später ein. Zwischen den beiden Lernblöcken A und B
liegen 64 ms Ruhe. Weitere 256 ms pro Block ergeben 576 ms fortgesetzte
Simulation je Sitzung. Jede Diagnose startet auf einer eigenen Kopie
des gesamten jeweiligen Zustands einschließlich ausstehender Ankünfte
und retinaler Spuren. Die Diagnosen verändern den Lernverlauf nicht.

Je Serie sind 16 Netzstarts mit vier synthetischen Formenfamilien
gekreuzt. Die Bilder haben 320 × 200 Orte. 512 Zellen mit anfangs je
16 eingehenden Synapsen, 1 ms Laufzeit und Gewicht 0,43 ergeben 8192
Kontakte. 64 Eingangsstellen erhalten wiederholte Rezeptorverzweigungen.
Die feste Erregungsdosis 0,160033 stammt aus der Kalibrierung von LR-0074.
Die Kontrollarme haben vertauschte Zuordnungen, vollständig eingefrorene
Gewichte oder keinen Kopieimpuls beim Lernen. Alle übrigen Eingaben,
Zeitpunkte und Anfangsgraphen sind innerhalb der jeweiligen Kombination
aus Netzstart, Reizfamilie und Vorlauf gleich.

### Gekoppelter Arm

| Serie | Vorlauf | Zugang vor Bild / 256 | Außerhalb der Motorstellen / 256 | Bildstille / 1152 | Bildsättigung / 1152 | Zusätzliche Eingangsstellen beim Bild¹ / 256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1,4 ms | 0 | 42 | 117 | 47 | 138 |
| 1 | 3,4 ms | 0 | 42 | 119 | 43 | 88 |
| 1 | 6,4 ms | 0 | 41 | 123 | 30 | 35 |
| 2 | 1,4 ms | 0 | 84 | 179 | 2 | 151 |
| 2 | 3,4 ms | 0 | 84 | 182 | 4 | 96 |
| 2 | 6,4 ms | 0 | 84 | 179 | 2 | 41 |

¹ Fälle, in denen gegenüber dem Bild allein im selben Ausgangszustand
mindestens eine weitere Eingangsstelle zum Zeitpunkt des Bildimpulses
feuert. Gleichzeitig können andere Zellen wegfallen. Die getrennten
Bildproben für Stille und Sättigung betreffen dagegen die letzten 256
Zellen und ein 12-ms-Fenster. [Vollständige Zähler und Intervalle](results/summary.csv)

**Primäre Prüfung verfehlt.** Der Zugangsunterschied 3,4 minus 1,4 ms
beträgt in beiden Serien null Prozentpunkte. Gefordert waren mindestens
15 Punkte mit positiver unterer Intervallgrenze. Schon die reine
Kopieprobe erzeugt an keiner Eingangsstelle vor dem Bild einen Spike.
Das gilt auch für das kürzere 1-ms-Fenster, für die Gegenproben und alle
vier Messzeitpunkte zusammen, also 0 von 24.576 Kopieproben. Die
Bildstille verändert sich um +0,17 bzw. +0,26 Prozentpunkte, die
Sättigung um −0,35 bzw. +0,17 Punkte. Die Aktivitätsgrenzen sind damit
eingehalten.

**Kein Erwerbsnachweis.** Bei 3,4 ms gibt es in jeder Serie 0/128 neue
A- und 0/128 neue B-Treffer. Der Anteil erhaltener neuer A-Fälle hat
keinen Nenner. Eine feste Galerie vom Start ändert den Befund nicht.
Auch die eingefrorene und die vertauschte Bedingung bleiben bei null.
Die Zugangsmessung hat hier einen Bodeneffekt. Sie entscheidet nicht,
ob an anderen Stellen des Netzes Information gespeichert wurde.

**Sekundärer Befund.** Beide Bilder derselben Diagnose unterscheiden
sich allein durch die vorherige Kopie. Zusätzliche aktive Eingangsstellen
treten bei 3,4 gegenüber 1,4 ms in Serie 1 um 19,53 Prozentpunkte seltener
auf, mit 95%-Intervall der Differenz [−29,69, −10,16]. In Serie 2 sind
es 21,48 Punkte [−30,08, −13,28]. Beim Vergleich des gekoppelten Arms
mit der eingefrorenen Bedingung bei 3,4 ms betragen die Differenzen
nur −0,39 [−5,08, +3,13] bzw. +0,39 [−3,52, +3,91] Punkte. Auch
vertauschte Paare erzeugen eine ähnliche Wirkung. Bei 3,4 ms fallen
in 24 bzw. 19 von 256 Fällen mindestens eine Eingangsstelle gegenüber
dem Bild allein weg. Ohne Frühspike an dieser Stelle kann ihre eigene
durch einen Frühspike ausgelöste Sperre diesen Ausfall nicht erklären.
Die Befunde passen zu unterschwelliger zeitlicher Integration.
Eine bestimmte Ursache der veränderten Spannung ist damit nicht isoliert.
[Alle Vergleiche](results/effects.csv)

**Geometrie und Eingriffe.** Am Eingang gibt es bei 3,4 ms in den
primären Diagnosezuständen beider Serien höchstens zwei direkte
erregende Kontakte aus den acht stimulierten Stellen pro Ziel. Die
größten vorzeichenbehafteten Summen der Amplituden aus Ruhe erreichen
0,6485 bzw. 0,6132 bei Schwelle 1. Diese Rechnung berücksichtigt weder
Restpotential noch indirekte Wege. Die vollständige Unterbrechung der
direkten Kanten sowie die beiden paarigen Eingriffe ergeben ebenfalls
0/256 frühe Zugänge je Serie. Die Kontrollunterbrechung trifft jeweils
dasselbe Ziel, Vorzeichen und dieselbe Leitungszeit.

| Serie | Kontrollierbare / alle entfernten Kanten¹ | Gewichtssumme direkt / Kontrolle | Frühere Quellspikes direkt / Kontrolle |
| --- | ---: | ---: | ---: |
| 1 | 2160 / 2176 | 932,69 / 930,07 | 9548 / 5623 |
| 2 | 1956 / 1976 | 844,03 / 841,84 | 7880 / 3616 |

¹ Summen über die 256 Prüfungen pro Serie, mit wiederholtem Zählen
derselben Kante bei mehreren Prüfungen. Die Quellaktivität bleibt
deutlich verschieden. Die Eingriffe testen nur die reine Kopieantwort.
Eine spezifische Rolle einzelner Wege für die spätere Bildantwort ist offen.

**Unsicherheit.** Die gepaarten 95%-Intervalle basieren auf 4000
gekreuzten Bootstrapziehungen über die Netz- und Quellenachsen.
Das Intervall [0, 0] der Zugangsänderung entsteht mechanisch aus den
durchgehend leeren Antworten. Es schließt seltene Ereignisse außerhalb
der geprüften 16 × 4 Kombinationen pro Serie nicht aus.

## E09c · Interne Koinzidenz in einer vorgegebenen Geometrie

Die [separat festgelegte Funktionskontrolle](PAIRING.md) trennt
Lernfähigkeit der bestehenden Paarregel von der Frage, ob passende
Leitungswege in einem räumlichen Gewebe entstehen. X und Y feuern in
beiden Richtungen je einmal mit 2 ms Abstand. Die Laufzeiten richten
die Impulse bei einer Richtung in U und bei der anderen in V zeitlich
aufeinander aus. Ein gleich großer Zusatzpuls erreicht beide Ausgänge
beim Lernen 200 µs später. In allen Diagnosezweigen fehlt er. Die
Auswertung erfasst ausschließlich die Identität der im gesamten
32-ms-Fenster aktiven Ausgangszellen.

| Lernbedingung | Serie 1 vollständig / 64 | Serie 2 vollständig / 64 |
| --- | ---: | ---: |
| Lokale Paarregel, Zusatzpuls bei 4,2 ms | 64 | 64 |
| Gewichte eingefroren | 0 | 0 |
| Ohne Zusatzpuls | 0 | 0 |
| Zusatzpuls bei 12,2 ms | 0 | 0 |
| Alle Laufzeiten 2 ms | 0 | 0 |
| Im zweiten Block erneut die erste Folge | 0 | 0 |

Jede Serie enthält 32 Gewichtsstarts und beide Lernreihenfolgen.
Vor A antwortet keine Ausgangszelle. Nach A und zwei Ruhefenstern
antwortet allein die vorgesehene Zelle auf A. B bleibt zunächst stumm.
Nach B und nochmals nach acht Ruhefenstern (256 ms) lösen beide Folgen
jeweils nur die passende Zelle aus. Einzelimpulse und leere Kontrollen
bleiben stumm. Beim Wiederholen von A bleibt A in allen Sitzungen
erhalten, B wird in keiner erworben. Die gepaarten Abstände zu den
Kontrollen betragen jeweils 100 Prozentpunkte. Da alle 32 Gewichtssätze
jeder Serie denselben Gegensatz zeigen, fällt das Bootstrapintervall
jeweils auf diesen Stichprobenwert zusammen.
[Einzelkriterien](results/pairing.csv) · [Vergleiche](results/pairing_effects.csv)

**Wie die Antwort entsteht.** Eine nachträgliche Auswertung der
[4096 Lernfenster](results/trajectory.csv.gz) zeigt jeweils genau einen
Ausgangsspike. In 1860 Fenstern liegt die Summe der beiden beteiligten
Gewichte vorher unter 1 und der Spike erfolgt beim Zusatzpuls bei 4,2 ms.
In 2236 Fenstern reicht die gemeinsame Ankunft bei 4,0 ms bereits aus.
Der erste solche frühere Spike liegt je nach Gewichtssatz zwischen der
fünften und elften Präsentation des jeweiligen Blocks. Die zwei Gewichte
zum anderen Ausgang ändern sich in keinem dieser Fenster. Die langfristige
Interferenz bei gemeinsam genutzten Synapsen bleibt deshalb offen.

**Eingriff nach dem Lernen.** Aus Ruhe neu aufgebaute Systeme mit den
vier gemessenen Endgewichten und den ursprünglichen Laufzeiten trennen in
beiden Serien 64/64 Sitzungen. Bei Ersetzung durch einheitliche
Laufzeiten sind es 0/64. Die untrainierten Gewichte lagen im Bereich
0,455–0,485, die Endgewichte hier bei 0,531–0,563. Die vorgegebene
Geometrie trägt also wesentlich zur Zeitselektivität bei.
Der wenig gestörte Prüfbereich ist begrenzt. Bei 1,5, 1,9, 2,1 und
2,5 ms gelingt die Trennung für alle Gewichtssätze. Bei 0,5, 1, 3
und 4 ms gelingt sie bei keinem.

## E09d · Vorhersage an neuen Gewichten und Abständen

Nach der E09c-Nachrechnung wurden [zwei weitere Abstände](TRANSFER.md)
vor der nächsten Prüfung festgelegt. Für 32 frische Gewichtssätze in
beiden Lernreihenfolgen wurden nur die vier Endgewichte übergeben.
Die mathematische Vorhersage betrachtet zwei positive, einzeln
unterschwellige Impulse aus Ruhe. Der erste Beitrag klingt mit einer
Zeitkonstante von 4 ms ab. Bei zeitlichem Abstand Δ ist die Spannung
zur zweiten Ankunft im Modell gleich `a · exp(−Δ/4000 µs) + b`.
Die Vorhersage verlangt die passende Aktivierung für beide Richtungen
und den Ausschluss einer Antwort am jeweils anderen Ausgang.

Die [Gewichtstabelle](results/transfer_weights.csv) und die Prognose
`NERVA_Math/research/validation/E09d.csv` wurden vor den Prüfungen
durch SHA-256 festgelegt. Die vier Diagnosen pro Sitzung zweigen erst
nach der letzten Pause ab. Alle 64 wiederholten Lern- und Ruheverläufe
stimmten vollständig mit den reinen Trainingsläufen überein.

| Abstand | Trennung vorhergesagt und beobachtet | Ausfall vorhergesagt und beobachtet | Abweichungen |
| --- | ---: | ---: | ---: |
| 1,3 ms | 10 | 54 | 0 |
| 2,7 ms | 12 | 52 | 0 |

**128/128 korrekte Prognosen bei 22/128 erfolgreichen Trennungen.**
Für beide Abstände kommen positive und negative Fälle vor. Die
statistische Variation stammt aus 32 Gewichtssätzen. Beide Reihenfolgen
führten pro Gewichtssatz zu identischen Endgewichten und Entscheidungen.
Zusammengefasst bleiben 11 erfolgreiche Trennungen bei 64 verschiedenen
Kombinationen aus Gewichtssatz und Abstand. Das reduzierte Modell
sagt hier die Antwort unter gegebenen Endgewichten voraus.
Entstehung der Gewichte, räumliche Selbstorganisation und andere
Schaltungen liegen außerhalb dieser Aussage.
[Beobachtungen](results/transfer.csv) · [Prüfkriterien](results/transfer_gates.json)

## Technische Reproduktion und nächster Versuch

Alle 1536 E09b-Sitzungen wurden vor und nach der Umstellung auf
`GraphBuilder` vollständig ausgeführt. Die Auftrags- und Ausgabehashes
aller Sitzungen sowie die Probe- und Ergebnistabellen stimmten überein.
Für den ersten Lauf betrug die summierte CPU-Zeit 289,49 s, die größte
resident gemessene Prozessgröße 59.864 KiB. Laufzeiten hängen von
paralleler Last ab. Der Vergleich untersucht deterministische Inhalte.
Auch die 1024 nativen Aufrufe von E09c und die 128 von E09d wurden
erneut vollständig und ohne Hashabweichung reproduziert.
[Binärstände und Vergleich](results/migration.json)

**Folgehypothese.** Im 512-Zellen-Gewebe könnte die bisher ungenutzte
unterschwellige Kopie mit einer gemeinsamen schwachen Hintergrunderregung
zeitlich selektiv zusammentreffen. Als nächster Versuch bieten sich
frische Graphen mit zufälligen Laufzeiten aus einem festen Multiset und
ein positions- und gewichtsgleicher Arm mit vertauschten Laufzeiten an.
Der Lernpuls erreicht alle Eingangsstellen gleich stark. Gegenproben lassen
ihn aus, verschieben ihn bei gleicher Dosis, frieren die Gewichte ein oder
vertauschen die Folgen. Nach dem Lernen bleiben alle Pulse außer der
Kopie aus. Die Identität gewonnener A-Fälle, ihr Erhalt nach B, neue
B-Treffer und die Bildaktivität werden erneut getrennt geprüft.
Die Dosis muss auf eigenen Kalibrierstarts vor der Bestätigung feststehen.
Erst ein erfolgreicher Erwerb im Gewebe motiviert eine neue Prüfung mit
unabhängigen Debian-Aufnahmen. Die vorliegenden Versuche enthalten keine
frischen VM-Beobachtungen.
