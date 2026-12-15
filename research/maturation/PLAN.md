# LR-0079 · Erste Erregbarkeit und Reifungsdauer

Explorativer Versuch nach LR-0078. Plan vor dem ersten Lauf. Kann ein
vorübergehend veränderter Schwellenwert nach dem Einfügen einer kleinen
Zellgruppe später noch deren Einfluss auf ältere Antworten verändern?

## Physischer Ablauf

Je Serie kreuzen wir sechs Netzstarts und drei Quellen vollständig.
Serie 1 verwendet 79121–79126 und 79321–79323, Serie 2 verwendet
79221–79226 und 79421–79423. Die 128 ursprünglichen Zellen mit
1024 Kontakten entsprechen der gemischten Geometrie aus LR-0077.
Jede Quelle zieht mit Python random.sample 64 verschiedene Eingangsorte,
je 32 für A und B, jeweils aufgeteilt in 16 X und 16 Y. Gleiches Netz
und gleiche Eingänge für alle Varianten einer Sitzung.

* 12 Lernfenster A, acht Leerfenster, 16 Fenster B, acht Leerfenster.
  Ein Fenster dauert 32 ms. Die Reihenfolge für A ist XY bei geradem
  Netzseed, sonst YX. B verwendet die Gegenrichtung. Impulse 1,6
  bei 1 und 3 ms, Hintergrund 0,2 bei 4,2 ms nur an Gründern und nur
  während der Präsentation. STDP wie LR-0077, Obergrenze 1,5. Ab dem
  Ende von A jede Variante mit lernenden oder eingefrorenen Gewichten.
* Keine Einfügung oder 16 neue erregende Zellen nach A vor Beginn der
  Leerphase bzw. genau zu Beginn der ersten neuen B-Erfahrung. Auswahl
  der Gründer über einen eigenen deterministischen Zufallsstrom je Netz.
  Fester Versatz +0,03 entlang der x-Achse. Pro neuer Zelle vier
  nächste verschiedene erregende ältere Zellen als Quellen und drei
  nächste ältere Zellen außerhalb dieser vier als Ziele. Gleichstand
  nach ID. Alle sieben Kontakte mit Gewicht 0,4 und Laufzeit 1 ms.
  Keine direkten Impulse an neue Zellen. Keine Umplatzierung.
* Anfangsschwellen 0,6 oder 1,3 während der ersten zwei oder acht
  Fenster nach Einfügung, dann jeweils Sprung auf 1. Kontrolle mit
  konstanter Schwelle 1. Alle Änderungen folgen dem äußeren Zeitplan.
  Der Versuch prüft kontrollierte Einfügung und Reifung. Die Wahl der
  Kontaktgeometrie und aller Geburtszeitpunkte ist konstruiert.
* Proben auf getrennten Kopien ohne Lernen und ohne Hintergrund nach A
  vor Einfügung und am Ende. A und B jeweils in beiden Reihenfolgen,
  zusätzlich ein Leerfenster. Am Ende erneut mit allen 48 Ausgängen der
  Kinder blockiert. Schon ausgesandte Impulse gehen weiter. Kein
  Zurücksetzen des Vorzustands. Auswertung erst nach dem Durchlauf.

## Kriterien

Nur die 64 Gründer ohne externe Reizorte gehen in den Richtungsvergleich
ein. Die erste Entladung pro Probe wird in 1-ms-Bins codiert, Stille
nach allen regulären Bins. Ein früherer Bin bei XY als bei YX oder
umgekehrt bestimmt das Vorzeichen. Gleichstände einschließlich
gemeinsamer Stille liefern keine Richtungsantwort. A-Erhalt ist die
Anzahl gleicher Zell-ID-Vorzeichen-Paare nach A und am Ende. B-Zugang
zählt am Ende richtungsabhängige Zellen ohne anfängliche B-Richtung.
Beides sind Diagnosen einer externen Auslese. Es gibt keine Antwortlabels,
keine Leistungsrückkopplung und keinen Test semantischer Fähigkeiten.

Hauptkontrast bei plastischen Gewichten und Einfügung zu B-Beginn ist
0,6 über acht Fenster gegen konstant 1. Getrennte Prüfgrößen je Sitzung:

1. Zahl verschiedener Kinder mit Spike in den ersten acht B-Fenstern.
2. Zahl der älteren Nicht-Eingabezellen mit verändertem Erstbin nach
   Ausgangssperre am Ende, über beide A- und beide B-Proben summiert.
   Zusätzlich Stille und Antwort auf leere Probe prüfen.
3. Zahl erhaltener A-Richtungen und neu hinzugekommener B-Richtungen.
   Ein Erwerbseffekt muss zusätzlich die eingefrorene Kontrolle übertreffen.

Gepaarter Bootstrap über Netzstarts und Quellen je Serie mit 4000
gekreuzten Ziehungen, 95-%-Perzentilintervalle, Seed 79129.
Ein positiver Hinweis je Größe verlangt positive Untergrenze in beiden
Serien. Alle Nullfälle verbleiben im Vergleich. Weitere Varianten und
Eingriffe sind deskriptiv. Zeit seit Einfügung und Lerngelegenheiten bei
abweichender Schwelle ändern sich gemeinsam. Begrenzte Zahl von Quellen
und mehrere Vergleiche erlauben keine allgemeine Bestätigung.
