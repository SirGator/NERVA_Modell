# Weitere Vergleiche auf XQuAD

Nach Start des Trainings, vor den ersten Entwicklungswerten.
Die Hauptprüfung im [Plan](PLAN.md) bleibt bestehen.

* Für alle 1 190 deutschen XQuAD-Fragen kommt als externer
  Vergleich [GELECTRA-base-GermanQuAD](https://huggingface.co/deepset/gelectra-base-germanquad)
  hinzu. Die veröffentlichten Parameter werden ausschließlich
  für die unabhängige Referenz geladen. Wir übernehmen für die
  Auswertung das Fenster und die Regel der additiven Bedingung.
  Das ist eine eigene Messung unter gemeinsamen Bedingungen.
* Das lokale Qwen2.5-Coder 7B erhält je zwei Fragen pro Artikel.
  Gewählt werden die beiden kleinsten SHA-256-Werte von
  `11317:` gefolgt von der Originalkennung, sortiert nach
  Artikelnamen. Bei weniger als zwei Fragen nehmen wir alle.
  Unveränderte deutsche [Aufforderung](../passage_memory/reference.py)
  und Einstellungen der [letzten Messung](../visual_reader/COMPARISON.md).
  Unvollständig generierte Antworten werden als leer gewertet.
  Keine Kürzung oder Nachbearbeitung. Wir vergleichen die
  vollständige Stichprobe paarweise mit denselben Methoden
  wie im Hauptversuch. Die Ziehungseinheit ist der Artikel.
* Zur Auslegung der Kopplung wird für den gekoppelten Leser neben
  der Ausschaltung auch ein konstanter Erhalt aller Startwerte
  ohne zeitlichen Abfall berechnet. Eingänge und Gewichte bleiben
  gleich. Die beiden direkten Eingriffe sind keine neu trainierten
  Modelle und eignen sich nur zur Diagnose des Mechanismus.
