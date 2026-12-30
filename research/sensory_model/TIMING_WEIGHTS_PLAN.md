# Welche Eigenschaft der Gewichte trägt den zeitlichen Vorteil?

Die [Vorserie](timing_pairs.md) zeigt einen früheren oder späteren
Auslösezeitpunkt nach zusätzlichen Reizen ohne Rückmeldung. In
diesem Versuch verändern wir **erst beim Abruf** die Verteilung
der gelernten Gewichte. Alle Varianten eines Starts sollen von
exakt denselben erlernten Gewichten und Impulsfolgen ausgehen.
Das verhindert, dass die Änderung des Lernens an einer Gruppe
auch den Erwerb in der anderen Gruppe verändert.

## Aufbau und Eingriffe

Die acht neuen Starts 31560 bis 31567 verwenden vier gleich
große Hemisphären mit je zwei Brücken pro Zelle, gemischten
Verbindungen und einem Gewicht von 0,10 an den hemmenden
Ausgängen. Nach 96 regulären Übungen folgen 96 Paare aus
je zehn Eingängen im Abstand von 180 µs. Beide Gruppen lernen.
Die Übungsfolgen und die beiden Bedeutungen sind dieselben
wie bei der [Prüfung der Reizzeiten](TIMING_PAIRS_PLAN.md).

Jede der 384 Zeitmesszellen hat acht Eingänge aus dem ersten
Sehfeld und acht aus den anderen Zeitmesszellen. Wir führen
auf getrennten Kopien die folgenden zehn Messungen durch.

| Messung | Gewicht am Eingang | Gewicht innen |
|---|---|---|
| Referenz | erlernt | erlernt |
| Eingang verschoben | je Ziel zyklisch verschoben | erlernt |
| Innen verschoben | erlernt | je Ziel zyklisch verschoben |
| Beide verschoben | je Ziel zyklisch verschoben | je Ziel zyklisch verschoben |
| Eingang gemittelt | Mittel je Ziel | erlernt |
| Innen gemittelt | erlernt | Mittel je Ziel |
| Beide gemittelt | Mittel je Ziel | Mittel je Ziel |
| Zwei Mittelwerte | Mittel über alle Eingänge | Mittel über alle inneren Kontakte |
| Eingang zurückgesetzt | Anfangswert 0,82 | erlernt |
| Innen zurückgesetzt | erlernt | Anfangswert 0,04 |

Für die zyklische Verschiebung verwenden wir je Zielzelle
und Kontaktgruppe einen Abstand von eins bis sieben. Er ergibt
sich aus eins plus dem Rest von Startnummer, dreifacher
Zellnummer und Gruppennummer zusammen bei Division durch
sieben. Die Zählung beginnt bei null. Eingänge haben die Nummer
null und innere Kontakte die Nummer eins. Nach links verschoben
bleiben die acht Gewichtswerte jeder Zelle exakt erhalten.
Das Mitteln bewahrt nur die jeweilige Summe bis zur Rundung.
Beim Zurücksetzen geht die während des Lernens hinzugekommene
Gewichtssumme der betreffenden Kontaktgruppe verloren.

## Beobachtungen

Die Testfolge enthält die ungestörte Referenz, 22 gleichzeitige
Störimpulse, zweimal elf Impulse sowie den Abbruch nach dem
zweiten Fragment. Die Hauptmessung umfasst 156 physische
Folgen je Start mit 22 gleichzeitigen Störimpulsen. Wir vergleichen
jede Bedingung paarweise mit der unveränderten Schaltung.
Gezählt werden rechtzeitige Auslösungen 50 µs nach dem dritten
Fragment, beidseitige Fallwechsel, Auslösung nach Abbruch,
vollständige Entscheidungsfälle und die Auswahl ungeübter Zeichen.

Die offene Frage ist, ob der Ort der erlernten Gewichte bereits
bei gleicher Gewichtssumme eine Rolle spielt. Tritt eine deutliche
Änderung erst nach dem Zurücksetzen ein, spricht das für einen
Einfluss der Gesamtstärke. Ändert sich der Zeitpunkt bereits
beim Verschieben, kommt es auf die Zuordnung zu den einzelnen
Eingängen an. Eine kleine Differenz der Gesamtzahl kann große
gegenläufige Änderungen einzelner Folgen verdecken. Wir berichten
deshalb auch beides getrennt. Dies ist ein explorativer Vergleich
einer festgelegten Verschiebung und einer Schaltung. Eine
Unempfindlichkeit gegenüber beliebigen Verteilungen folgt daraus
nicht.
