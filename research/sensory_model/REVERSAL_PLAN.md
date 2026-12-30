# Vorabfestlegung zum Umlernen durch Hemmung während der Übung

Die [bisherige Untersuchung](switches.md) ergab nach einem
Regelwechsel viele Aktivierungen der Auswahlzellen bei fehlender
Demonstration. Wir prüfen, ob der vorhandene motorische Vorimpuls
solche Aktivierungen hemmen kann. Die zusätzliche Hemmung muss
weiterhin Lernen bei einer passenden Demonstration zulassen.

## Vorwissen und Schaltung

Die Suche auf Start 30690 und die ersten drei vollständig
ausgewerteten Starts der [Vorserie](reversal.py) sind bekannt.
Auf diesen drei Starts löst die Kombination aus zusätzlicher
Hemmung und stärkerer Demonstration nach vier Blöcken mit
umgekehrter Frage 54 von 54 Fällen. Nur Hemmung, nur stärkere
Demonstration sowie dieselbe Hemmung mit einer Mikrosekunde
Verzögerung lösen jeweils keinen vollständigen Fall. Die Parameter
der Kombination sind für diese Prüfung festgelegt.

32 [zusätzliche Kontakte][guard] führen von einer vorhandenen
hemmenden Zelle zu den beiden Auswahlgruppen. Die Zelle feuert
nach dem gemeinsamen Vorimpuls der Motorik. Während der Übung
trifft die Hemmung mit Stärke 0,44 bei 7.401 µs ein. Der
Demonstrationseingang an den Auswahlzellen wird von 0,58 auf 0,92
erhöht. Jede der 32 Demonstrationszellen erreicht beide Seiten
gleich. Das Netz hat 675 Zellen und 20.192 Kontakte. Die
[Gewichtsgrenzen](retention_pilot.md) gelten nach jeder Übung,
außer bei zwei benannten Zusatzkontrollen.

## Gemeinsame Aufgabe

Die 24 neuen Starts 30740 bis 30763 durchlaufen
[zehn Bedingungen](reversal_confirmation.py) mit je zwei Bedeutungen
der Fragebilder. Die anfängliche Übung enthält zwei Blöcke S.
Es folgen vier Blöcke N mit vertauschten Fragebedeutungen.
Die Bilder und die Reihenfolge der 48 Übungen pro Block sind
unabhängig von der Bedeutung. Pro Übung erscheint nur ein Zeichen.
Die Vorstufe bleibt außerhalb des Versuchs. Die Reize sind die
ruhigen Elektroden der bisherigen Bilder.

Der primäre Anteil verlangt je Paar und zurückgehaltener Ansicht
alle 24 richtigen Bewegungen und Ruheentscheidungen **nach der
neuen Regel**. Es gibt 18 solche Fälle pro Start. Für die
Vorhersage im Test bleibt die Verschaltung unverändert. Als
Eingabe dient ausschließlich die Bildfolge.

## Hauptvergleiche

Die Kombination wird mit derselben Schaltung unter folgenden
Änderungen verglichen.

1. Nur die stärkere Demonstration wirkt. Die 32 neuen Kontakte
   haben die Stärke null.
2. Nur die zusätzliche Hemmung wirkt. Die Demonstrationsstärke
   bleibt 0,58.
3. Beide Änderungen wirken. Die Hemmung trifft bei 7.402 µs ein.

Jeder Vergleich erhält ein 98,33-%-Intervall aus 99.999 Ziehungen
ganzer Starts. Ein deutlicher Vorteil verlangt eine Untergrenze
über 25 Prozentpunkten und eine einseitige obere Binomialsumme
unter 0,05 / 3 für die Zahl der Starts mit mehr als 25 Punkten
Gewinn. Mit 18 Fällen pro Start entspricht dies mindestens fünf
zusätzlichen vollständigen Erfolgen.

## Zusätzliche Kontrollen

Mit beiden Änderungen ausgeschaltet bleibt die zusätzliche
Kontaktzahl erhalten. Die Zeiten werden auch eine Mikrosekunde
früher geprüft. Die Begrenzung ist einmal ganz ausgeschaltet und
einmal nur nach je zwölf Übungen aktiv. Das Netz mit beiden
Änderungen wird auch direkt nach den ersten zwei Blöcken und nach
vier weiteren Blöcken S im Anschluss an die Umkehr geprüft.

Wir zählen einzeln die Spikes bei Übungen mit und ohne
Demonstration, die Aktivität auf der jeweils anderen Seite und
außerhalb des Ankunftszeitpunkts. Außerdem prüfen wir, ob sich
gelerntes Gewicht und Prüfspur zwischen der zu späten und der
unwirksamen Hemmung unterscheiden. Das genaue innere Muster und
die Weitergabe neuer Zeichen ohne vorherige Bewegungszuordnung
werden ergänzend ausgewiesen. Diese Prüfung entscheidet über
den Regelerwerb unter den genannten Bedingungen. Für die
Geschwindigkeit des Wiederlernens ist eine getrennte Messreihe
vorgesehen.

[guard]: ../examples/sensory_organization/timed_visual/regulator.rs
