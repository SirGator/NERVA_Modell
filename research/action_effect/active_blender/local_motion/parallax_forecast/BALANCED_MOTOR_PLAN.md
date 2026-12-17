# Getrennte erregende und hemmende Prognosewege zur Motorwahl

Die vorherige motorische Bereitschaft reagierte in den physisch gemessenen
Endpunkten auf beide unterschiedlich starken Prognosen zur gleichen Zeit.
Dieser Versuch prüft, ob lokal eintreffende Erregung und gegnerische Hemmung
den stärker gestützten Motorport innerhalb desselben Ausgabefensters
unterscheiden können. Die bereits verwendeten Kameraaufnahmen dienen einer
explorativen Wiedergabe. Die Parameter entsprechen dem vorher in der
lokalen Aktivitätsauswertung verwendeten Größenbereich.

Jede frühe Prognosezelle besitzt einen gleich weit vom Motorziel
entfernten hemmenden Spiegel. Die erregende Ankunft am eigenen Motorziel
und die hemmende Ankunft an jedem anderen Motorziel liegen beide 200 µs
nach dem Prognosespike. Im balancierten Arm haben beide Kontaktgewichte
Betrag 0,125 vor der entfernungsabhängigen Dämpfung. Bei derselben
Prognosezelle ist die Dämpfung für beide Beiträge gleich. Die Schwelle
0,18 verlangt einen Überschuss der tatsächlich eintreffenden Ladung.
Keiner der beiden
Ports erhält eine Priorität aufgrund von Tastennamen, Kameraposition oder
einem gewünschten Ergebnis. Gegenläufige Eingänge derselben Stärke
können vollständig still bleiben. Die späten Wege bleiben synchron und
die bisherige Grenze von 50 µs für eine eindeutige Wahl bleibt erhalten.

`motor_readout: "or"` reserviert exakt dieselben neuen Spiegelzellen und
Kontaktidentitäten. Es verwendet die vorherige feste Erregung 1,25 mit
Schwelle 1 und deaktiviert die neu hinzugefügten hemmenden Ankünfte.
`motor_readout: "balanced"` aktiviert den beschriebenen Vergleich.
Die Bedingungen unterscheiden sich daher auch in Erregungsstärke und
Schwelle. Die ursprüngliche Ausführung ohne neue Option bleibt verfügbar.
Die Vorhersageunterbrechung trennt beide Sendepfade aus den Prognosezellen.
Alle Testprognosen laufen gemeinsam in einer gefrorenen Kopie. Nur die
wirklich quittierte Aktion wird als eigene Erfahrung verarbeitet.

Im synthetischen Test sollen beide Ports bei gleichem `A/B` nutzbare, aber
ungleich zahlreiche Vorhersagen erwerben. Die gemeinsame Vorbereitung muss
gleichzeitig erfolgen. Der balancierte Arm soll bei vertauschter Zuordnung
seine motorische Wahl umkehren. Die anatomisch passende OR-Kontrolle soll
bei beiden vorhandenen Prognosen warten. Gleich große Prognosen,
eingefrorener Erwerb und ein Kontaktabbruch sollen im balancierten Arm
jeweils beide späten Antworten ohne eindeutige Wahl ergeben. Die früh
vorhergesagten Spikes bleiben bei der Kontaktunterbrechung erhalten.

Die externe Wiedergabe berichtet jede vorher festgelegte Endpunktprobe,
die tatsächlich empfangenen erregenden und hemmenden Ankünfte, die frühen
und späten Antwortzeiten, die getroffene Wahl und bestätigte Wiederholung.
Das Differenzmaß der Prognosezählungen bleibt eine Messgröße ohne Einfluss
auf die Entscheidungen im Host. Die ausbleibende oder vertauschte Wahl
bleibt als Ergebnis im vollständigen Nenner.
