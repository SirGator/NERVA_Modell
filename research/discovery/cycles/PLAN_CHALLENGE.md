# Folgeversuch mit einzelnen selbst gewählten Fragen

Der Hauptversuch ist ausgewertet. Dort waren nach acht Reihen alle
30 aktiven Ausgaben richtig, nach einer Reihe war eine falsch.
Eine kurze passende Periode reicht also als Gewissheit nicht aus.
Die Rohdaten und Ausgaben des ersten Versuchs bleiben unverändert.

## Vor der Umsetzung festgelegt

* Die ursprünglichen 30 Maschinen dienen der Entwicklung. Als zweite
  Gruppe werden 30 verdeckte Maschinen mit demselben Generator aus
  der Commit-ID dieses Plans gezogen. Die Gruppen werden getrennt
  berichtet. Dopplungen sind möglich, insbesondere bei Periode eins.
* Der neue Lerner startet je Maschine mit leeren Gewichten und derselben
  Bibliothek. Er sieht genau wie bisher nur den Endstand. Alle zulässigen
  Perioden mit Antwort in jeder Phase bleiben gleichzeitig im Rennen.
* Gesucht wird eine kurze Eingabefolge, bei der die noch möglichen
  Programme erstmals verschiedene Endstände erwarten. Der gemeinsame
  Stand davor ist eine Vorhersage. Dafür braucht die Welt keine weiteren
  Sensorwerte zu liefern. Nur die betroffene Zeile erhält einen Lernreiz.
* Die Welt akzeptiert weiterhin ausschließlich Werte von 0 bis 5,
  höchstens zwölf Positionen und bis zu zwölf Messungen je Position.
  Wie im Hauptversuch wird der leere Anfangsstand einmal abgefragt
  und getrennt von den maximal 144 nichtleeren Messungen gezählt.
* Bei fehlender trennender Frage im Messbereich darf das System
  die eigenen Vorhersagen im vollen Bereich vergleichen. Erst bei
  Einigkeit für **alle** endlichen Eingaben von 0 bis 15 wird ein
  Repräsentant der kleinsten Periode ausgegeben. Ungewissheit,
  Widerspruch und erschöpfte Zeilen führen zur Enthaltung.
  Die Welt erhält dabei keine erweiterte Anfrage.
* Als Vergleich dient das bisherige aktive Verfahren nach 12, 24,
  48, 96 und 144 Messungen. Auf den alten Maschinen werden die schon
  vorliegenden Daten benutzt. Die neue Gruppe erhält eigene Durchläufe.
  Die Kürze einer Anfrage und die Zahl der abgefragten Endstände sind
  verschiedene Größen. Wir berichten beide sowie die Sucharbeit.
* Wie bisher werden alle Ausgaben vor der externen Prüfung gespeichert.
  Primärmaß ist die Äquivalenz auf allen endlichen Eingabefolgen.
  Weitere Maße sind die Zahl der tatsächlich benötigten Messungen,
  die Zahl bei gleichem Messbudget schon gelöster Aufgaben, die exakte
  Wortgleichheit, Fehlentscheidungen und Enthaltungen. Zur Diagnose
  werden auch vorläufige Programme, deren Widerlegungen durch neue
  Beobachtungen und die verbleibenden Möglichkeiten protokolliert.
  Es gibt keine Rückmeldung aus der Bewertung oder aus Lean.
