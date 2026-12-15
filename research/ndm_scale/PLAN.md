# LR-0086 · Vorabplan zur Masse eines integrierten Gewebes

Dies ist ein technischer Größenpilot zur NDM-0-Variante `static`.
Lokale Paarplastizität und beide Kontaktbudgets bleiben eingeschaltet.
Die Struktur ist innerhalb eines Laufs fest. Die quadratische
Kandidatentabelle für neue Kontakte und das langsame Register aus
`joint` werden nicht angelegt. Die Untersuchung isoliert kurze
Signalübertragung unter gemeinsamer sensorischer und motorischer Last.
Sie misst weder langfristiges Lernen noch die erreichbare Größe mit
allen Entwicklungsmechanismen.

## Stufen und Kontrollen

* Fünf Stufen mit genau 256, 1.024, 4.096, 16.384 und 65.536 Zellen,
  darin stets sieben Antriebe und sieben Aktionskopien. Reizumgebung,
  Wahl der letzten Motorentladung je 100 ms, stationäre Zellorte,
  Paarregel, Laufzeiten und Gewichtsgrenzen folgen NDM-0. Bei N = 256
  muss die erste Sekunde für Netz 85101 und Umwelt 8511 mit dem archivierten
  statischen Verlauf in LR-0085 übereinstimmen, einschließlich der
  zeitlich geordneten Spike-Prüfsumme. Dieser Start dient nur der Prüfung.
* Hauptpfad mit Eingangsgrad 64, festem Einheitswürfel und unveränderter
  Rezeptor- sowie Kopiezahl. Jeweils die Kreuzung der beiden Netze
  86101, 86102 und der beiden Belegungen 8611, 8612. Die Kontrolle
  `frozen` friert die Gewichte ein. Die nachfolgenden Eingriffe werden
  je Stufe gepaart mit dem ersten Start 86101 × 8611 untersucht.
* B = N − 14 innere Zellen. Für die B inneren Zielzellen feste
  Kontaktzahl 242 × 64 (`fixed`) oder fester Dichteanteil
  64 / (65.536 − 15) (`fraction`) bezogen auf B(B−1) mögliche
  gerichtete Kontakte. Auf ganze Kanten runden und den Rest gleichmäßig
  über die Zellen verteilen. Die Quellen sind Präfixe derselben Zufallswahl
  wie im Hauptpfad. Die 7 × 64 Eingänge der Motorik und 7 × 16 Zweige
  der Kopien bleiben separat erhalten. Bei kleinem B kann weniger als
  ein innerer Eingang je Ziel resultieren. Die Varianten mit identischer
  Topologie werden nur einmal ausgeführt.
* Bei festem Grad drei weitere Geometrien. `density` streckt alle
  Raumkoordinaten isotrop um (N/256)^(1/3). So bleibt die mittlere
  Zahl je Volumen konstant. Das räumliche Gewichtsprofil ist normiert,
  die physische Dämpfungslänge 5 bleibt fest. `low` und `high`
  verformen nur die y-Verteilung der zusätzlichen Zellen auf y² bzw.
  1−(1−y)². Drei externe weiche Felder (1−y)², 2y(1−y), y² werden
  als Massen, gerichtete Kontaktmassen und spikegewichtete Aktivität
  gemessen. Keine Zuordnung biologischer Funktionen. Eine Verschiebung
  ändert auch die dort geltenden Eigenschaften und ist kein isolierter
  Eingriff in die Zellzahl.
* Feste 16 × 16 RGB-Oberfläche mit denselben sieben Kacheln.
  Zusätzliche Zellen belegen weitere Tiefen an den normierten Rasterorten.
  `split` verteilt den gleichen Rezeptorstrom über alle räumlichen Kopien
  eines Orts. `repeat` wiederholt ihn ungeteilt und erhöht damit die
  Dosis. Zur Begrenzung gleichzeitiger Ereignisse höchstens 16 parallel
  gereizte Schichten in `repeat`, auch bei höheren Zellzahlen.
  Alle Arme protokollieren die tatsächlich angeregten Orte und den Strom.
  Die Kopiezweige der Motoren werden unabhängig von den Kacheln gezogen.

## Messung und Grenzfälle

Zuerst zehn aufeinanderfolgende Takte, entsprechend einer Sekunde
geschlossener Rückkopplung. Der Körper schaltet bei jeder Ausgabe im
nächsten Takt die jeweilige Kachel. Bei der Verarbeitung beginnt die
Aktionskopie 2 ms vor dem sensorischen Reiz. Erfasst werden je Takt
Milieu, Aktivität, Ankünfte, lokale Gewichtsänderungen und der gewählte
Ausgang. Die Trefferzahl der natürlichen Voraktivierung bei 1,5 ms
dient nur der Beschreibung. Vier von 16 Zielorten mit strengem Vorsprung
sind erforderlich. Auch bei verbreiterter Projektion gilt hierfür die
unveränderte ursprüngliche Ebene.

Anschließend auf derselben Simulation ohne weitere synaptische Änderungen
vierzehn gleiche optische Prüfreize je 100 ms. Keine neuen Aktionskopien,
keine weitere Bewegung. Sieben isolierte vollständige Kacheln und in
derselben Reihenfolge alle sieben mit je vier ausgelassenen Stellen.
Die Reize sind direkte Änderungen gegenüber Schwarz. Der Antrieb bleibt
aktiv. Die Auslese zählt innere Spikes genau 1 ms nach Anregung.
Primär sind Stille, verschiedene Antwortmengen und die Zahl richtig
zugeordneter Teilansichten unter sieben bei striktem maximalem
Jaccard-Wert und positiver Schnittmenge. Keine nachträgliche Auswahl
von Zeitfenstern. Die serielle Abfrage enthält Zustandsnachwirkungen.
Sie ist kein identischer Ersatz für die verzweigten Kopien aus LR-0085.

Hypothese ist ein sinkender Transfer bei wachsendem N und fester
sensorischer Belegung, wenn gleichzeitig der Anteil erreichbarer
Nachbarn sinkt. Eine Erholung durch stärkere Belegung bei höherer
Reizdosis genügt nicht zum Nachweis einer eigenständigen Wirkung der
Masse. Gleiche Sensor- und Zellzahlen, gleiche Graphen oder mehr
Spikes allein implizieren keine bessere Repräsentation.

## Ressourcen

Sequenziell zunehmende Größen, große Läufe einzeln und mit reduzierter
Prozesspriorität, höchstens drei CPU-Threads insgesamt. Pro nativem
Prozess 5.700.000 KiB Adressraum und 180 s reale Zeit. Bei knappen
Ressourcen zuerst Hauptpfad und Kontrollen bis zur größten machbaren
Stufe absichern. Abbrüche im Manifest behalten. Vor Ausdehnung auf
mehr Zellen den tatsächlichen Verbrauch der kleineren Stufe kontrollieren.
Prozess-RAM, CPU- und Wandzeit einschließlich Graphaufbau erfassen.
Rohdaten werden im Labor `DebianEntwicklung/NDM-scale-01` abgelegt.
Mindestens den ersten Hauptarm aller Größen deterministisch wiederholen.
Die vier Kombinationen teilen Netz- oder Umweltseed und geben keine
präzise Unsicherheitsschätzung. Die einzelnen Kontrollkontraste sind
Fallbeispiele. Aus diesem Versuch wird kein Größenexponent gefittet.
