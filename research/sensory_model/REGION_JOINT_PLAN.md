# Vier Mechanismen im selben regulären Sehmodell

Vorabplan für eine ergänzende Übertragungsprobe in `nerva_vm::model::Model`.
Die drei gesonderten Lernaufgaben zu [Vorhersage](CEREBELLUM_TEST_PLAN.md),
[Handlungsauswahl](BASAL_TEST_PLAN.md) und [Kontext](CONTEXT_TEST_PLAN.md)
prüfen Funktionen. Hier messen wir, was ein kleiner Eingriff je Funktion
im selben ungeführten Modell tatsächlich ändert. Eine einzelne
Projektion steht für einen Teil der Hypothese. Sie ist kein Organ.

## Netz und Eingriffe

24 neue Starts 32600–32623, pro Start alle 16 Kombinationen und eine
unveränderte Referenz der Kerngewichte. Ein weiterer Startwert außerhalb
der Reihe dient dem technischen Test. Regulärer kortikaler Kern mit
256 Zellen, vier gemischten Teilen, einer Brücke je Quelle,
16 × 16 deterministischen Pixeln bis 200 Hz, A/D-Tastatur,
Rückmeldungen und den zwei vorhandenen Zellen für motorische Konkurrenz.
Feste Kontaktzahl, Paarlernen ohne Umbau und Homöostase.

| Bit | Mechanismus | Kontrolle 0 | Eingriff 1 |
|---|---|---|---|
| 1 | Handlungskopie als Eingang der Kleinhirnhypothese | Gewicht 0 | Gewicht 1,5 |
| 2 | Auswahl wie bei der Basalganglienhypothese | Hemmung der Gegenbewegung 0 | Hemmung 2 |
| 4 | Weiterleitung von Teil 1 nach 2 | 32 starke Brücken | 64 starke Brücken |
| 8 | Lokale Wiedererregung und Hemmung in Teil 2 | 32 starke lokale Wege | 64 starke lokale Wege |

Bei den beiden letzten Faktoren werden bei jeder Quelle die erste
lokale Verbindung und die Brücke mit den Gewichten 0,85 und 0,18
belegt. Die stärkere Verbindung liegt in der Kontrolle abwechselnd
lokal oder auf der Brücke. Unter dem Eingriff ist sie in Teil 1 immer
die Brücke, in Teil 2 immer lokal. Anzahl und Summe der beiden Gewichte
bleiben je Quelle gleich. Alle Verbindungen behalten ihre ursprüngliche
Verzögerung und Polarität. Teil 2 erhält zusätzlich eigene Bildeingänge.
Die Referenz nutzt die ursprünglichen Kerngewichte, Kopiestärke 0,9
und Gegenhemmung 0 bei gleicher Zahl von Zellen und Kontakten.
Diese zusätzliche Referenz dient der Beschreibung.

## Erfahrung und Messung

Jedes Netz sieht acht Folgen mit einem hellen Rechteck links oder
rechts für 50 ms, 16 ms Dunkelheit, demselben mittleren Streifen für
50 ms und 100 ms Dunkelheit. Reihenfolge L R R L R L L R.
Die beim Rechteck gewählte Taste wird als ausgeführt an das Netz
zurückgemeldet. Es gibt weder Zielvorgaben noch Belohnung.
Prüfungen nach dieser Erfahrung auf eingefrorenen Kopien mit
16 und 80 ms Abstand. Das Rechteck wird zusätzlich um eine Zeile
nach oben und unten versetzt. Der mittlere Streifen überlappt
keinen Hinweisreiz. Für ihn müssen die tatsächlichen visuellen
Eingangsimpulse nach links und rechts übereinstimmen.

* Primär je Start und Faktor den Unterschied zwischen 1 und 0 über
  die acht gepaarten Belegungen der übrigen Faktoren mitteln.
  Für die Handlungskopie und die Weiterleitung messen wir nach
  16 ms, für lokale Schleifen nach 80 ms die Unterscheidbarkeit
  in Teil 2. Dazu die Impulszahlen jeder Zelle in den ersten 20 ms
  des mittleren Bildes bei unveränderter Hinweislage als zwei
  Vorlagen verwenden. Beide verschobenen Hinweise einer Lage
  müssen jeweils näher an der eigenen Vorlage liegen. Quadratische
  Distanz, Gleichstand als Fehlschlag. Diese Auswertung erhält
  keinen Rückkanal zum Modell.
* Bei der Gegenhemmung zählen wir, wie häufig beim sichtbaren
  Hinweis nur eine der beiden Motorzellen feuert. Doppelaktivität,
  vollständige Stille und die tatsächliche Wahl getrennt zeigen.
  Mehr Aktivität auf nur einem Kanal kann einseitige Bevorzugung
  bedeuten. Als Gegenprobe prüfen, ob die Motorwahl beim gemeinsamen
  Folgebild für die zwei Ausgangslagen verschieden, eindeutig und
  über vertikale Verschiebungen stabil ist. Beide Zuordnungen sind
  zulässig. Keine davon wurde als richtig trainiert.
* Alle Werte einschließlich Nullergebnisse ausgeben. Über 24 Starts
  gepaarte Unterschiede und beschreibende 95-%-Perzentilintervalle
  mit 100.000 Ziehungen. Keine Auswahl des besten unter 16 Armen
  als Leistungsnachweis. Ein sensorischer Unterschied, eine
  nachträgliche Auslese und eine gelernte Handlung sind verschiedene
  Befunde. Keine Änderung der Standardkonfiguration aus dieser
  Kurzprobe.
