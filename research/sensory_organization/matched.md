# Frühe und späte Kontakte zum selben Ziel

In der [gemischten Zusatzregion](timing.md) kommt ein typischer
früher Impuls bei 591 µs an. Der lokale Kontakt benötigt weitere
600 µs. Damit kann er eine Nachbarzelle schon bei 1.191 µs
erreichen, also 120 µs vor dem späten direkten Signal bei 1.311 µs.
Wir prüfen, ob diese Wege nach dem Lernen besonders wirksam sind.

## Auswahl ohne motorisches Ziel

Eine getrennte, ungelernte Kopie sieht die zwölf Übungsbilder
mit stummem Kontrollbild. Die [Auswahl](matching.py) verwendet
nur lokale Verbindungen zu späten Empfängern. Eine frühe und eine
späte Quelle müssen dieselbe Zelle erreichen, dasselbe Vorzeichen
haben und auf gleich vielen Übungsbildern mindestens einmal aktiv
sein. Stumme Quellen sind ausgeschlossen. Das Anfangsgewicht ist
0,1. Die Ankunftszeit beschreibt die feste Dauer der Verbindung
von der Hemisphäre zur Quellzelle. Die tatsächliche Spikezeit
kann sich durch weitere Signale verschieben.

Die [Vorserie](matched.py) umfasst sechs Starts von 29082 bis 29087,
beide Zeitbelegungen, beide Lernreihenfolgen und vier verschiedene
motorische Zuordnungen. Daraus ergeben sich mit den Eingriffen und
Kontrollen [768 Läufe](results/matched.json.gz). Je Start und Zeitlage
finden sich 34 bis 57 geeignete Paare, im Mittel 45,8. Von 550 Paaren
sind 17 hemmend. Der Vergleich gilt überwiegend für erregende Kontakte.
Gleiche Aktivierungshäufigkeit garantiert keine Antwort auf dieselben
einzelnen Bilder.

## Die Gewichte driften auseinander

| Lokale Gewichte | Keine Sperre | Frühe Quellen gesperrt | Späte Quellen gesperrt | Durchschnittsgewicht früh / spät |
|---|---:|---:|---:|---:|
| Lernend | 27,95 % | 30,56 % | 27,95 % | 0,200 / 0,091 |
| Fest | 42,01 % | 41,84 % | 42,01 % | 0,100 / 0,100 |

Die Tabelle zeigt richtige Zuordnungswechsel nach beiden Übungen
auf neuen Darstellungen. Gesperrt wird hier nur beim Abruf. Bei
lernenden Kontakten sinkt die Zahl aktiver Zellen in den Zusatzregionen
durch die frühe Sperre gegenüber der späten im Mittel um 1,25.
Bei festen lokalen Gewichten beträgt der Rückgang 0,80 Zellen.

Die [Werte je Start](results/matched-estimates.json.gz) zeigen ein
Problem des Vergleichs. Nach dem Lernen haben die frühen Kontakte
mehr als das doppelte mittlere Gewicht ihrer Gegenkontakte.
Die stärkere Reaktion auf die Sperre kann deshalb auch an der
größeren entfernten Signalstärke liegen. Bei festen lokalen
Gewichten fällt der Unterschied im Verhalten klein aus.
Ein engerer Test soll gezielt die Gewichtsänderungen auf einem
bestimmten Weg zurücknehmen und die ursprüngliche Signalübertragung
bestehen lassen.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.matched "$p/matched.json.gz" --estimates "$p/matched-estimates.json.gz"
~~~
