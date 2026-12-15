# LR-0079 · Explorative Zusatzfrage zum Schutzzeitpunkt

Festgelegt nach den zwei PS-Serien. Die Sperre nach zwei Bestätigungen
verbesserte dort den Trennwert bei sehr wenigen robusten A/B-Sitzungen.
Ist der Schutz zu früh wirksam oder dauert er zu lange?

* Unabhängige Netzstarts 79101–79108 und 79111–79118, je gekreuzt mit
  Belegungen 7951–7954 bzw. 7961–7964. 256 Orte, 64 Anschlüsse,
  keine räumliche Verstärkung, festes Kontaktlayout. 50 gemeinsame
  Fenster und sieben Probenpaare wie im [Hauptplan](PLAN.md).
  Alle zwölf Arme teilen die jeweiligen Ausgangszustände.
* Vergleich ohne Schutz A/B, A/A und eingefroren. Bei A/B Bestätigungen
  2, 8, 12 oder 16 mit Sperre für 16 Fenster. Zusätzlich 2, 8 oder 12
  mit vier Fenstern. Dazu 8 mit langer Sperre und A/A oder
  durchmischtem Verlauf. Bestätigung bedeutet positive Ankunft mit
  folgender lokaler Entladung binnen 3.500 µs. Die native Sperre
  wirkt ab dem Folgefenster und kann lokal erneuert werden.
* Vorab ausgewählter Arm sind acht Bestätigungen mit langer Sperre.
  In beiden Serien soll er gegenüber frühem Schutz mit zwei Bestätigungen
  den Anteil robuster A/B-Sitzungen mit positiver unterer Intervallgrenze
  erhöhen. Gegenüber ungeschütztem Lernen verlangen wir gleichzeitig
  mindestens +0,03 Trennung mit positiver Untergrenze und je über −0,05
  als Untergrenze für die Differenzen bei robustem A/B und A-Erhalt.
  Außerdem positiver abgesicherter A/B-Gewinn gegenüber eigener
  Wiederholung und eingefrorenem Lernen. Keine nachträgliche Auswahl
  der besten Dauer. Die übrigen Arme dienen der Diagnose.
* Gleiche Quotienten, leere Fälle und gepaarte 95-%-Intervalle wie im
  Hauptplan. Ein Schutzfensterzähler ist die Summe geschützter Kontakte
  über die Lernfenster. Er zählt auch Spuren ohne weiteren Lernwunsch.
  Falls die Regel die Kriterien verfehlt, folgt keine Übernahme als
  Standard des Frameworks.
