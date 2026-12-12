# Folgeversuch mit Rückkopplung der vorhergesagten Zustände

Der lokale Versuch ist ausgewertet. Häufig endeten ganze Durchgänge ohne
eine informative Messung. In der Bedingung mit acht unterscheidbaren
Ausgängen betraf das 57 Durchgänge. Drei Aufgaben blieben offen.

## Vor der Umsetzung festgelegt

* Die alte Stichprobe dient der Entwicklung. Eine neue Stichprobe mit
  wieder sechs Maschinen je Periode von zwei bis sechs dient der Prüfung.
  Der Generator verwendet die Commit-ID dieses Plans und schließt
  zyklische Verschiebungen aller früheren Aufgaben aus.
* Die Schaltung verwendet dieselben eingefrorenen Projektionsgewichte.
  Jede vorhergesagte Anzahl kann im nächsten Takt wieder als Zustand
  aktiv werden. Die Zustandszellen erhalten die möglichen Zukunftswerte
  über verzögerte Synapsen. Ein aktiver Ausgang einer zulässigen Phase
  und ein erreichbarer Zustand müssen zusammenkommen.
* Eine Motorzelle darf erst ab zwei verschiedenen Vorhersagen feuern.
  Der erste Impuls beendet die Planung. Die dafür nötigen früheren
  Eingaben ergeben sich aus den protokollierten Synapsenankünften an den
  jeweiligen Zustandszellen. Der Lerner erhält einen einzigen Endstand
  und passt nur die betreffende Positionszeile an. Er darf keine
  Gegenfolgen, Zielwörter oder Ergebnisse der Auswertung lesen.
* Wir vergleichen eine Sättigung bei acht und zwei möglichen Ausgängen
  sowie die Unterbrechung der Rückkopplung bei voller Motorauflösung.
  Bezugspunkte sind die lokale Variante mit acht und der frühere
  symbolische Planer. In der alten Gruppe bleiben deren Zahlen bestehen.
  In der neuen Gruppe laufen beide Varianten unverändert.
* Es gelten dieselben Sensoren und dieselbe Grenze von zwölf Positionen
  mit jeweils höchstens zwölf echten Messungen. Die neue Schaltung
  beendet den Lauf ebenfalls erst bei Einigkeit aller Positionen.
  Ohne erreichbare informative Frage, bei Widerspruch oder beim
  Überschreiten des Budgets gilt die Aufgabe als offen.
* Primärmaß ist erneut die Zahl richtiger Programme für alle endlichen
  Eingaben bei höchstens zwölf Messungen, getrennt je Gruppe. Zusätzlich
  werden die Ergebnisse bis 144 Messungen, Fehlentscheidungen, Enthaltungen,
  der Aufwand an Eingabewerten und die ausgelösten Impulse berichtet.
  Der externe Prüfer rekonstruiert jeden erreichbaren Zustand und die
  erste trennende Tiefe unabhängig aus den Laborprogrammen. Die Rohdaten
  stehen vor Beginn der Bewertung fest. Lean bleibt außerhalb des Lernens.
