# Neue Kontakte stufenweise aus lokalen Bildantworten aufbauen

Im [direkten Tokenmodell](https://github.com/SirGator/Nerva-Token/blob/main/docs/benchmarks/direct-local-maturation.md)
hilft eine Pause zwischen Gelegenheiten zur Synapsenbildung. Hier prüfen
wir die Übertragung auf die gepulste Sensory-Simulation. Die Zeitskalen
sind verschieden. Nur die Regel für lokale Evidenz und deren Verwendung
für neue Kontakte soll gleich bleiben.

## Versuch

20 neue Graphen 15401 bis 15420 mit umgekehrter Folge. Die bisherige
[zentrierte Regel](refinement.md), Gewichtsanpassung mit Rate 0,01 nach
je 16 Paaren, Gesamtsumme neuer Beträge maximal 1,5 pro Empfänger,
Radius 1. Keine Änderung der alten Wurzelregel. 64 Paare liefern die
erste Auswahl. Danach 16 Zyklen mit je 16 Paaren. Jeder Durchlauf hat
die gleiche Anzahl Bilder und Symbole.

* Bisherige Referenz fixed mit allen 32 Kontakten pro Empfänger vor
  dem ersten Übungszyklus.
* Verzögert deferred setzt dieselbe Rangliste aus den ersten 64
  Paaren in vier Schritten um. Vor Zyklus 1, 5, 9 und 13 jeweils
  höchstens acht weitere Kontakte.
* Lokal local hat dieselben vier Zeitpunkte und Obergrenzen. Ab dem
  zweiten Schritt entscheidet die Rückmeldung der unmittelbar
  vorhergehenden 64 Paare auf dem bereits veränderten Graphen über
  die noch unverbundenen Quellen.
* Verlaufskontrollen mit neuer lokaler Bewertung in zwei und acht
  Schritten. Die vorherige Beobachtungsdauer beträgt dann 128 oder
  32 Paare, vor dem ersten Schritt unverändert 64.
* Keine neuen Kontakte, zufällige Quellen mit gleichen Empfängern,
  Zeitpunkten und Vorzeichen wie local, unabhängige Symbolfolge,
  im Test gesperrte neue erregende oder hemmende Kontakte.

Bei jeder Bildung gilt der Anfangsbetrag 1,5/32. Übersteigt die Summe
aller neuen Beträge am jeweiligen Empfänger dadurch 1,5, werden diese
vor der nächsten Beobachtung proportional reduziert. Die ersten
acht Kandidaten aller vierstufigen gezielten Arme müssen identisch
sein. Es gibt keine nachträgliche Auffüllung fehlender positiver
Kandidaten. Einzelne Stufen werden im Kontaktprotokoll vermerkt.

Die bisherigen Kriterien bleiben unverändert. Mindestens 672 von 960
neuen Bildern bei allen vier Zuordnungen richtig und mindestens 240
mehr als jede der drei Kontrollen ohne verlässliche Paarung oder
Quellwahl. Für den Fortschritt gegenüber fixed mindestens 96 zusätzliche
Punkte, 14 gewonnene Graphen und kein Verlust richtiger Einzelantworten.
Für eine eigene Wirkung der erneuten Quellwahl gegenüber deferred
verlangen wir mindestens 48 zusätzliche Punkte und 14 Siege. Alle
Arme werden auch getrennt nach Testhelligkeit ausgewertet.
