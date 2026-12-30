# Hilft eine feste Aufteilung der Lernraten innerhalb jeder Region?

Nach dem ersten Lernen wirken [gemeinsame Ausgangsgrenzen](QUESTION_PLAN.md)
an den Eingängen zur Auswahl und zur Vorhersage. Jede dieser
Regionen enthält vier Gruppen mit je acht Zellen. Die
Schwellen steigen innerhalb jeder Gruppe. Wir untersuchen,
ob die Zuordnung einer festen Lernrate zu einer Schwelle
das gleichzeitige Abrufen beider Regeln verändert.

## Auswahl aus der Vorserie

Auf Start 31300 der noch laufenden [Vorserie](question_rates.py)
gelangen bei halbierter Lernrate auf den unteren vier
Schwellenrängen beider Regionen nach 96 neuen Übungen alle
18 alten und alle 18 neuen Fälle. Das galt für beide Reihenfolgen
der neuen Fragen. Bei den oberen vier Rängen gelang zu diesem
Zeitpunkt kein Fall. Nach 192 neuen Übungen gingen in der ersten
Variante bereits Erfolge verloren. Die Vorserie ist eine offene
Suche und bleibt von der folgenden Auswertung getrennt.

## Vorab festgelegter Vergleich

Wir verwenden die neuen Starts 31340 bis 31363, die gleichen
Bilder und Bewegungen wie beim [Tausch der Fragebilder](question_layout.md)
und ausschließlich die lokale Bildmessung. Für jeden Start
testen wir beide Zuordnungen von u und f zu den Übungsfolgen.
Die erste Phase mit w und g dauert 96 Übungen. Wir prüfen den
Stand vor der zweiten Phase, nach 96 sowie nach 192 Übungen mit
den neuen Fragen. Die Übung der zweiten Phase enthält kein
weiteres Beispiel mit w oder g als Frage.

| Lernrate relativ zur Grundrate | Auswahl | Vorhersage |
|---|---|---|
| Unverändert | alle 1 | alle 1 |
| Gleichmäßig | alle 0,75 | alle 0,75 |
| Untere Ränge | untere Hälfte 0,5 | untere Hälfte 0,5 |
| Obere Ränge | obere Hälfte 0,5 | obere Hälfte 0,5 |
| Gegenläufig | obere Hälfte 0,5 | untere Hälfte 0,5 |

Alle übrigen Kontakte behalten den Faktor 1. Die letzten vier
Varianten besitzen über die 8.192 Eingänge beider Regionen
denselben mittleren Faktor. Die Zahl aktiver Kontaktpaare
und die tatsächlich gelernten Gewichte können abweichen. Die
Schaltung erhält keine Angaben zu Frage, Lernphase oder Erfolg.

## Zielgröße und Grenzen

Ein gemeinsamer Erfolg verlangt die richtige erste Regel
vor dem Weiterlernen und beide richtigen Regeln zum jeweiligen
Prüfzeitpunkt. Wir zählen auf jedem Start zweimal 18 Fälle,
je 18 pro Zuordnung. Beide Zuordnungen desselben Starts sind
verbunden. Wir berichten sie einzeln und zusammen. Bei h, r
und y zählen wir zusätzlich je neun Fälle der inneren Auswahl.

Der Hauptvergleich gilt den **unteren Rängen gegenüber dem
gleichmäßigen Faktor nach 96 neuen Übungen**. Für einen
praktischen Vorteil fordern wir mindestens 80 % gemeinsame
Erfolge von 864 Fällen, einen Abstand von mindestens zehn
Prozentpunkten und einen positiven Abstand auf mindestens 16
der 24 Starts. Wir berichten zusätzlich die Ergebnisse für die
unveränderte Lernrate und die Gegenproben sowie für die alte und
die neue Regel getrennt. Nach 192 neuen Übungen zählen wir
auch die vorher erfolgreichen Fälle, die inzwischen ausgefallen
sind, und die neu hinzugekommenen Erfolge. Ein Gewinn nach
96 Übungen belegt keine dauerhafte Stabilität.
