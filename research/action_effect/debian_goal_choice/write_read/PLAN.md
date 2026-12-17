# LR-0090-I · Diagnose getrennter Lern- und Prüfphasen

Hypothese nach dem [späten Umkehrversuch](../depression_late/README.md).
Die bereits erworbene sensorische Vorhersage kann vor Ankunft der echten
Motoraktivität einen Planmotor-Spike auslösen. Derselbe Spike kann im
Paarlernen bestehende Verbindungen verstärken. Wir prüfen, ob das
Umlernen gelingt, wenn die sensorische Vorhersage während des Erwerbs
allein keine Planmotor-Entladung auslösen kann.

## Bedingungen vor der Messung

Dies ist ein experimenteller, von außen geschalteter Wechsel zwischen
Lernen und Prüfen im gesamten Planmotorfeld. Er ist keine autonome
Lernregel für einen frei handelnden Organismus. Die lokale
[Zusatzabschwächung](../depression/PLAN.md) um 0,022 bleibt unverändert.
Die Fälle verwenden die zwölf Netzstarts, 48 ursprünglichen Blöcke,
48 umgekehrten Blöcke und 24 Blöcke zurück in der ursprünglichen
Zuordnung aus der späten Umkehr. Jeweils dieselbe Gasthistorie mit
stets ursprünglicher Zuordnung liefert die durchlaufende Kontrolle.
Die Effekte stammen aus den früheren physischen Aufnahmen. Der
Wechsel selbst ist eine experimentelle Neuzuordnung im Replay.

| Erwerb | Schwelle aller 16 Planmotoren | Gewicht der 16 verzögerten Motorleitungen | Plastizität |
| --- | ---: | ---: | --- |
| Referenz | 1,0 | 1,15 | STDP und Abschwächung |
| Stärkerer Motorweg | 1,0 | 1,8 | STDP und Abschwächung |
| Phasentrennung | 1,6 | 1,8 | STDP und Abschwächung |
| Eingefroren | 1,6 | 1,8 | beides aus |

Alle Prüfungen laufen auf verworfenen Kopien mit Schwelle 1,0 und
Motorleitung 1,15 bei abgeschaltetem Lernen. Der native Aufruf
erhält keine Sollwahl, Phasenbewertung oder Belohnung. Es wird
kein neues Ausleseverfahren eingeführt.

Pro bestätigtem Tasteneffekt erwarten wir genau zwei Merkmalsimpulse.
Beide Kontakte zusammen tragen vor Leitungsdämpfung höchstens
2 × 0,75. Aus einem hinreichend abgeklungenen Vorgängerzustand
mit Rest kleiner 0,1 reicht dies nicht für Schwelle 1,6. Der
Motorweg mit Gewicht 1,8 bleibt auch für eine Strecke von
√3 × 0,25 bei Dämpfungslänge 5 über 1,6. Die Messung muss
prüfen, ob diese funktionale Trennung tatsächlich gelang.
Wir zählen die Planmotor-Spikes vor 31.500 µs, zur Zeit der
verzögerten motorischen Ankunft und danach. Bei Phasentrennung
und eingefroren darf es in keiner Erwerbsepisode eine vorzeitige
oder spätere Entladung geben. Genau die durch positive Zustellung
belegten Planmotoren müssen am Ankunftszeitpunkt je einmal feuern.
Beim Warten muss die gesamte Plangruppe stumm sein. Die Referenz
muss sämtliche ursprünglichen Prüf- und Erwerbsspuren reproduzieren.

## Entscheidung

Der Erfolg verlangt ein exklusives Quorum der gewünschten Gruppe
bei beiden Zielen und stilles Warten. Nach Block 48 müssen alle
zwölf Netze mit Phasentrennung die Zuordnung beherrschen. Mindestens
neun derselben zwölf müssen gemeinsam die ursprüngliche Zuordnung
bei Block 48, die Umkehr bei Block 96 und die Wiederherstellung
bei Block 120 erfüllen. Der gemeinsame Gewinn muss mindestens drei
Netzstarts gegenüber der Referenz und mindestens drei gegenüber der
alleinigen Leitungsverstärkung betragen. Mindestens neun Netze mit
Phasentrennung müssen in der chronologischen Kontrolle alle drei
Prüfungen bestehen. Alle Warteproben bleiben still. Eingefrorene
Netze dürfen kein vollständiges Zielpaar erwerben. Die oben genannten
Aktivitätsbedingungen gehören zur Entscheidung. Einzelne erfolgreiche
Teilphasen und Doppelquoren berichten wir getrennt.
