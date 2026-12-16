# LR-0090-D · Vorabplan für nativen Kontextabruf

## Versuchsfrage

Kann dieselbe sensorische Eingabe je nach unmittelbar erlebtem
Kontext unterschiedliche gelernte Folgen auslösen? Die Kontext-
und Folgegruppen werden für jede Reizbelegung auf zufällige
Zelladressen gelegt. Der unveränderte LR-0080-Rust-Host kennt
nur Pulse, Probezeitpunkte und den Zustand der Plastizität.
Das Gewebe umfasst 256 Zellen und pro Zelle 64 eingehende
Kontakte. Die Kontaktwahl kennt die Belegung der Reize nicht.

Jede Erfahrung enthält einen Kontext, die in beiden Kontexten
identische Eingabe und eine darauf folgende sensorische Darbietung
einer der zwei möglichen Ausgabepopulationen. Die Reihenfolge
der Kontexte ist innerhalb jedes Erfahrungspaars zufällig.
Ab dem Ende jedes Trainingsabschnitts werden unabhängig
geforkte Prüfungen ohne Plastizität und ohne Darbietung der
Ausgabe ausgeführt. Eine Probe misst die Zahl verschiedener
Zellen jeder Folgegruppe im Antwortfenster.

## Explorative Kalibrierung

Der Pilot auf drei Netz- und Reizpaaren variierte Anzahl
der Kontextpulse (6, 8, 10, 12, 16), Zahl der gemeinsamen
Cue-Pulse (4, 6, 8), Abstand vom Kontext zur Cue
(450, 1.250 µs), Cue zur Folge (1.600, 2.000 µs) und pro
Kontext erlebte Wiederholungen (12, 20). Die explorative
Wahl berücksichtigt zuerst beide korrekten Ausgaben und
keine eindeutige Ausgabe bei isolierten Komponenten,
danach beide korrekten Ausgaben ohne diese Zusatzforderung.
Gewählt wurden 8 Kontextpulse und 8 gemeinsame Cue-Pulse,
1.250 bzw. 1.600 µs Abstand und je 12 Wiederholungen.
Pilotstarts werden in der unabhängigen Prüfung ausgelassen.

## Unabhängige Prüfung und Kontrollen

Zwei Serien kreuzen jeweils sechs Netzstarts mit vier
Reizbelegungen. Pro Sitzung gelten dieselben Körperparameter.
Die erste Phase wird vor und nach 12 Erfahrungen je Kontext
geprüft. Danach folgen 32 leere 32-ms-Fenster (1,024 s Ruhe),
12 nicht zugehörige Erfahrungspaare und weitere 12
Erfahrungen je Kontext mit gewechselten Folgen. Die
neuen Erfahrungspaare verwenden eigene, untereinander
disjunkte Adressen. Beide geübten Kontexte bleiben in allen
Proben dieselben physischen Eingaben.

- Gelernt und eingefroren erleben dieselben Pulse.
- In der unbegleiteten Kontrolle liegt der Folgepuls
  zusätzlich 10 ms später. Anzahl und Orte bleiben gleich.
- Im Arm mit gekreuzter Zuordnung werden beide Folgen
  bereits im Erwerb vertauscht. Cue und Kontexte ändern
  sich über alle Arme hinweg nicht.
- Zur Prüfung der Wirkung der Kontextspur trifft derselbe
  Kontext 12 ms früher ein. Cue-Zeit, Folgefenster und
  Anzahl der Pulse bleiben gleich.
- Isolierter Kontext, isolierte Cue und Leerlauf prüfen,
  ob die häufigeren Einzeleindrücke die Ausgabe bereits
  auslösen. Eine zusätzliche Probe lässt jeweils ein
  Viertel der Kontextpulse aus.

Die erste Kontextstimulation erfolgt bei 16.000 µs,
die Cue bei 17.250 µs. Das feste externe Antwortfenster
läuft von 17.500 bis 20.250 µs ab Beginn der Probe.
Die Zahl individueller Zellen in der Zielgruppe muss
mindestens vier betragen und die der Gegengruppe um
mindestens zwei übersteigen. Für einen Sitzungstreffer
müssen beide Kontexte getrennt die erwartete Folge liefern.

## Kriterien

In jeder Bestätigungsserie muss der Anteil beidseitig korrekter
Sitzungen im gelernten Arm bei mindestens 50 % liegen. Die
Vorsprünge gegenüber Einfrieren und unbegleiteten Pulsen
müssen jeweils mindestens 20 Prozentpunkte betragen und
die Untergrenzen der gepaarten 95-%-Intervalle über null liegen.
Dabei werden Netzstarts und Reizbelegungen als getrennte,
gekreuzt resampelte Achsen behandelt.

Die Vertauschung soll bei mindestens 50 % der Sitzungen
in beiden Armen die jeweils entgegengesetzte Antwort
erzeugen. Eigenständig geprüft wird die strengere
Konjunktion, die beide Antworten und Enthaltung für
jede isolierte Komponente und bei leerem Eingang verlangt.
Für diese Zusatzforderung gilt ebenfalls eine Zielquote
von 50 % je Serie. Die zeitliche Kontextunterbrechung
prüft einen Verlust an vollständig korrekten Sitzungen
von mindestens 20 Prozentpunkten mit positiver gepaarter
unterer Intervallgrenze. Abruf nach Ruhe, Interferenz,
Auslassung und Umlernen wird getrennt ausgewertet.

Die Gruppen werden hier über physische Reize erzeugt.
Die Prüfung misst zwei neuronale Folgen eines Sinnessignals.
Als Referenz dient das Rasterergebnis von [NDM-2](../NDM-2.md),
das eine Auswahl in der Umgebung mit Wirkungsmessung verwendet.
Der direkte numerische Leistungsvergleich sowie die Integration
mit den LR-0090-C-Repräsentationen erfordern eine gemeinsame
Aufgabe und bleiben gesonderte Untersuchungen.
