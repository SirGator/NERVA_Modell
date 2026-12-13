# Wenn mehrere Textstellen plausibel sind

Stand vor Training und Test der neuen Schaltung am 12. Dezember
2026. Der [bisherige Leser](../passage_memory/RESULTS.md) erreicht
auf den 977 Entwicklungsfragen 48,58 Wort-F1. Bei freier Auswahl
durch die Referenzantwort aus den 16 stärksten Intervallen wären
85,76 möglich. Dieser zweite Wert ist eine Diagnose mit Kenntnis
der Lösung. Bei 56,60 Prozent überschneidet sich das erstplatzierte
Intervall mit dem Ziel. Nur 34,80 Prozent der Anfangspositionen und
39,61 Prozent der Endpositionen stimmen überein. Alle folgenden
Lern- und Auswahlentscheidungen erfolgen ohne MLQA-Antworten.

## Fragestellung

1. Hilft ein zweiter Leser, der die Frage während der
   Merkmalsbildung wiederholt sieht? Wir untersuchen die Kombination
   aus gemeinsamer Kodierung, beidseitiger Ausrichtung von Frage und
   Absatz sowie zeitlich unterschiedlich weit reichender Verarbeitung.
   Die Einflüsse der einzelnen Änderungen sind damit noch offen.
2. Hilft eine Einigung über die Grenzen der Antwort, wenn die genaue
   Lage unsicher ist? Zwei native NERVA-Schaltungen halten jeweils
   bis zu 32 der stärksten zusammenhängenden Ausschnitte fest.
   Aus ihrer Übereinstimmung soll der Leser eine einzelne Antwort
   erzeugen. Das Endergebnis muss ein wörtlicher Ausschnitt bleiben.

## Festgelegter Ablauf

* [GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/) mit
  unveränderter [Aufteilung](../passage_memory/PLAN.md). Der neue
  Leser lernt an 10 541 Fragen und sieht maximal zehnmal jede Frage.
  Beste Epoche nach mittlerem Wort-F1 auf 977 Entwicklungsfragen,
  bei Gleichheit die frühere. Bestehende Gewichte des ersten Lesers
  und der [MiniLM-Encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
  bleiben fest. Vorwissen des Encoders ist unbekannt. Die
  2 204 bekannten GermanQuAD-Testfragen und der frühere
  Vergleich mit Qwen dienen nur der ergänzenden Einordnung.
* Die gemeinsame Kodierung setzt die Frage vor jedes Fenster mit
  höchstens 128 Unterworteinheiten einschließlich Trennzeichen.
  Überlappung 32 Textelemente. Das Verfahren ist inspiriert von
  [beidseitigem Informationsfluss](https://arxiv.org/abs/1611.01603)
  und [gesteuertem Abgleich](https://aclanthology.org/P17-1018/).
  Die endgültige Schaltung bekommt ausschließlich vier numerische
  Antriebe je Textposition und Leser. Keine Wörter, Musterlösungen
  oder Merkmale aus dem Antwortschlüssel gehen in sie ein.
* Wir vergleichen die stärkste Stelle jedes einzelnen Lesers mit der
  Auswahl nach mittlerer Überlappung. Innerhalb jedes Lesers entstehen
  Massen durch Exponentiation der zentrierten Potenziale mit Temperatur
  0,5, 1 oder 1,5. Der zweite Leser hat Anteil 0, 1/4, 1/2, 3/4 oder 1.
  Die Stimmen werden zusammen auf 8 192 Einheiten verteilt. Für jede
  zulässige Antwort erhält eine Zelle gleichzeitige Eingänge
  entsprechend den Massen und dem Dice-Koeffizienten der beiden
  **Positionsmengen**. Dieser berücksichtigt keine Gleichheit von
  Wörtern an anderen Positionen. Auflösung 1/2 048. Je nach Variante
  treten nur vorgeschlagene Intervalle oder auch neue Kombinationen
  von vorgeschlagenem Anfang und Ende gegeneinander an. Leser mit
  Anteil null tragen keine Vorschläge bei.
* Die Auswahl nach erwartetem Nutzen greift das Prinzip der
  [Minimum-Bayes-Risiko-Dekodierung](https://aclanthology.org/2022.tacl-1.47/)
  und die [Unterscheidung zwischen wahrscheinlichster und F-optimaler
  Entscheidung](https://arxiv.org/abs/1310.4849) auf. Die über die
  besten Intervalle normierten Gewichte sind Modellannahmen.
  Eine Kalibrierung als wahre Antwortwahrscheinlichkeiten wird
  nicht vorausgesetzt.
* Auswahl aus den 30 Einstellungen und den beiden einfachen Siegern
  auf den Entwicklungsfragen nach Wort-F1. Bei Gleichstand zuerst
  der frühere Leser, dann der neue Einzelsieger. Innerhalb der
  Abstimmung zuerst nur vorgeschlagene Intervalle, dann kombinierte
  Grenzen, danach in der oben angegebenen Reihenfolge von Anteil
  und Temperatur. Separat speichern wir die besten Einstellungen
  pro Leser und pro Art der Grenzwahl sowie die beste gemeinsame
  Abstimmung mit beiden Lesern.
* Hauptprüfung mit vorgegebenem Text auf allen **4 517 bisher
  unbenutzten deutschen MLQA-Testfragen** in 4 053 Absätzen aus
  2 525 Artikeln. [Lewis et al.](https://aclanthology.org/2020.acl-main.653/),
  [Originaldaten](https://github.com/facebookresearch/MLQA).
  Keine identischen Absätze oder identischen Fragen nach
  Vereinheitlichung von Großschreibung und Leerraum in GermanQuAD.
  Keine Teilnahme am offiziellen Ranking. Wir behalten zur
  Vergleichbarkeit das frühere [Wortmaß](../passage_memory/measure.py)
  bei. Exakte Positionen, normalisierte und wörtliche Übereinstimmung
  ergänzen den Wort-F1. Die offiziellen MLQA-Maße werden separat
  betrachtet. Keine Enthaltungen.
* Hauptvergleich der auf Entwicklung ausgewählten Einstellung gegen
  den ersten Leser ohne Abstimmung. Gepaarte Differenz über alle
  Fragen, 2 000 Ziehungen ganzer Artikelschlüssel mit Zurücklegen,
  Startwert 8302. Andere Vergleiche sind beschreibend. Die Intervalle
  erfassen keine Unterschiede zwischen Wiederholungen des Trainings.
  Geplante Gegenproben mit identischen Eingängen trennen die beiden
  Einzelsieger, die Abstimmung je Leser und die Kombination.
