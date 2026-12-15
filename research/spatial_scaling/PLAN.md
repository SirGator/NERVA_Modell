# LR-0076 · Raum, Leitung und distale Zeitinformation

Festlegung vor der Messung am 15.12.2026. Dieser synthetische Pilot
untersucht die physikalischen Folgen verschiedener Größenannahmen für
ein eingefrorenes Netz. Ein eigener Startgraph pro Konfiguration, keine
Anpassung an Treffer. Die Primärhypothese ist ein Verlust an robuster
zeitlicher Trennung bei konstanter Dichte gegenüber konstantem Volumen
für N = 1.024, Eingangsgrad 16 und 25 % weite Kanten. Für einen Hinweis
fordern wir mindestens zehn Prozentpunkte Verlust und ein vollständig
negatives gepaartes 95-%-Intervall. Eine Zunahme von Stille oder Sättigung
um mehr als fünf Prozentpunkte schließt eine rein zeitliche Deutung aus.
Der Pilot kann keinen Bestätigungsversuch ersetzen.

## Aufbau

* N = 256, 512 und 1.024. Sechs gepaarte Graphstarts 7601–7606,
  gekreuzt mit drei Aufteilungen des Reizes 7611–7613. Der Zellindex
  bestimmt eine feste Folge aus einer Eingangs-, einer distalen und
  zwei mittleren Positionen pro Vierergruppe. In den normierten Würfeln
  sind die x-Intervalle [0,¼), [¾,1) und [¼,¾), y und z gleichverteilt.
  Die räumliche Verteilung ist im Gesamtkollektiv gleichförmig. 20 %
  Hemmungswahrscheinlichkeit pro Zelle. Kleinere Konfigurationen behalten
  die ersten Koordinaten und Polaritäten der größeren bei. Die Graphen
  werden neu verdrahtet.
* Eingangsgrad 8 oder 16 pro Zelle. Entweder nächste Nachbarn oder
  drei Viertel nächste Nachbarn und ein Viertel ohne Zurücklegen aus
  der räumlich ferneren Hälfte der möglichen Quellen. Keine Schleifen
  oder Doppelkontakte. Synapsengewicht 0,65, Schwelle 1, Ruhe und
  Reset 0, Membranzeit 4 ms, Sperrzeit 6 ms. Keine Plastizität,
  spontane Aktivität oder Zusatzregulation. Der Grad verändert die
  gesamte verfügbare Eingangsleitstärke.
* **V** hat Seitenlänge 2. **D** hat Seite 2s mit s = (N/256)^(1/3).
  Gemeinsame Parameter sind Dämpfungslänge 5 und Leitungsgeschwindigkeit
  0,001 Längeneinheiten/µs. Kantendauer 1.000 µs plus auf ganze µs
  aufgerundete Wegzeit. Die Kontaktwahl erfolgt immer im normierten
  Raum. Zwei Kontrollen bei N > 256 skalieren in D entweder die
  Geschwindigkeit (**speed**) oder die Dämpfungslänge (**decay**) mit s.
  Geschwindigkeit kompensiert den geometrischen Laufzeitanteil bis auf
  Rechengenauigkeit, Dämpfungslänge die zusätzliche Abschwächung.
* **Ungleicher Zuwachs** als zusätzliche Querschnitte mit D, d = 16,
  N > 256 und beiden Verdrahtungen. Nur für mittlere Zellen ab Index 256
  ersetzen wir die gleichverteilte lokale x-Koordinate u durch
  1−√(1−u) oder √u. Die Eingangs- und Messorte bleiben identisch.
  Das Beobachtungsfeld R hat Gewicht clamp(2x−½, 0, 1), L den Rest.
  Gemessen werden die beiden Zellmassen und vier Kontaktmassen. Die
  Positionen beeinflussen auch die Partnerwahl. Dies ist ein Eingriff
  in die anfängliche Verteilung, keine während eines Laufs ausgelöste
  Migration oder Adaption.

## Reiz und Bewertung

Eine zufällige Aufteilung der Eingänge in zwei gleich große Hälften wird
in beiden Reihenfolgen gezeigt. Die erste Hälfte erhält bei 0 µs einen
Impuls von 1,6 je Zelle, die zweite bei 600 µs. Beide Prüfungen ändern
den Abstand auf 750 µs. Jede der vier Folgen beginnt aus demselben
unbenutzten Zustand. Alle äußeren Impulse liegen vor der frühesten
synaptischen Ankunft. Die Zahl der Impulse wächst mit N, die Last
pro Eingang bleibt konstant. Keine direkte Stimulation der distalen Zellen.

* Auswertung distal in [0,12.000 µs). Primär Hamming-Abstand der
  besetzten Zell-Zeit-Paare in zwölf 1-ms-Bins zu den beiden Antworten
  bei 600 µs. Sekundär dieselbe Prüfung auf der reinen Zellmenge.
  Ein Treffer erfordert eine nichtleere Prüfantwort, zwei nichtleere
  Referenzantworten und strikt kleineren Abstand zur richtigen Folge.
  Gleiche Codes der Referenzantworten gelten als Kollision.
* Zusätzliche Kennzahlen sind Anteil aktiver distaler Zellen, Stille
  (keine), Sättigung (mindestens 90 %), erste synaptische Ankunft,
  erste Entladung, Spikes, Kantenlängen und -laufzeiten. Ausbleibende
  Ankünfte oder Entladungen bleiben separat zensiert. Latenzen nur
  bedingt auf tatsächlich beobachtete Fälle vergleichen.
* 4.000 paarweise gemeinsame Bootstrap-Ziehungen der beiden Achsen
  Netz und Aufteilung mit Zurücklegen, Seed 7600, 2,5- und
  97,5-Perzentil. Die zwei Prüfreihenfolgen sind innerhalb eines
  Paars verbunden. Alle weiteren Kontraste sind explorativ.
  44 Konfigurationen × 6 Netzstarts × 3 Aufteilungen × 4 Fenster
  ergeben 3.168 Läufe. Abbrüche mit Grund aufbewahren. Alle
  Kennzahlen bleiben außerhalb des neuronalen Updates.
