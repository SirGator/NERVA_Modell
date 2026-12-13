# EFR3 · Ergänzt ein Bildfeld zu früh oder auf die falsche Frage?

Wir übertragen die in [H273](../intrinsic/H273.md) festgelegte
Konkurrenzregel auf alle 36 ursprünglichen Netze von
[EFR1b](EFR1-results.md). Das Verfahren wurde an einzelnen
H271-Bildern und einem B-Netz entwickelt. Die Auswertung ist
eine nachträgliche Prüfung auf bekannten Aufnahmen.

## Gleiche Eingaben und getrennte Eingriffe

Wir reproduzieren die zwölf Lerndurchgänge mit den 16
Fragebildern aus H268, den ursprünglichen 256 Sensorstellen
und dem archivierten Programm. Für jeden Lauf müssen die
192 Antwortmuster und die Lernendstände mit EFR1b übereinstimmen.
Danach bleiben diese Netze unverändert.

Für jedes Netz entstehen eigene Kontakte nach der Regel
von [H272](../intrinsic/H272.md) mit allen 272 Sensorbildern
von H268. Die dritte Antwortwelle bestätigt die gleichzeitig
vollständig getroffenen Bildmuster. Eine Zelle benötigt zwei
Bestätigungen. Bei mehreren bestätigten Alternativen im selben
Feld trägt sie dort zu keiner davon bei.

Wir prüfen die 272 Sensorbilder von [H271](../intrinsic/H271-results.md)
mit den so bestimmten Kontakten in folgenden Bedingungen.

* Alle rekurrenten Kontakte bleiben wirksam.
* Wir unterbrechen die ausgehenden synaptischen Beiträge der
  in EFR1b gewählten Gruppe. Feld und Konkurrenz bleiben bestehen.
* Die H273-Kontrolle erhält dieselbe Zahl ausgewählter Zellen
  je Sensor mit kleinstem Schnitt und Startwert 273.
* Vier weitere Kontrollen übernehmen die Kontrollgruppen
  aus EFR2 mit gleicher Zahl je Sensor und Ausgangsgrad.
  Sie unterbrechen damit genau gleich viele Kontakte.

Der direkte Vergleich lernt nach derselben Regel an denselben
272 H268-Bildern, verwendet aber unmittelbar die 256 binären
Sensorwerte. Er hat keine rekurrenten Verbindungen, die sich
unterbrechen ließen. Als Bezug zählen wir zusätzlich die
vollständigen optischen Treffer ohne jede Ergänzung.

## Messgrößen

In allen Varianten bleiben vollständige Treffer erhalten.
Nur ein vollständig fehlendes Feld darf ergänzt werden, wenn
eine einzige Alternative mindestens drei Viertel ihrer
Kontakte und jede andere höchstens ein Viertel erreicht.
Wir prüfen separat, ob daraus eine vollständige Vorlage
entsteht und welchen bestätigten Ausgang sie vorschlägt.

Vor der Frage zählen wir alle Ergänzungen in den Fenstern
0 bis 8, die erstmals betroffenen Durchgänge, die ausgelösten
Vorschläge und die belegten Zeitpunkte. Die gesperrte Vorschau
zählt als Beobachtung. In Fenster 9 teilen wir nach den vier
Wortlauten aus H271 auf. Wir unterscheiden allein richtige,
allein falsche, konkurrierende und fehlende Tastenvorschläge
sowie Ruhe. Eine zusätzliche Auswertung verbindet das
Ausbleiben einer vorzeitigen Taste mit dem allein richtigen
Vorschlag. Die Fenster 10 bis 16 bleiben für eine getrennte
Beschreibung der Antworten erhalten.

Alle Bilder sind vorgegeben, auch wenn ein Vorschlag von
der ursprünglichen Taste abweicht. Es gibt keine motorische
Rückwirkung und keinen Gastzugriff. Die Ausgangszuordnung
und das richtige Zeichen dienen ausschließlich der nachträglichen
Wertung. Ein passender Vorschlag ist keine ausgeführte Handlung.
