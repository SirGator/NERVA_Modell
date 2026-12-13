# Zusatzprüfung · Zusammenspiel und Reichweite einer Änderung

Der Hauptversuch ist ausgewertet. Das Netz mit gemeinsamen
Kanälen hat 1 786 vollständige Treffer. Die Sequenzstufe
hat 1 751 und eine höhere F1 für die Argumente. Die
pauschale Übertragung der ersten Entwicklungsfehler je Wort
und Absicht hat den vollständigen Abruf massiv verschlechtert.
Die folgenden Zusatztests sind daraufhin geplant. Ihre
Testmenge ist bekannt und liefert keine unabhängige Bestätigung.

## Gemeinsame Entscheidung zweier spezialisierter Leser

Beide Stufen geben 111 Werte pro Wort ab. Addiere die
Potenziale des Lesers mit gemeinsamen Kanälen mit Gewicht
1−λ und die Potenziale der Sequenzstufe einschließlich der
Übergänge mit Gewicht λ. Suche wie bisher die beste zulässige
Folge. Addiere vor dem Lesen aller Wortrollen denselben
Offset auf den Kanal ohne Markierung. Dieser beeinflusst die
Abwägung zwischen fehlenden und fälschlich angenommenen Rollen.
Verwende λ aus 0, 0,25, 0,5, 0,75, 1 und den Offset aus
−0,25, −0,125, 0, 0,125, 0,25. Auswahl nach vollständig
richtigen Entwicklungssätzen. Bei Gleichstand kleinster
Absolutbetrag des Offsets, dann kleineres λ, dann kleinerer
Offset. Kontrollen mit beiden einzelnen Stufen und identischer
Wahl des Offsets. Erst danach die Prüfantworten berechnen.
Für das Werkzeug die Entwicklungsauswahl gegen die unveränderte
Stufe vergleichen und nur bei mehr vollständigen Treffern
übernehmen. Diese Kombination kostet zusätzliche Verbindungen.

## Reichweite der Korrektur

Für eine gezielte Korrektur bekommt die schnelle Schaltung
pro Wortposition und normalisiertem Satz eine exakte Adresse.
Spezialisierte Eingänge und kurze Adressen können sich nicht
überschneiden. Dieselbe Platzgrenze von 256 wie im
[ersten Transfer](UPDATE.md). Erster und letzter Unterricht
auf derselben Adresse dürfen sich unterscheiden. Der letzte
Wert zählt. Gemessen werden tatsächliche Aufnahme, Ablehnung,
Wiederaufnahme nach Neustart und Änderung richtiger Antworten
auf anderen Texten.

Dazu ein Kontrollversuch mit **übertragbaren** Adressen.
Wie zuvor die erste tatsächliche Fehlermeldung zu einem Wort
und einer vorhergesagten Absicht im Entwicklungssatz betrachten.
Für die Übertragung zusätzlich die bisherige Wortmarkierung
einbeziehen. In der konservativen Variante müssen mindestens
zwei verschiedene normalisierte Entwicklungstexte mit dieser
Kombination vorkommen und alle beobachteten Zielkanäle
übereinstimmen. Diese Zählung benötigt zusätzliche temporäre
Daten und ist unabhängig vom Speicher für die Endanwendung.
Eine zweite Kontrolle nimmt ohne Übereinstimmungsprüfung
den ersten beobachteten Fehler. Jeweils die ersten 256
zugelassenen Adressen aufnehmen. Mit eingefrorenem `joint`
messen, wie viele komplette Anfragen in der ursprünglichen
und der strengen Testmenge gewonnen werden oder verloren gehen.
Das Werkzeug soll ohne ausdrückliche Freigabe zur Übertragung
Korrekturen nur im bestätigten Satz anwenden.
