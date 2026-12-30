# Vorabplan für frühe und späte Bewegungskopien

**Frage.** Können getrennte Gruppen rechtzeitig eine Handlung mit ihrer
Folge verknüpfen, wenn die Bewegungskopie beim Abruf früher oder später
eintrifft als im Training? Vergleiche die zeitliche Organisation der
128 Zwischenzellen des [Lampenversuchs](../sensory_organization/effects.md).
Der Versuch verwendet NERVA ohne Gast und untersucht ein einzelnes
kleinhirnähnliches Motiv.

## Eingriff

Die vorhandene gebündelte Schaltung bleibt erhalten. Variiere nur die
Verzögerung auf den sechs Kontakten von Bewegungskopien zu jeder
Zwischenzelle. Einheiten sind Mikrosekunden.

| Arm | Verzögerung je Zwischenzelle |
|---|---|
| Getrennt | Pro Bewegung 32 Zellen mit sechs schnellen Kontakten zu 100 und 32 mit sechs langsamen zu 700 |
| Gemischt | Jede Zelle mit drei Kontakten zu 100 und drei zu 700 |
| Mitte | Sechs Kontakte zu 400, bisherige Referenz |
| Früh | Sechs Kontakte zu 100 |
| Spät | Sechs Kontakte zu 700 |

Getrennt und gemischt haben beide 384 schnelle und 384 langsame
Kontakte. Die Belegung von Quellen und Zielen, jede Kontaktstärke,
alle übrigen Laufzeiten und die Zahl von 948 Zellen und 18.480
Kontakten bleiben gleich. Die ersten Bewegungen, Bilder und
Rückmeldungen müssen pro Paar übereinstimmen. Ziel ist eine
Zuordnung ohne implizite Information über die richtige Lampe.

## Durchführung

24 frische Starts 32300 bis 32323, zwei Motorbelegungen und zwei
Welten mit entgegengesetzten Wirkungen. Pro Lauf 36 Übungen der
Bewegung und 48 Erfahrungen mit den Lampen nach dem
[bisherigen Protokoll](../sensory_organization/forecast_confirmation.py).
Beim Üben beträgt die separate Verzögerung vom Auslöser bis zur
Bewegungskopie 400. Prüfe auf eingefrorenen Kopien mit 100, 400,
700 und zur Negativkontrolle 10.400. Dies betrifft eine andere
Kante als der Eingriff. Keine weitere Lampenrückmeldung in den
gewerteten Prüfungen. Die Vorhersage muss bis 3.300 vorliegen.

## Auswertung

Primär vergleiche **getrennt minus gemischt** auf neuen Darstellungen.
Bilde je Start den Anteil vollständiger Ansichten über beide
Motorbelegungen, drei Ansichten und die beiden verschobenen
Abrufzeiten 100 und 700. Vollständig bedeutet bei allen vier
Kombinationen aus Handlungsbild und Kontext die richtige Bewegung
und die korrekte Vorhersage in beiden Welten. Eine richtige Vorhersage
verlangt mindestens vier Zellen der richtigen Lampengruppe und
mindestens zwei Stimmen Vorsprung. Auch stumme Fälle bleiben im Nenner.

Berichte den mittleren gepaarten Unterschied, Gewinne, Gleichstände,
Verluste und das zweiseitige 95-%-Perzentilintervall über 100.000
gemeinsam neu gezogene Stichproben der 24 Starts. Eine Untergrenze
über null stützt die gerichtete Hypothese. Bei überall gleichen
Werten ist das Intervall uninformativ. Die übrigen Vergleiche dienen
der Einordnung. Zeige zusätzlich Treffer pro Bildpaar, Bewegung allein,
vollständige Ansichten bei jeder Verzögerung, geübte Bilder,
Antworten bei unvollständiger Eingabe sowie die drei einheitlichen
Kontrollen. Ein Gewinn gegenüber Mischung allein belegt keinen
Vorteil gegenüber der bisherigen Referenz. Die Antwort muss auch
von der eigenen Handlung abhängen. Keine Änderung des regulären
Desktop-Modells aus diesem Versuch allein.
