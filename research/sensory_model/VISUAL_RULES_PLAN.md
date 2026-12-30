# Welche Erfahrung wird noch in der Bildpause in Gewichte übernommen?

Im [ersten Versuch am regulären Sehmodell](visual_placement.md)
war für beide Profile die Paarregel vorgegeben. Im regulären
[Modellaufbau](../../Modell/src/model.rs) hängt die automatische
Auswahl der Lernregel von der Architektur und der Neuromodulation
ab. Wir untersuchen die Wahl der Regel und die Folgen dieser Wahl
am selben Bildmaterial.

Im Probelauf 31610 änderte das hippocampale Profil mit
automatischer Regel ohne Neuromodulation kein Gewicht.
An 747 Kontakten waren nach der Bildfolge trotzdem
Lernspuren gespeichert. Mit Neuromodulation änderten sich in
einer zusätzlichen halben Sekunde Dunkelheit im hippocampalen
Profil 130 und im kortikalen 235 Gewichte. Nach Entfernen
der Spuren änderte sich in dieser Zeit in beiden Profilen
kein Gewicht. Die vier ungeübten Bilder der Ansicht `joint`
zeigten in diesem Probelauf keinen Unterschied zwischen
den beiden Varianten der Pause.

## Vorab festgelegter Vergleich

Wir verwenden die 24 neuen Starts 31650 bis 31673, beide
Architekturprofile und die [gleiche Bildaufbereitung und
Übungsfolge](VISUAL_PLACEMENT_PLAN.md). Für jeden Start und
jedes Profil prüfen wir je mit und ohne Neuromodulation

* die automatische Auswahl des regulären Modells,
* ausdrücklich die Paarregel `PairStdp`,
* ausdrücklich die Dreifaktorregel `ThreeFactor`.

Bei der Paarregel können zeitlich benachbarte Impulse an
Quelle und Ziel das Gewicht direkt ändern. Bei der zweiten
Regel hinterlässt die Paarung eine vorzeichenbehaftete
Spur am Kontakt. Ob sich das Gewicht ändert, hängt vom
lokalen Lernsignal der Zielzelle ab. Diese Signale können aus
der Aktivität der vorhandenen Zellen entstehen. Der Versuch
liefert keine externe Bewertung, Zielbewegung oder Belohnung.
Wir messen den vollständigen Verlauf der 48 Bildfenster und
zweier schwarzer Fenster von je 50 ms.

Danach machen wir zwei Kopien desselben Zustands. Beide
werden kurz ohne Zeitfortschritt eingefroren und anschließend
mit der vorherigen Lernregel fortgesetzt. Bei einer Kopie
setzen wir die vorzeichenbehafteten Spuren mit der vorhandenen
Diagnosefunktion auf null. Die Gewichte und alle anderen
Zustände bleiben bei diesem Eingriff erhalten. Es folgen
zehn weitere schwarze Fenster mit aktivem Lernen. Anschließend
prüfen wir auf getrennten eingefrorenen Kopien alle 48 Bilder
und eine schwarze Kontrolle. Wir beobachten die einzelnen
Gewichte, Kern- und Motorimpulse sowie die ausgewählten Tasten.
Ein einzelner Kontakt kann sich im selben Fenster mehrfach
ändern. Wir unterscheiden die Anzahl der einzelnen Änderungen
von der Anzahl der Kontakte mit anderem Endgewicht.

## Kriterien

1. Die automatische Auswahl muss für alle Starts mit genau
   der vorgegebenen Regel übereinstimmen, die sich aus dem
   Modellaufbau ergibt. Nur das kortikale Profil ohne
   Neuromodulation sollte die Paarregel wählen. Wir vergleichen
   Impulsfolgen, Tasten, Spuren, Lernsignale und Gewichte.
2. Ohne Neuromodulation erwarten wir bei der Dreifaktorregel
   auf allen Starts in beiden Profilen nach 100 ms Pause
   mindestens eine gespeicherte Spur und keine Veränderung
   der Anfangsgewichte. Wir prüfen, ob die Paarregel unter
   denselben Bedingungen Gewichte verändert.
3. Mit Neuromodulation erwarten wir bei der Dreifaktorregel
   in der zusätzlichen halben Sekunde bei jedem Profil auf
   mindestens 20 der 24 Starts mindestens 50 geänderte
   Endgewichte auf der unveränderten Kopie. Nach Entfernen
   der Spuren erwarten wir auf sämtlichen Starts null.
   Für diese Zuordnung zur Nachwirkung verlangen wir außerdem
   in den zehn Fenstern keine Sensor-, Kern- oder Motorimpulse,
   gleiche lokale Lernsignale in den beiden Kopien und
   Gewichtsänderungen nur an zuvor markierten Kontakten.
4. Bei der Paarregel erwarten wir für die zusätzliche halbe
   Sekunde auf beiden Kopien keine geänderten Endgewichte.

Die nachfolgende Bildprüfung hat keine vorgegebene Rangfolge.
Wir prüfen ausdrücklich auch, ob verschiedene Gewichte für
sämtliche gezeigten Bilder gleiches Verhalten ergeben können.
Die beiden Arten, dieselbe Regel auszuwählen, liefern eine
technische Kontrolle. Sie verdoppeln die Zahl unabhängiger
Starts nicht.
