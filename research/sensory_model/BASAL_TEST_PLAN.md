# Auswahl unter Konkurrenz bei unvollständiger Sicht

**Funktionshypothese zu den Basalganglien.** Wenn sich zwei bereits
gelernte Handlungen anbieten, könnte die Hemmung der konkurrierenden
Weiterleitung die gefragte Handlung auch bei einem schwächeren Zielreiz
erhalten. Wir prüfen diese Teilfunktion im vorhandenen
[visuellen Auswahlkreis](../sensory_organization/competition.md).
Der Kreis hat keine anatomisch ausgearbeiteten Basalganglien.
Die bisherige Leistung bei zwei vollständigen Reizen ist bekannt.
Die folgenden Ergebnisse werden erst nach diesem Plan berechnet.

## Versuchsaufbau

* Verwende 24 Startwerte von 32400 bis 32423. Lerne bei jedem in zwei
  getrennten Netzen entgegengesetzte Bedeutungen für die Fragen w und g.
  Übe in der bekannten Folge SS je 96 Aufgaben mit nur einer besetzten
  Position. Ein Lehrerimpuls für die Bewegung kommt nur bei passender
  Frage. Bildreihenfolge und Antwortbelegung bleiben je Start gepaart.
  Die Abstände der beiden Positionen zur Frage sind 2.400 und 3.600 µs.
* Vergleiche bei 640 Zellen und 15.904 Kontakten die
  [früher gewählte Einstellung](../sensory_organization/competition_confirmation.py)
  mit der gleichen Schaltung bei hemmender Ausgangsstärke null.
  Kontrolliere zusätzlich die frühere bessere mittlere Schwelle 1,12
  ohne Hemmwirkung, Hemmung des eigenen Weges statt des anderen,
  fehlendes Fragelernen sowie fehlendes Motorlernen. Keine nachträgliche
  Schwellenwahl. Vergleiche zwischen den beiden Hauptarmen sämtliche
  Übungsimpulse, Änderungen und Endgewichte. Falls diese nicht gleich
  sind, kann die Wirkung auch während des Lernens entstanden sein.
* Prüfe nach dem Lernen ohne Lehrerimpuls und ohne Gewichtsänderungen
  in den drei zurückgehaltenen Ansichten `zoom2`, `joint`, `bold`.
  Zeige jede Frage mit jedem der vier Zeichen i, m, c und x einzeln
  an jeder Position. Die angefragte Stelle enthält dabei das Ziel
  oder ist leer. Zeige zusätzlich alle geordneten Paare verschiedener
  Zeichen. Prüfe jedes Paar vollständig sowie mit nur 18 der 24
  aktiven Elektroden beim ersten oder beim zweiten Zeichen.
  Wähle die erhaltenen Elektroden reproduzierbar je Start, Ansicht und
  Zeichen, unabhängig von Frage, Position, Bedeutung und Schaltung.
  Die Häufigkeit eines geschwächten Zeichens verrät die Antwort nicht.
  Ergänze ein schwarzes Bild. Die Einzelreize erlauben eine Kontrolle
  der Kosten bei fehlender Konkurrenz.

## Festgelegte Auswertung

Primär je Start die Differenz der Anteile richtiger Bewegungen
zwischen gegenseitiger Hemmung und Stärke null bei geschwächtem Ziel
und vollständigem Konkurrenten bestimmen. Der Nenner umfasst
3 Ansichten × 12 geordnete Paare × 2 Fragen × 2 Bedeutungen = 144.
Die Entscheidung fällt anhand der vier Gruppen von je acht Motorzellen.
Das eindeutig höchste positive Ergebnis gewinnt. Bei einem geteilten Maximum
zählt die Antwort als Konflikt, bei null als Stille. Fehler, Konflikte
und Stille bleiben im Nenner. Bei einem leeren Ziel ist allein Stille
richtig. Prüfe zusätzlich, ob das weitergegebene Muster den tatsächlich
gezeigten Elektroden des gefragten Zeichens entspricht.

Berichte den mittleren gepaarten Unterschied in Prozentpunkten,
ein 95-%-Perzentilintervall aus 20.000 Ziehungen ganzer Starts mit
Zurücklegen, mehr / gleich / weniger Treffer und die Leistung der
Kontrollen. Der primäre Vergleich spricht für einen Vorteil unter
diesen Bedingungen, wenn die untere Intervallgrenze über null liegt.
Alle übrigen Vergleiche einschließlich des Effekts bei geschwächtem
Konkurrenten sind beschreibend. Die anderen Ansichten sind dem
Netz beim Lernen unbekannt, die Ausgangsaufnahmen früheren Studien
bekannt. Keine Aussage über die Notwendigkeit einer bestimmten
Hirnregion oder die selbstständige Bedienung einer VM.
