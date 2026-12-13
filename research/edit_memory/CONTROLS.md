# Welchen Anteil haben Encoder, Merkmale und Lernregel?

Zusatzdiagnose nach Kenntnis der deutschen Hauptmessung. Ohne
diese Kontrolle bliebe offen, ob die Verbesserung gegenüber der
Ähnlichkeitsschwelle allein aus zusätzlichen Merkmalen stammt.
Wir verwenden erneut alle 9 551 beantwortbaren Adressen und die
ursprüngliche Aufteilung. Dies ist kein unberührter Sprachtest.

* Die erste Kontrolle behält alle 34 Eingänge und die einmal
  bestimmte Kandidatenadresse bei. Anstelle der schrittweisen
  Korrektur lösen wir eine lineare Regression mit quadratischer
  Regularisierung (Ridge) auf genau denselben Lernbeispielen.
  Die Eingänge werden durch 256 geteilt. Zielwerte sind +1 und −1,
  die erste Konstante ist von der Strafe ausgenommen. Vier
  Optionen für den Strafterm in der Summe der quadratischen
  Fehler. Die Werte 0,01, 0,1, 1 und 10 erhalten jeweils eine
  eigene Freigabeschwelle auf Entwicklung. Die höchste Güte auf
  Entwicklung gewinnt. Gleichstand bevorzugt den kleineren Wert.
* Die zweite Kontrolle ersetzt die Vektoren des vortrainierten
  Encoders ganz durch Dice-Überlappung von Zeichentrigrammen mit
  Vielfachheiten. Die zwei höchsten Werte über **alle** Adressen
  treten auch bei der Eingangsbildung an die Stelle der beiden
  Ähnlichkeits- und Rangwerte. Bindung in alphabetischer Reihenfolge
  der normalisierten Schlüssel. Eigene Wahl der Schwelle, eigenes
  Training der NERVA-Zelle und eigene Ridge-Kontrolle. Hier werden
  keine vortrainierten Sprachgewichte benutzt.
* Die dritte Kontrolle wertet die bereits gelernten ganzzahligen
  Gewichte unmittelbar als Skalarprodukt aus. Für jeden einzelnen
  Fall muss das Potenzial mit dem neuronalen Versuch übereinstimmen.
  Das ist eine Funktionsprüfung. Bei gleicher Ausgabe ist ein
  Leistungsgewinn durch die einzelne Integrationszelle selbst
  aus diesem Versuch nicht ableitbar.

Für alle Vergleiche gelten derselbe Hauptwert und dieselben
gepaarten Ziehungen über die 500 Gruppen wie im [Plan](PLAN.md).
Die Ergebnisse werden gegen die ursprüngliche gelernte Auswahl
berichtet. Das Skript greift in keiner Variante auf die Texte
der gespeicherten Antworten zu, um Merkmale zu bilden.
