# Vorabfestlegung · Begrenzte Speicherzellen

[Forschungshintergrund](https://gureckislab.org/publications/love_etal_2004.pdf)
ist die Rekrutierung bei überraschender Rückmeldung in SUSTAIN.
Hier prüfen wir eine davon angeregte eigene Schaltung. Allgemeine
Zuordnungen werden zuerst eingeübt. Dann laufen Antworten und spätere
Bestätigungen durch einen zweiten Speicher bei eingefrorener erster
Stufe. Weder Testgüte noch Kennungen, Losnummern oder Aufgabengrenzen
gehen in die Auswahl einer Speicherzelle ein.

## Mechanismus

* Ein neues Signal erzeugt eine Wahl der ersten Stufe und aktiviert
  eventuelle Zellen für dieselbe Kombination. Nur die Lehrphase
  bringt danach den Zielimpuls. In der bedingten Variante löst
  die Abweichung der **ersten** Stufe einen Speicherbedarf aus.
  Eine passende, bereits besetzte Zelle wird wiederverwendet.
  Passt die allgemeine Wahl wieder, wird der alte Eintrag frei.
  Erkennbar gleiche Darbietungen steigern einen lokalen Zähler.
  Beobachtete Klassen sind keine unabhängigen Bestätigungen.
* Bei vollem Speicher wird in der Hauptvariante zuerst die Zelle
  mit wenigsten gleichgerichteten Lehrereignissen ersetzt, bei
  Gleichstand die am längsten unbestätigte. Die Kontrolle wählt
  immer die am längsten unbestätigte. Eine weitere Kontrolle
  speichert unterschiedslos jede unterrichtete Kombination,
  mit denselben Zählern und demselben Ersetzungsverfahren.
  Weitere Vergleiche sind ein gesperrter Speicher, die bloße
  erste Stufe sowie direktes Lernen mit der Margenregel.
* Freigegebene Zellen bilden eine genaue Übereinstimmung der
  aktiven Eingänge ab. Zusätzliche Auswertung mit Ähnlichkeit
  ab 0,8 nach dem Sørensen-Dice-Koeffizienten. Höchster Wert
  gewinnt, bei mehreren widersprechenden Gewinnern keine
  Übernahme. Ein gedächtnisgestützter Ausgang hat Vorrang.
  Die Anwendung verwendet die exakte Variante. Geprüft werden
  auch die Reihenfolge der Ablesung und der erneute Abruf nach
  einem Neustart.

## Konstruiertes Material

32 neue Lose ab 12901. Je 16 Zeilen und Spalten wie beim
[Kapazitätsversuch](../corroboration/PRESSURE.md). Die erste
Stufe lernt die Zeilenregel ohne Zugriff auf die Zielwerte
der späteren Ausnahmen. Unterricht an 128 Paaren, die übrigen
128 Kombinationen prüfen die Übertragung. Danach drei
aufeinanderfolgende Blöcke A, B, C bei demselben Speicher.
A und B enthalten je 64 verschiedene Kombinationen aus den
128 zunächst ungeübten. Pro Block 16 zufällige Ausnahmen.
Acht der Ausnahmen aus A und ebenso viele gewöhnliche Fälle
aus A erhalten zwei weitere Bestätigungen vor B. In C kehren
acht der 16 Ausnahmen aus A zur Regel zurück und acht
andere zuvor gewöhnliche Fälle aus A werden zu Ausnahmen.
C lehrt genau diese 16 Änderungen einmal. Danach Prüfung
aller 256 Fälle, einschließlich der unveränderten ersten 128.
Getrennt verlorene und erhaltene Ausnahmen, übernommene
Änderungen und erworbene B-Fälle, auch deren Minimum je Los.

Kapazitäten 8, 16, 24, 32 und 64. Hauptvergleich nach C ist
die Gesamttrefferquote bei 24 Zellen gegenüber unterschiedsloser
Speicherung mit 24 Zellen. Zusätzlich dasselbe Verfahren ohne
Bestätigungszähler. Bei 32 Speicherplätzen sind nach C genau 32
Ausnahmen nötig, ein vorübergehender Überlauf ist möglich.
Zusatzkontrolle mit umgekehrter C-Reihenfolge. Keine Zusage
eines Vorteils für häufig bestätigte Antworten.

## Deutsche Aussagen

Die Vorhersagen des allgemeinen Modells auf Prüfdaten sind
versiegelt, ihre Treffer noch unbekannt. Die folgende Prüfung
verwendet die strengen **Entwicklungsfälle** als neue Lektionen,
einmal in fester Reihenfolge nach SHA-256 mit Präfix 12951.
Jeder Fall erhält einmal seine echte Kategorie. Gemessen
werden die spätere Abfrage derselben Fragen und die Wirkung
auf bisher ungeübte Formulierungen der strengen Testmenge.
Kein Unterricht aus dem Test. Für den zweiten Speicher gibt
es nur Wort- und Wortpaarkanäle einschließlich vorher
unbekannter Wörter. Eine erhaltene Antwort auf bekannte
Beispiele belegt keine Übertragung.

Kapazitäten 32, 128, 256 und 512. Hauptvergleich bedingte
gegen unterschiedslose Speicherung auf bereits unterrichteten
Entwicklungsfragen bei 256 Plätzen. Zusätzliche Messung mit
weicher Übereinstimmung und direktem Weiterlernen. Dieselbe
Lehrfolge für alle Varianten. Weil der Entwicklungssatz
bereits der Modellwahl diente, gilt der Nachunterricht als
Diagnose. Zu den Prüfentscheidungen der ersten Stufe liegen
noch keine Resultate vor. Im künstlichen Vergleich werden
ganze Lose paarweise 4 000-mal wiedergezogen (Start 12952).
Bei den deutschen Fällen nur die Häufigkeiten dieser einen
Unterrichtsfolge und die Differenzen gleicher Fälle berichten.
