# Welche Kernzellen können einander strukturell erreichen?

Ergänzende Analyse nach Veröffentlichung der [288 VGA-Sitzungen](visual_growth.md).
Bekannt sind die Zahl, die Entfernungen und die Herkunft der Kontakte.
Wir prüfen jetzt die Erreichbarkeit vor der ersten und nach der letzten
der 40 Beobachtungen, ohne einen neuen Gast zu starten. Die Auswahl der
Maße erfolgt vor ihrer Auswertung. Die Analyse ist explorativ.

* Verwende alle zwölf Konfigurationen und alle 24 Starts. Prüfe wie im
  ursprünglichen Audit die Rekonstruktion aus Wachstum und Abbau.
  Zähle für den gerichteten Kerngraphen alle erreichbaren geordneten
  Paare verschiedener Zellen unter den 65.280 möglichen. Primäres Maß
  ist deren Anteil, auch wenn der Graph zerfällt. Gib ergänzend die
  Größe der größten stark zusammenhängenden Komponente, fehlende
  Eingänge und Ausgänge, Wege bis vier Kontakte und die Reichweite
  zwischen verschiedenen Teilen an. Wiederhole die Endmessung ohne
  Kontakte mit Gewicht null. Zähle jedes Zellpaar nur einmal.
* Prüfe die Formeln für den ursprünglichen Brückenring direkt am
  Graphen. Zähle nach zwei Sekunden Quellen, die noch genau vier
  Kontakte mit den vorgesehenen Zielteilen haben. Trenne gleiche
  Zahl von gleicher Verdrahtung. Prüfe bei vier Teilen auch, wie
  viele Kontakte zu einem anderen als dem eigenen oder dem nächsten
  Teil führen. Erwarte bei festgehaltener Topologie unveränderte
  strukturelle Erreichbarkeit.
* Vergleiche je Start das aktive Wachstum einschließlich Abbau mit
  den zwei vorhandenen topologisch festen Kontrollen. Prüfe getrennt
  vier gegen einen gemischten Teil, vier Schichten bzw. vier Gruppen
  gegen vier gemischte Teile sowie 16 gegen vier Teile. Berichte
  Mediane und die Richtung der Differenzen pro Start. Alle weiteren
  Vergleiche und nachträglichen Erklärungen kennzeichnen.
* Die Nullhypothese vollständiger Unabhängigkeit der Teile ist schon
  bei einer einzigen Brücke strukturell angreifbar. Umgekehrt beweist
  ein Pfad keinen wirksamen Informationsfluss. Angaben beziehen sich
  auf Kernkontakte unabhängig von Polarität und Schwelle. Externe
  Bildwege, Aktionskopien, Motorik und räumliche Modulation bleiben
  außerhalb dieses Graphen. Keine Folgerung auf die Trefferquote ohne
  Intervention und unabhängige Verhaltensprüfung.
