# Wodurch endet der erste Wachstumsschub?

Im auftragsfreien Debian-Lauf mit Start 33024 entstanden an den
ersten vier Entwicklungsterminen jeweils 256 neue Eingänge. Alle
256 Kernzellen erhielten genau einen pro Termin. Bei 400 ms blieb
ihr gemessener Strukturbedarf unter der Schwelle 0,5. Bis 10 s kam
kein weiterer Kontakt hinzu.

## Vorhersagen für frische Netze

Aus der Regel mit Anfangsbedarf 2,5 und Verbrauch 0,5 pro Zugang folgt
die Hypothese, dass die frühe Welle überwiegend aus Anfangsbedarf
und Eingangsaktivität stammt. Das schließt eine besondere Bedeutung
einzelner neu gebildeter Verbindungen nicht aus.

* Bei den acht neuen Starts 33025–33032 viermal je 256 Zugänge
  bis 400 ms und danach keine bis 2 s erwarten, wenn echte neue
  Bilder aus dem ersten Anwendungswechsel eingespielt werden.
* Dasselbe bei ausbleibender physischer Aktionskopie und mit der
  vorhandenen neuromodulierten Dreifaktorregel erwarten. Vollständige
  Stille der Sensorik und fehlende Rückmeldung sollen die Welle
  abschwächen, weil dann aktive Partner fehlen können.
* Jeweils dieselben 40 Bilder und Rückmeldungen der ersten
  Anwendungsphase verwenden. Die Spur liefert die tatsächlich
  ausgeführten Aktionen der Entwicklungslinie. Die Kontrollnetze
  steuern keinen Gast. In der Dunkelkontrolle die 40 Bilder durch
  einen schwarzen Eingangsreiz ersetzen, keine Tasten rückmelden.
* Paar-STDP mit dem ursprünglichen Aufbau aus vier Teilen mit je
  vier Zellgruppen vergleichen mit fester Topologie, vier Schichten
  je Teil, gemischtem Gewebe und vier Teilen ohne initiale Brücken.
  Gleiche Zahlen an Kontakten sowie dieselben Zufallsstarts prüfen.
  Andere Verdrahtung kann die Eingangsstatistik verändern.
* Pro Netz die vier ersten Zugänge pro Ziel, spätere Zugänge, Abbau,
  Strukturbedarf, Brücken unter den Zugängen und Motorantworten
  auswerten. Motorunterschiede mit einem paarweisen Vergleich gleicher
  Bilder beschreiben. Fehlende Unterschiede der Kontaktzahl schließen
  Unterschiede der Gewichte und Partner nicht aus.

Die Versuche zur frühen Entwicklung beginnen jeweils im frisch
initialisierten Modell. Eingriffe am späteren Zustand des beobachteten
Netzes erfordern separate Kopien seines gespeicherten Zustands.

## Folgeversuch mit später einsetzenden Bildern

Die erste Serie ergab bei vier der 48 aktiven Netze mit Wachstum
einen verspäteten Kontakt, nach zwei Sekunden aber stets 1.024 Zugänge.
Die [Bedarfsbilanz](https://github.com/SirGator/NERVA_Math/blob/b42ffaa/research/validation/SensoryGrowth.md)
erlaubt einen fünften Zugang pro Zelle, sobald die aufgelaufene
wirksame Korrektur vor dessen Abbuchung positiv ist und eine Quelle
bereitsteht. Bei schwarzem Bild und ohne Aktionskopie stieg der Bedarf
in der ersten Serie in zwei Sekunden von 2,5 auf rund 2,7.

Für die Startwerte 33033–33040 jeweils die ersten 40 Bilder der
Mousepad-Phase einspielen. Bei allen drei Varianten Paar-STDP,
vier Hemisphären mit je vier Zellgruppen, keine Rückmeldung. Nur
die vorangestellte Dunkelzeit variieren (0, 1, 2 s). Auswerten nach
gleicher Bildexposition. Vorhersage je Startwert

1. Keine Zugänge vor dem ersten Bild.
2. Nach zwei Sekunden Dunkelzeit mehr Zellen mit mindestens fünf neuen
   Kontakten als bei sofortigem Bildbeginn.
3. Der Anteil bei einer Sekunde liegt zwischen den beiden anderen.
4. Bei jedem fünften Zugang ist die aus dem Restbedarf rekonstruierte
   wirksame Gesamtkorrektur positiv.

Dieser Versuch variiert zugleich das Netzalter beim ersten Bild.
Auch die Folge der Poisson-Ziehungen kann sich verschieben. Ein
eigenständiger Effekt der Bedarfsvariable allein wäre separat zu testen.
