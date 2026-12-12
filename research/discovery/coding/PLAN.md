# Vom vermuteten Zusammenhang zum ausführbaren Python-Modul

Der Versuch verlangt eine konkrete Handlung. Der Lerner soll selbst
eine Python-Funktion schreiben, ausführen, durch neue Beobachtungen
widerlegen, ändern und anschließend als Baustein wiederverwenden.
Jede Aufgabe liefert eine ganze Zahl zu einer nichtleeren Liste ganzer
Zahlen. Für die spätere Verwendung gilt als Schnittstelle
`solve(values)` mit `None` bei leerer Eingabe.

## Vorab festgelegt

* Eine getrennte Messumgebung kennt fünf Geräte. Zwei melden obere und
  untere Summen von Zeitfenstern mit festem rechten Rand. Zwei weitere
  melden obere und untere Summen beliebiger zusammenhängender Zeitfenster.
  Das letzte Gerät misst die Differenz der Extremwerte. Fenster
  enthalten mindestens einen Wert. Der Lernprozess sieht ausschließlich
  Eingaben und Messwerte und erhält keine Information über den
  auszuwählenden Lösungsweg. Gerätekennungen erreichen nur die Umgebung.
* Der Ausgangsbestand umfasst die im Labor gelernten Vergleichsfunktionen.
  Die Sprache bietet Variablen, Konstanten, Addition, Subtraktion,
  die gespeicherten Vergleiche, Schleifen mit Zustand, die Weitergabe von
  Zwischenergebnissen und das Verknüpfen früherer Programme. Sie enthält
  keinen Operator für Zeitfenster. Neue Bausteine werden aus dem
  synaptischen Speicher einer vorherigen Sitzung zurückgewonnen.
* Pro Aufgabe stehen höchstens 32 Beobachtungen von Folgen mit bis zu
  sechs Werten aus dem Bereich −3 bis 3 zur Verfügung. Die nächsten
  Eingaben sollen aus dem Vergleich ausführbarer Entwürfe hervorgehen.
  Die Motorzellen wählen zwischen sechs Versuchsmöglichkeiten. Eine
  Messung ist ein Zahlenwert. Die Ausführung eines Entwurfs liefert
  dessen Vorhersage. Es gibt keine Rückmeldung aus Lean oder aus dem
  späteren Testbestand.
* Ausführbarer Quelltext und alle Korrekturen gehören zum Ergebnis.
  Jeder geänderte Entwurf muss nach dem Schreiben tatsächlich laufen.
  Am Ende werden alle bisherigen Beobachtungen mit dem gespeicherten
  Modul erneut geprüft. Bei erschöpfter Sprache, Widerspruch oder
  fehlender Einigkeit über neue Tests bleibt das Ergebnis offen.
* Erst nach dem Einfrieren werden die Module durch einen unabhängigen
  Prozess auf allen Listen der Länge eins bis sieben über −2, 0, 3
  sowie auf 512 längeren, vorher ungesehenen Eingaben je Aufgabe
  getestet. Dazu kommen Grenzfälle einschließlich durchgehend negativer
  Werte und Bindungen. Der Startwert für die längeren Fälle entsteht
  aus den eingefrorenen Ergebnissen. Die Referenz betrachtet alle
  Fenster, unabhängig vom Programm des Lerners.
* Der Vergleich umfasst die Übernahme von Programmen nach einem
  Prozessneustart, den Entzug der neuen Bausteine und einen Versuch
  mit deaktivierter Plastizität. Die Messdaten, die ausführbaren Dateien
  und die unabhängigen Belege werden getrennt veröffentlicht.
