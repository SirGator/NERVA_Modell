# Wiedereinspeisung der gemessenen Y-Welle

Explorativer Eingriff nach der Auswertung. Dieselben zwölf bereits
gemessenen Sitzungen mit vier gemeinsamen Stellen und 128 Kontakten
zu 2,08/128 Anfangsgewicht. Keine neue Stichprobe. Prüfen, ob die
zusätzlich aktiven Zellen am Zeitpunkt der Y-Antwort die Übertragung
schon ohne Vorgeschichte X messbar verschlechtern.

Nach exakt demselben Lernen vier getrennte Probekopien je Fall ohne X.
Je aktivem Ort ein unveränderter Puls bei 2500 µs. Prüfen, ob die
tatsächliche Maske der unmittelbaren Entladung exakt der gesetzten
entspricht. Anregung der 16 vorgesehenen Y-Zellen, der vollständigen
gemessenen Welle, ihrer Schnittmenge mit den vorgesehenen Zellen
und der Schnittmenge mit gleich vielen zufälligen zusätzlichen
Zellen wie in der Welle. Die Neuziehung erhält die Zahl erregender
und hemmender Zusatzquellen getrennt und verwendet alle Orte außerhalb
der vorgesehenen 16. Ein Zufallszug je Fall mit deterministischem
Startwert aus Sitzung und Hinweis, ohne Ziehung anhand der Antworten.

Vergleich mit der ursprünglichen fortlaufenden Kette, jeweils exklusive
Stellen der Z- und W-Gruppen bei 4000 und 5500 µs. Primär Z korrekt.
Wenn die Welle gegenüber der Schnittmenge in beiden Serien mindestens
25 Prozentpunkte verliert und jeweils die untere Grenze der gepaarten
95-%-Intervalle für den Vorteil der Schnittmenge positiv ist, reicht
das Hinzufügen der beobachteten Zusatzorte unter diesen Voraussetzungen
für einen messbaren Rückgang. Bootstrap über Netzstarts und Belegungen,
4000 Ziehungen, Seed 8309. Die Kontrolle mit Neuziehung und der Vergleich
mit der ursprünglichen Kette dienen der Diagnose. Alle Eingriffe erfolgen
auf Kopien ohne Lernen und verändern den Organismus nicht.

## Ergebnis

Die [ursprünglichen Kopien](results/composition.csv) hatten nach Ruhe
die drei direkt abgefragten Übergänge auf 24 und 23 von 24 Pfaden
gemeinsam korrekt. Dieselben 47 Fälle verfehlten die fortlaufende
Kette. Die tatsächliche erste Zwischenwelle umfasste bei 20 und 20
Fällen alle vorgesehenen 16 Y-Zellen. In keinem der 48 Fälle entsprach
die gesamte aktive Menge exakt der vorgesehenen. Summiert gab es 462
und 419 zusätzliche aktive Zellen sowie nur 4 und 5 fehlende.
Bei disjunkten Reizen lagen alle aktiven Y-Zellen innerhalb der
vorgesehenen Menge, trotz einzelner fehlender Entladungen.

Die [erneute Stimulation](results/reentry/summary.csv) verwendet
jeweils dieselben 24 Zuordnungen je Serie. Die Spalten messen die
einzelnen Stufen, ohne Erfolg auf der vorigen zu fordern.

| Ausgangspunkt bei 2500 µs | Z korrekt A / B | W korrekt A / B |
|---|---:|---:|
| Unveränderte fortlaufende Kette nach X | 7 / 1 | 0 / 0 |
| Auf einer Kopie die gemessene Y-Welle ohne X | 6 / 1 | 0 / 0 |
| Nur der in dieser Welle aktive Teil der vorgesehenen Y-Zellen | 24 / 24 | 5 / 6 |
| Derselbe Teil plus neu gezogene Zusatzquellen | 15 / 22 | 4 / 5 |
| Alle 16 vorgesehenen Y-Zellen ohne Zusätze | 24 / 24 | 5 / 6 |

Die Differenz für Z zwischen Schnittmenge und gemessener Welle beträgt
+75,00 [25,00 bis 100] und +95,83 [83,33 bis 100] Prozentpunkte.
Beide [Kriterien](results/reentry/gates.json) sind in diesem
explorativen Eingriff erfüllt. Die Zusatzquellen allein reichen zum
beobachteten Einbruch auf gleichartigen Kopien aus. Ihre Zahl alleine
erklärt den Unterschied zur Neuziehung nicht. Bei 842 und 798
angeregten Zellorten über die 24 Proben je Serie enthalten Welle und
Zufallskontrolle jeweils 166 und 130 hemmende Quellen. Das hält
weder Ausgangsgrad noch Gewichtssumme, Zielwahl oder Verstärkung
der Kontakte gleich. Ein einziger Zufallszug je Fall begrenzt die
Aussage. Das erneute Feuern aus dem Ruhezustand rekonstruiert keine
Membranpotentiale oder Refraktärzustände der fortlaufenden Kette.

Die hohe Z-Quote im reduzierten Eingriff überträgt sich nur eingeschränkt
auf W. Eine nachträgliche Auswahl der richtigen Zellen würde die
Zielinformation voraussetzen. Sie ist ausschließlich eine
Kontrollintervention und steht NERVA im Betrieb nicht zur Verfügung.

## Prüfung und Daten

[reentry.py](reentry.py) vergleicht jeden vollständigen ursprünglichen
Lauf ohne die angehängten Proben mit seinem gespeicherten
Ausgabedigest. Jede neue Kopie muss die vorgelegte Zellmenge exakt
erzeugen und darf kein Gewicht verändern. Die [240 Fallzeilen](results/reentry/cases.csv.gz)
enthalten die ursprünglichen 48 und vier zusätzliche Ansichten je Fall.
Alle Eingaben, Ergebnisse und Falltabellen wurden auf den neu erzeugten
Ursprungsdaten exakt reproduziert. Das [Skript](verify.sh) wiederholt
beide Teile. Der Eingriff ist kein unabhängiger Bestätigungstest.
