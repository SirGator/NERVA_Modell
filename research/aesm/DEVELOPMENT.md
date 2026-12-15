# LR-0077 · Getrennte explorative Zusatzserie zu V und P

Vor Auswertung des Hauptversuchs werden 128 Ausgangszellen, gemischte
Kontakte und acht weitere Konfigurationen für Netzstarts 2001–2006
und Quellen 171–173 festgelegt. Alle nutzen STDP, Kontakt- und
Laufzeitänderung. Bei Nachschub 20 werden vier Kombinationen geprüft,
jeweils mit und ohne Ortsänderung und mit und ohne Zellwachstum.

Die Kombination beider Optionen wird zusätzlich mit Nachschub 21 oder
29 pro Zelle sowie mit 20 und je einer gemeinsamen räumlichen Quelle
links oder rechts geprüft. Das Quellzentrum ist (0,5 bzw. 1,5, 1, 1),
Radius 1,2. Der Quellvorrat hat eine Obergrenze von 256 und startet
leer. Der Zufluss ist 128 je Fenster, die maximale Weitergabe 8 pro
Zelle. Damit entspricht der nominelle zusätzliche Zufluss anfangs
einer Einheit je Ausgangszelle. Tatsächlich transferierte Beträge,
Sättigung und spätere Geburten können die Budgets auseinanderlaufen
lassen. Die lokale Versorgung und die gemeinsame Quelle werden getrennt
bilanziert.

Die Ortsänderung hat höchstens 0,01 Schrittweite nach drei Bestätigungen
im 3500-µs-Fenster. Wachstum nutzt vier Ankünfte und vier Bestätigungen,
höchstens eine Geburt pro Gründer, Ortsabstand 0,05, Laufzeit 1 ms und
Gewicht 0,4. Eine stille Tochterzelle kann nach 32 Fenstern ausscheiden.
Die externen Eingänge und der zusätzliche Lernpuls wirken weiter auf
dieselben Ausgangszellen. Die Identitätsprüfung bleibt auf die Gründer
beschränkt. Aktivität später geborener Zellen wird eigens protokolliert.
Ein Zugewinn an Masse oder Bewegung allein gilt nicht als Lernfortschritt.
