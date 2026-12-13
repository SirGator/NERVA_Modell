# Zusatzkontrolle zur Schreibung

13. Dezember 2026, nach Sichtung der Hauptvergleiche und vor dem
neuen Training. Explorativ auf den bekannten Daten. MTOP enthält
Großschreibung, die deutschen MASSIVE-Trainingsfragen fast nur
Kleinschreibung. Verbessert die Schreibung selbst die Ergebnisse
unseres zusätzlichen Lesers auf MTOP und bleibt ein Beitrag der Gruppen
auch dann, wenn die Schreibung fehlt?

* Unveränderte Wortgruppen, Häufigkeiten, normalisierte Wörter, Absicht,
  Kontextvorhersagen, Zielpfade, Reihenfolge und Auswertungsregeln.
  Ausschließlich für die Formmerkmale des Zusatzlesers jeden Originaltoken
  klein schreiben. Keine Änderung der Wortgrenzen, Texte für die
  Auswertung, bisherigen Leser oder inneren Aufträge.
* Mit und ohne Wortgruppen je zwei Eingriffe. Erstens das normale
  Training beibehalten und die Großschreibung beim Abruf weglassen.
  Zweitens auch beim Training klein schreiben und die Kontakte
  einschließlich des begrenzten Eingangsverzeichnisses neu lernen.
  Gleiche Obergrenzen. Auf MASSIVE die tatsächlich betroffenen
  Wortformen in allen drei Teilmengen zählen.
* Wie im [Hauptvergleich](PLAN.md) den Anteil 0,5 und die Verschiebung
  −0,125 verwenden. Primär den vollständigen äußeren Auftrag, sekundär
  den Baum und Teilmengen auswerten. Jeweils dieselben Fragen paaren.
  Keine neue Wahl für das Abfrageprogramm. Dieser Eingriff prüft den
  Beitrag im Zusatzleser. Die Korpora unterscheiden sich auch in
  weiteren Merkmalen.
