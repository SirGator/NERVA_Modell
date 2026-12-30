# Vorabfestlegung zu Wiederherstellung und Erhalt einer visuellen Regel

Wir prüfen, ob eine gelernte Auswahl nach zusätzlicher Übung
unbrauchbar werden kann, obwohl ihre Information noch für einen
erfolgreichen Abruf ausreicht. Im Mittelpunkt steht die
[Vorhersage vor der Auswahl](regulation.md). Ihre Schaltung bleibt
in allen Fällen dieselbe. Wir greifen an den eingehenden Gewichten
der Auswahl, der Vorhersage und der Motorik ein.

## Was bereits bekannt ist

Nach zwei Blöcken mit je 48 Einzelübungen gelingen auf Start 30670
alle 18 kombinierten Fälle. Nach drei Blöcken scheitern alle.
Die Grenzen orientieren sich an den mittleren Summen des zweiten
Blocks dieses Starts. Die [Vorserie](retention.py) auf 30671 bis
30676 und ein [Versuch zum Umlernen](switches.py) auf 30680 bis
30683 laufen bei der Vorbereitung dieser Prüfung. Bei den ersten
vier vollständigen Starts der Vorserie reicht eine nachträgliche
Begrenzung nur der Vorhersage nach dem dritten Block für alle
72 Fälle. Ein entsprechender Eingriff allein an der Auswahl
verbessert die Antworten zwischen zwei Bildern. Er stellt keinen
der 72 kombinierten Fälle wieder her. Nach sechs Blöcken reicht
der späte gemeinsame Eingriff selten. Die Begrenzung nach jeder
Übung erhält wesentlich mehr Fälle.

## Eingriffe

Die [bestehende lokale Begrenzung][budget] schützt den Anfangswert
0,0001 jedes plastischen Kontaktes. Die festen Kontakte bleiben in
voller Stärke erhalten. Übersteigt die Summe der 128 lernenden
Eingänge einer Zelle ihre Grenze, wird der hinzugekommene Anteil
jedes Eingangs um denselben Faktor verkleinert. Die drei Grenzen
betragen 1,075 für die Auswahl, 0,5 für die Motorik und 1,0 für die
Vorhersage. Jeder Bereich hat 32 Zielzellen mit 4.096 lernenden
Kontakten. Die tatsächlich entfernte Gewichtssumme kann sich
zwischen den Bereichen unterscheiden.

Ein Eingriff beim Abruf wirkt auf eine Kopie des fertigen Zustands.
Er verwendet keine Gewichte aus einem früheren Stand. Eine zweite
Versuchsform begrenzt die Eingänge während der Übung nach jedem
einzelnen Fall. Sie kann damit das weitere Lernen beeinflussen.
Die Begrenzung liest nur die aktuellen lokalen Gewichte. Es gibt
keinen Rückgriff auf alte Speicherstände oder Messergebnisse.
Die motorischen Demonstrationen erreichen das Netz während der
Übung wie bisher über die 32 Demonstrationszellen.

## Neue Stichprobe und Messgrößen

24 neue Starts von 30700 bis einschließlich 30723 durchlaufen
[16 Bedingungen](retention_confirmation.py) mit je zwei Bedeutungen,
insgesamt 768 Simulationen. S bezeichnet 48 Übungen mit ursprünglicher
Zuordnung, N vertauscht die Positionen, M vertauscht die zugeordneten
Bewegungen innerhalb der Paare i/m und c/x. Alle Bedingungen
verwenden dieselben vorhandenen Ansichten und den ruhigen Eingang
der Elektroden.

Der primäre Anteil verlangt je Paar und neuer Ansicht alle
24 Bewegungs- und Ruheentscheidungen aus dem
[vorigen Prüfplan](REGULATION_PLAN.md). Zusätzlich werden die
18 einzelnen Urteile je Start festgehalten. So lassen sich **dieselben**
Fälle durch Lernen, Ausfall und Eingriff verfolgen. Sekundär
berichten wir die innere Auswahl, die Übertragung auf h, r und y
und die Bewegungen unter geänderter Zuordnung.

## Drei Hauptvergleiche

1. Nach drei gleichen Blöcken wird nur die Vorhersage beim Abruf
   begrenzt. Als Vergleich dient der unberührte Stand.
2. Nach drei gleichen Blöcken vergleichen wir die späte Begrenzung
   der Vorhersage mit der späten Begrenzung der Auswahl.
3. Nach sechs gleichen Blöcken vergleichen wir die Begrenzung aller
   drei Bereiche nach jeder Übung mit der gemeinsamen Begrenzung
   erst beim Abruf.

Alle Vergleiche verwenden den Unterschied der Anteile pro Start,
einschließlich der Starts mit Gleichstand. Für einen deutlichen
Vorteil verlangen wir eine Untergrenze über zehn Prozentpunkten
im 98,33-%-Intervall aus 99.999 Ziehungen ganzer Starts und eine
einseitige obere Binomialsumme unter 0,05 / 3 für die Zahl der
Starts mit mehr als zehn Punkten Gewinn. Bei 18 Fällen entsprechen
zwei zusätzliche Erfolge mehr als zehn Punkten.

Ein Erfolg auf der Kopie belegt eine erhaltene Möglichkeit zum
Abruf unter diesem Eingriff. Bleibt der Erfolg aus, ist damit
keine Zerstörung einer erlernten Regel nachgewiesen. Die Bedingungen
mit vertauschter Regel oder Bewegung und die eingefrorene Fortsetzung
sind ergänzende Kontrollen.

[budget]: https://github.com/SirGator/NERVA/blob/7ebd5c2f057e6d7df9a0ef130cb4947011e74bf3/src/framework/budget.rs
