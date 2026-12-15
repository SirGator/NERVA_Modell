# LR-0078 · Festlegung vor den neuronalen Messungen

## Fragestellung

Nach LR-0077 wechselten viele zuvor A-selektive Zellen bei der ersten
Fehlprobe zur gemeinsamen Aktivität bei A und B. Wir prüfen, wie sich
Kontaktbildung und -abbau während der zweiten Erfahrung auswirken.
Anschließend vergleichen wir einen lokal begrenzten Kontakttausch mit
freier Entwicklung, einer zufälligen Auswahl und fester Verdrahtung.

Die Messung betrifft die Auswahl ungetriebener Zellen bei zwei
Reizreihenfolgen. Der Organismus sieht keine Fälle, Bewertung,
Klassen, Phasennamen oder optimalen Wege. Die Eingriffe sind zeitlich
vorgegebene Versuchsparameter und unabhängig von Erfolg und Aktivität.

## Material und feste Faktoren

* Serie eins kreuzt Netzstarts 78001–78008 und Eingangsbelegungen
  781–784, Serie zwei 78011–78018 und 791–794. Technischer Probelauf
  mit 78000 und 780 außerhalb dieser Gruppen. Das synthetische Signal
  beträgt 1,6 an je 32 verschiedenen Stellen. Eingänge pro Sitzung
  durch Python random.Random(family).sample(range(256), 64).
* Separater Transfer mit sechs neuen Netzstarts 78021–78026 und den
  sechs neu aufgenommenen Debian-Familien 81–86. Je Familie ein
  Zeichenpaar. Die 64 Eingänge bleiben je Familie gleich. Basisbilder
  (0,3) aus bank.json.gz für die Lernerfahrung, (1,4) und (2,5) für
  Zoom und Bewegung. Diese neu aufgenommenen Bilder stimmen mit alten
  Bildschirmdarstellungen aus LR-0071 überein. Alle drei Varianten
  einer zweiten Bank mit anderen Schriftgrößen und Positionen dienen
  ausschließlich der nachgelagerten Prüfung. Die Projektion übernimmt
  die fixierte LR-0077-Dosis und die positiven Eingangspulse. Keine
  OCR oder externe Suche nach passenden Bildmerkmalen.
* Gemeinsamer Startgraph je Netzstart aus LR-0077 mit 256 Zellen und
  acht Eingängen, zwei davon entfernt. Feste Positionen und Laufzeiten,
  kein Zellwachstum in dieser Reihe. Räumlicher Dämpfungsparameter 5,
  STDP (+0,005, −0,0056, je 2 ms, Fenster 3,5 ms, Obergrenze 1).
  Zellkonten 64, Start 64 und Nachschub 29 je Fenster. Standardpreise.
* Die 50 fortgesetzten Fenster von 32 ms entsprechen LR-0077. A ist
  XY für gerade und YX für ungerade Netzstarts. 16-mal A mit 2 ms
  Abstand, zwei leere Fenster, 16-mal B in Gegenrichtung, acht leere
  Fenster, achtmal gleichzeitige Eingaben. Erster Eingang bei 1 ms,
  in den nichtleeren Lernfenstern ein gemeinsamer Puls von 0,2 bei
  4,2 ms. Getrennte Kopien prüfen beide Richtungen ohne diesen Puls,
  ohne Lernen und ohne Entwicklung. Proben vor A, nach A, vor B, nach
  jedem der 16 B-Fenster, nach Ruhe, nach Störung und zuletzt mit
  jedem vierten Eingang ausgelassen. Bei Debian zusätzlich alle fünf
  weiteren Darstellungen nach der Störung. Keine Ausschlüsse stiller
  oder gesättigter Proben. Zeitmessung ab Fensterbeginn.

## Eingriffe

Die Kontaktregeln sammeln Evidenz in allen Lernfenstern. Das Öffnen
einer Schranke erlaubt nur im zweiten Block den entsprechenden Umbau.
So ist der A-Vorlauf für alle STDP-Arme identisch. Kein Reset im B-Block.
Kontaktvorschläge im Radius 0,9 mit zwei Bestätigungen, Koinzidenzfenster
3500 µs, neue Laufzeit 1500 µs, Gewicht 0,4, Eingangsgrenze 10.
Abbau ab zwölf Fenstern ohne Zustellung. Pro Ziel und Fenster höchstens
ein Zugang und ein Abgang.

| Arm | Änderung im zweiten Block |
|---|---|
| fixed | nur STDP, keine Strukturänderung |
| add | STDP und Bildung |
| prune | STDP und Abbau |
| both | STDP, Bildung und Abbau unabhängig |
| swap | STDP und bezahlter lokaler 1:1-Tausch |
| random | Tausch mit zufälliger Quellwahl innerhalb derselben radialen Klasse |
| repeat | Tausch wie swap, im zweiten Block erneut A |
| repeat_fixed | feste Kontakte, im zweiten Block erneut A |
| frozen | während der gesamten Sitzung keine Gewichts- oder Kontaktänderung |

Der Tausch ersetzt den längsten inaktiven zulässigen erregenden
Eingang am selben Ziel. Geschützte Kontakte und ausstehende Nachrichten
sperren den Abbau. Die neue Quelle minimiert den Betrag der Zeitdifferenz
zwischen erster Emission plus 1500 µs und lokaler Entladung innerhalb
des Koinzidenzfensters. Gleichstände nach Bestätigungen und kleinerer ID.
Die Zufallskontrolle zieht aus dem zugehörigen Drittel des Suchradius,
mit eigenem deterministischem Strom je Ziel und Fenster. Der Gewinner
kann dabei erneut gezogen werden. Startgewicht höchstens 0,4 und
höchstens bisheriges Gewicht mal Dämpfung des abgegebenen Kontakts.
Der Tausch benötigt die vollständige Bildungszahlung. Es gibt keine
Gutschrift für Abbau. Spätere Aktivität, Zahl der Tauschvorgänge und
Kosten können sich trotz gleicher Ausgangsbedingungen unterscheiden.

## Kriterien und Auswertung

* A-Neuerwerb verlangt anfängliche Stille bei beiden Reizen und dann
  A-Selektivität nach A und unmittelbar vor B. B-Neuerwerb verlangt
  zusätzlich Stille nach A und vor B und B-Selektivität bei B16.
  Identische Zellen müssen bei B16, nach Ruhe und nach Störung selektiv
  bleiben und zusätzlich trotz 25 % Eingangsausfall reagieren.
  Primärer Endpunkt ist der Anteil der Sitzungen mit mindestens einer
  solchen robusten Zelle beider Richtungen. Kein Zusammenzählen von
  Zellen über Sitzungen für diesen Endpunkt.
* Primärer Kontrast ist swap minus both. Vorteil erst bei mindestens
  +10 Prozentpunkten und positiver unterer 95-%-Grenze in beiden
  synthetischen Serien. Für einen Nutzen der zeitlichen Quellwahl
  zusätzlich positive Untergrenze gegenüber random. Für belastbaren
  gemeinsamen Erwerb auch positive Untergrenze gegenüber repeat und
  frozen. Feste Verdrahtung separat vergleichen. Zweiter Endpunkt ist
  der Anteil der neuen A-Kennungen mit erster Mitaktivierung innerhalb
  der 16 B-Proben. Kontrolle durch den Anteil erstmals stiller Zellen
  und erstmals umgekehrt selektiver Zellen. Erholung bis B16 separat.
* Gekreuzter Bootstrap wie bei LR-0074 mit 4000 gemeinsamen Ziehungen
  über Netzstarts und Eingangsquellen, Seed 7807. Bei Quotienten jeweils
  neu summieren und leere Nenner ausweisen. Alle weiteren Kontraste
  einschließlich Einzelwirkungen, Interaktion, Aktivität, Kosten,
  Faserunterbrechung und Debian sind explorativ. Ein positives Signal
  ersetzt keine unabhängige Bestätigung.
* Auf Kopien nach B alle noch lebenden neuen Kontakte vor weiteren
  Sendungen sperren. Als zweite Kontrolle nur die paarbaren neuen
  Kontakte und jeweils gleich viele alte erregende Kontakte desselben
  Senders getrennt sperren. Paarung ohne Zurücklegen nach kleinster
  Gewichtsdifferenz, Laufzeitdifferenz und ID. Ausstehende Impulse
  bleiben erhalten. Auf den unter A neu selektiven Zellen Reaktivierung
  der A-Selektivität und neu eintretende Stille zählen. Ein akuter
  Eingriff testet die gegenwärtige Übertragung. Die Lernhistorie bleibt.
* CPU, Zeit, RSS, Simulationsfenster, Graph-, Ein- und Ausgabehashes
  und Fehlschläge erfassen. Native Ausgaben deterministisch wiederholen.
  Kein Anpassen der Mechanismen oder Testfenster an die Endergebnisse.
