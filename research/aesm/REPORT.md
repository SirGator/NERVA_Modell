# LR-0077 · Lokale Entwicklung und Erhalt zeitlicher Selektivität

15. Dezember 2026 · [Versuchsaufbau und Reproduktion](README.md)

## Was wurde geprüft?

Anders als beim Vier-Zellen-Versuch LR-0075 ist der Koinzidenzweg
hier unbekannt. Die Neuronen im rekurrenten 3D-Gewebe erhalten zwei
räumlich verteilte Reize im Abstand von 2 ms. A und B haben dieselben
Eingangszellen und Dosen in umgekehrter zeitlicher Reihenfolge.
Ein gleicher Zusatzpuls an alle Gründerzellen begleitet die Lernfenster.
Weder der Puls noch eine externe Zuordnung benennt eine Zielzelle.
Für die Antwort zählt ausschließlich, **welche** ungetriebenen
Gründerzellen im gesamten 32-ms-Fenster feuern. Diagnosezweige
erhalten keinen Zusatzpuls.

Die [Festlegung](PLAN.md) verlangt zuvor stille Zellen und strikt
richtungsspezifische Antworten. Ein neu selektiver A-Fall muss nach
A, vor B, nach B, nach Ruhe, nach gleichzeitigen statt zeitversetzten
Reizen und zuletzt bei 25 % Eingangsausfall weiterhin nur auf A
ansprechen. Ein B-Fall muss zunächst auch nach A und der kurzen Pause
still bleiben. Ab Erwerb von B gelten dieselben Bedingungen. Eine
Sitzung ist robust, sobald mindestens eine solche Zelle je Richtung
vorliegt. Das Kriterium beschreibt die gemeinsame Verfügbarkeit zweier
neuronaler Antworten. Semantisches Verstehen und autonomer Abruf für
eine Handlung bleiben offen.

Die erste Serie kreuzt sechs Netzstarts mit drei Eingangsverteilungen.
Eine zweite verwendet neue Starts und neue Verteilungen. Die Intervalle
beruhen auf 4000 gemeinsamen Bootstrapziehungen über die beiden Achsen.
Weder einzelne Spikes noch Zellen oder Prüfzweige zählen als unabhängige
Wiederholungen. Die geringe Zahl unterschiedlicher Quellen begrenzt
die Präzision.

## Hauptbefund

Zunächst 256 Zellen bei festem Volumen, acht Eingänge je Zelle, davon
zwei Fernkontakte. Nachschub 29 Einheiten pro Zelle und Fenster.
Bei allen vier Varianten lernt STDP. Jede Tabellenzelle enthält die
beiden Serien, mit je 18 Sitzungen.

| Zusätzliche Entwicklung | Neue A- und B-Fälle in derselben Sitzung | Nach B, Ruhe und Störung gehalten | Zusätzlich nach Eingangsausfall robust |
| --- | ---: | ---: | ---: |
| Keine | 18 / 18 | 16 / 16 | 8 / 6 |
| Laufzeiten | 18 / 18 | 17 / 17 | 7 / 3 |
| Kontakte | 12 / 8 | 0 / 0 | 0 / 0 |
| Kontakte und Laufzeiten | 11 / 10 | 0 / 1 | 0 / 0 |

**Das vorab festgelegte Vorteilskriterium wurde verfehlt.** Gemeinsamer
Umbau minus feste Schaltung ergibt −44,4 Prozentpunkte mit gepaartem
95%-Intervall [−83,3, −11,1] und −33,3 Punkte [−72,2, 0]. Ein
Nachteil ist in beiden Stichproben sichtbar. Das zweite Intervall
schließt null ein. Beim Vergleich der Varianten fällt besonders der
Kontaktumbau auf. Laufzeitanpassung allein lässt viele Fälle bis
zur Störung bestehen. Dass auch sie die Robustheit erhöht, zeigen
diese Daten nicht. [Gepaarte Kontraste](results/effects.csv)

**Erhalt der Identitäten.** Bei fester Geometrie bleiben nach der
Störung 68 von 209 und 69 von 178 neuen A-Zellfällen selektiv.
Mit beiden Änderungen bleiben 3 von 188 bzw. 13 von 248.
Die nachträgliche Aufteilung im Nachbarprojekt
`NERVA_Math/research/validation/check_aesm.py` unterscheidet den
ersten Verlust nach B, in der Ruhe oder nach dem gemeinsamen Reiz.
Bei voller Entwicklung gehen 149 bzw. 175 A-Fälle bereits bis Ende
des B-Blocks verloren. Von insgesamt 185 bzw. 235 erstmals
verlorenen A-Fällen feuern 168 bzw. 213 bei beiden Richtungen.
Der häufigste Fehler ist damit die Mitaktivierung. Eine über viele
Reize gemittelte Aktivitätszahl kann ihn verdecken.

**Kontrollen.** Ohne jegliche Anpassung gab es null robuste Sitzungen.
In Serie 1 traten dort zeitweise sechs neue B-Zellfälle auf. Keiner
überdauerte die Störung. Allein eine geänderte Antwort im fortgesetzten
Zustand reicht folglich als Lernnachweis nicht aus. Bei Entwicklung
ohne STDP sowie ohne Hintergrundpuls blieb die Zahl robuster Sitzungen
ebenfalls null. Die Wiederholung von A statt B bei voller Anpassung
ergab eine bzw. null robuste Sitzungen. Schutz vor Abbau und zusätzlicher
Schutz vor Gewichts- und Laufzeitänderung ergaben je null robuste
Sitzungen. Der [gesonderte Gewichtsvergleich](RECALL.md) prüft den
anderen, besser abschneidenden Arm mit neuen Ausgangsbedingungen.

## Zeit, Betrieb und Ressourcen

Die Energiewerte sind dimensionslose Modellkosten. Der Simulator bucht
auch eine nicht finanzierbare Betriebsleistung als Anforderung und
weist den nicht gedeckten Teil aus. Er meldet abgelehnte Entwicklungsanträge
ebenfalls als Fehlbetrag. Diese Anträge können sich wiederholen. Bei
Bedarf wird die lokale Plastizität beschränkt. Ein ungedeckter
Betrag erzwingt keine elektrische Abschaltung.

| 256 gemischt, je 18 Sitzungen | Anforderung Serie 1 / 2 | Gedeckt Serie 1 / 2 | Verbliebene ursprüngliche Fernkanten je 9216, Serie 1 / 2 |
| --- | ---: | ---: | ---: |
| Feste Wege mit STDP, 29 | 6.033.936 / 6.088.618 | 5.959.982 / 5.983.800 | 9216 / 9216 |
| Laufzeitanpassung, 29 | 6.411.785 / 6.450.187 | 6.024.948 / 6.029.085 | 9216 / 9216 |
| Kontaktumbau, 29 | 6.994.552 / 7.101.166 | 5.878.626 / 5.888.265 | 6675 / 6673 |
| Beide, 29 | 7.726.414 / 7.720.867 | 5.780.822 / 5.745.155 | 6523 / 6429 |
| Beide, 20 | 6.747.358 / 6.689.891 | 4.402.245 / 4.374.412 | 5981 / 5850 |
| Beide, frei | 11.764.442 / 13.755.782 | 11.764.442 / 13.755.782 | 7080 / 7300 |

Die feste Variante liefert 1,492 bzw. 1,314 robuste A/B-Zellpaare je
Million angeforderter Einheiten, gezählt als Minimum der beiden
Richtungszahlen pro Sitzung. Bei gemeinsamem Umbau im mittleren Budget
sind es jeweils null. Beim knappen Budget gibt es in einer Sitzung der
zweiten Serie ein robustes Paar. Die freie Bedingung erreicht in beiden
Serien null. Die Zahl erhaltener Fernkontakte belegt allein keine
funktionale Übertragung. In diesem Versuch liegt der Neubauradius 0,9
unter der Fernschwelle 1,4. Im unbewegten Gewebe kann ein verlorener
Fernkontakt deshalb nur durch kürzere Wege ersetzt werden.

**Zeitliche Diagnose.** Die mittlere Zeit bis zur ersten Entladung
außerhalb der Eingänge, ab Fensterbeginn, beträgt vor A 3139 bzw.
3111 µs. Bei gemeinsamem Umbau und 29 Einheiten sinkt sie nach der
Störung auf 2428 bzw. 2447 µs. Die feste Schaltung erreicht 2472 bzw.
2403 µs. In der freien Variante sinkt der Mittelwert sogar auf
1067 bzw. 678 µs. Hier feuern jedoch schon **vor dem ersten äußeren
Impuls bei 1000 µs** in 18 bzw. 26 von je 36 Diagnosefenstern Zellen.
Sechs bzw. 17 Fenster erreichen mindestens 90 % Rekrutierung. Bei
29 Einheiten und gemeinsamem Umbau ist die Voraktivität in allen
72 Fenstern null, die Sättigung tritt nur einmal auf. Ein früher erster
Spike ist deshalb für sich kein Beleg schnellerer Reizverarbeitung.
[Messwerte und Intervalle](results/intervals.csv)

## Größe und Verteilung

Robuste Sitzungen bei 29 Einheiten, jeweils Serie 1 / Serie 2 von je 18.

| Gewebe | STDP | Zusätzlich Laufzeiten | Zusätzlich Kontakte | Alle drei |
| --- | ---: | ---: | ---: | ---: |
| 128 lokal | 1 / 0 | 2 / 0 | 0 / 0 | 0 / 0 |
| 128 gemischt | 1 / 2 | 0 / 4 | 0 / 0 | 0 / 0 |
| 256 lokal | 3 / 6 | 1 / 5 | 0 / 0 | 0 / 0 |
| 256 gemischt | 8 / 6 | 7 / 3 | 0 / 0 | 0 / 0 |

Die höhere Masse vergrößert auch die Zahl der Eingangszellen und
möglichen Antwortzellen. Dichte, Kontaktlängen und Gesamtkosten ändern
sich mit. Aus der Tabelle lässt sich kein reiner Größeneffekt ableiten.

In der [Zusatzserie mit räumlicher Entwicklung](DEVELOPMENT.md) entstehen
über acht Varianten und 144 Sitzungen 240 Tochterzellen, keine wird
entfernt. In den fortgesetzten Fenstern tritt kein Spike dieser Zellen
auf. Der gleichförmige Lernimpuls wirkt nur auf die Gründer. Ein einzelner
Startkontakt mit Gewicht 0,4 ist aus Ruhe unterschwellig. Die Untersuchung
liefert keinen Nachweis nutzbarer Integration der neuen Zellen. Die
linke bzw. rechte Quelle überträgt insgesamt 107.952 bzw. 111.135
Einheiten an lokale Konten. Es gibt eine bzw. null robuste Sitzungen.
Bei gleichmäßigem Nachschub 21 gibt es ebenfalls eine. Diese Fallzahlen
rechtfertigen keine Platzierungsempfehlung.

## Archivübertragung auf Debian

Die ersten beiden unvergrößerten Aufnahmen jeder von vier Familien aus
LR-0074 bilden die beiden physischen Reize. Die unveränderte retinale
Projektion wertet die vorzeichenbehafteten RGB-Änderungen aus. Bei sechs
neuen Netzstarts und 29 Einheiten werden unter fester Geometrie 3/24
Sitzungen robust, mit zusätzlicher Laufzeit- oder Kontaktanpassung und
bei beiden Änderungen jeweils 0/24. Nach Zoom hält in diesen vier
Varianten keine Sitzung beide Richtungen mit denselben Zellidentitäten.
Bei 20 Einheiten gelingt dies für Laufzeitänderung und für beide
Änderungen jeweils in einer von 24 Sitzungen. Die Archivwiederholung
prüft die Empfindlichkeit gegenüber einer anderen Eingangsverteilung.
Weder eine neue unabhängige VM-Validierung noch Zeichenerkennung sind
damit belegt.

## Zusätzliche Prüfung des Erwerbs mit fester Geometrie

Nach der ersten Auswertung wurden [eigene Kontrollen](RECALL.md) mit
zwölf frischen Netzstarts und vier frischen Quellen festgelegt. Eine
zweite Ausführung jeder Sitzung baut für jede Diagnoseprobe den Graphen
aus denselben Anfangskoordinaten und den zu diesem Zeitpunkt gemessenen
Gewichten neu auf. Sämtliche Lernfenster bleiben zwischen den
Ausführungen identisch. Wir verlangen robuste Antworten an denselben
Zellkennungen im laufenden und im neu aufgebauten System.

| Lernblockfolge | Robuste A-Zellfälle | Robuste B-Zellfälle | Beide Richtungen in derselben Sitzung |
| --- | ---: | ---: | ---: |
| STDP, A dann B | 64 | 55 | 15/48 |
| STDP, zweimal A | 72 | 10 | 7/48 |
| Eingefroren, A dann B | 0 | 0 | 0/48 |

Die Häufigkeit gemeinsamer Erfolge steigt gegenüber zweimal A um 16,67
Prozentpunkte, mit Intervall [−6,25, +41,67]. Gegenüber der
eingefrorenen Kontrolle steigt sie um 31,25 Punkte [12,50, 54,17].
Damit verfehlt die Studie auch hier das vorab festgelegte Kriterium,
das einen gesicherten Vorteil über beide Kontrollen verlangt.
Der separat gemessene Unterschied robuster B-Zellen pro Sitzung
gegenüber zweimal A beträgt +0,9375 [0,375, 1,854]. Das stützt einen
eng begrenzten Effekt der B-Erfahrung in den Gewichten. B-selektive
Zellen entstehen gelegentlich auch ohne B-Lernblock. Die Diagnose
misst ihre Selektivität für genau zwei Abfolgen.
[Einzelpaare](results/recall_pairs.csv) · [Kontraste](results/recall_effects.csv)

## Ergänzende Prüfungen

Der [Versuch mit größerem Wachstumsradius](../aesm_paths/README.md)
prüft neu entstandene Fernkontakte gegen gleich viele Nahkontakte
derselben Sender. Der [Versuch zum Startkontakt](../aesm_paths/BIRTH.md)
isoliert die Erregbarkeit neuer Zellen. Beide Reihen verwenden eigene
Netzstarts und Reizquellen. Die frühe Mitaktivierung zuvor selektiver
Zellen bleibt als Erklärung für den Gedächtnisverlust zu prüfen.

## Folgeversuch

Zunächst bei gleicher Zahl neuer und entfernter Kontakte, gleichem
Nachschub und identischen Ausgangsgraphen prüfen, ob der Verlust
überwiegend durch gleichzeitig auf A und B reagierende Zellen
vermittelt wird. Den Umbau zeitlich getrennt nur im A-Block, nur im
B-Block oder nur in der Störphase erlauben. Einen zufälligen,
distanz- und vorzeichengleichen Ersatz ergänzen. Primär den Übergang
von A-selektiv zu beidseitig aktiv vor und nach B messen. Parallel
wieder beide robusten Richtungen und die Wiederholung von A als
Kontrolle verlangen. Diese Diagnose könnte die Veränderung des
Kontaktbestands von der zeitlichen Fehlzuordnung unterscheiden.
