# Wenn ein Auftrag mehrere Aufgaben enthält

13. Dezember 2026. Vor den neuen Lernläufen festgelegt.
Die [äußeren Ergebnisse](../role_feedback/RESULTS.md) sind bekannt.
Dieser Versuch ist explorativ. Die innere Struktur der deutschen
MTOP-Trainingsmenge wurde auf Beispiele und Tiefe angesehen.
Der bisherige Test erfasste nur die äußeren Angaben und ein Merkmal
für weitere Absichten. Hier soll auch der innere Aufbau zählen.

## Anfang, Ende und Kapazitätskontrolle

Die ursprüngliche Anwendung liefert eine Absicht und die äußeren
Rollen. Ihre Absicht bleibt für den ganzen Vergleich fest.
MTOP verwendet den gewählten Leser für vollständige Pfade mit
75 Prozent Sequenzanteil, MASSIVE den ursprünglichen Wortleser mit
25 Prozent. Beide verschieben den Kanal ohne Markierung um −0,125.

* Ein zweites Paar aus direktem und sequenziellem Leser erhält
  dieselben geschätzten Absichten wie das erste im Unterricht.
  Die Reihenfolge der Sätze ändert sich deterministisch über
  den Gruppenschlüssel des Beispiels und Startwert 16001 je Epoche
  fortlaufend. Acht Durchgänge, gleiche Lernregeln wie beim ersten Paar.
* Einmal bleibt die Wortreihenfolge wie bisher. Einmal lesen beide
  neuen Leser die Sätze vom Ende her. Jede Wortspanne wird gespiegelt,
  sodass ein Beginn rückwärts einem Ende vorwärts entspricht.
  Beide zusätzlichen Paare erhalten dieselbe Reihenfolge der Sätze.
  Kanalzahl und Kontaktbelegung separat zählen.
* Kontrollvergleich auf beiden bekannten Tests bei gleicher Gewichtung
  beider Paare. Einmal zweites Paar vorwärts, einmal rückwärts.
  Die gemeinsame Suche soll die Summe der beiden Bewertungen über
  **dieselbe** Zerlegung maximieren. Unzulässige Fortsetzungen
  bleiben ausgeschlossen. Zusätzlich die beiden neuen Paare allein
  prüfen und zählen, wie oft eine richtige gemeinsame Zerlegung von
  beiden einzelnen Vorschlägen abweicht.
* Für die Anwendung je Richtung die Anteile 0, 0,25, 0,5, 0,75, 1
  für das neue Paar auf Entwicklung prüfen. Vollständige Treffer
  maximieren, bei Gleichstand kleinerer Anteil, dann vorwärts.
  Der bisherige Leser bleibt wählbar. Kein Ändern der Absicht.
  Unveränderte Eingangstexte und vorgegebene Wörter wie bisher.

## Eingebettete Aufträge

Für MTOP folgt ein zweiter Versuch mit dem hier gewählten äußeren
Leser. Jede Angabe kann selbst eine Absicht mit eigenen Angaben
enthalten. Verglichen werden flache Ausgabe, gespeicherte Zuordnungen
und gelernte Verarbeitung der Teilaufträge. Die genaue Darstellung und
die Kontrollen vor der ersten Bewertung der inneren Struktur festhalten.
Die [GELECTRA-Referenzen](../role_feedback/REPRODUCE.md) bleiben
unverändert und liefern keinerlei Schaltsignale an NERVA.

## Auswertung

Die gewählten Einstellungen speichern, anschließend alle Ausgaben
ohne Prüfmarkierungen sichern und erst danach auswerten. Vollständige
Aufträge, exakte Spannen, Mikro-F1 und die Teilmenge neuer Wortgruppen
wie zuvor. Gewinne und Verluste paarweise. 4 000 Wiederziehungen ganzer
Gruppen gleicher normalisierter Wortfolgen, Startwert 15001.
Vergleichswerte auf dem bekannten Test sind keine unabhängige Bestätigung.
