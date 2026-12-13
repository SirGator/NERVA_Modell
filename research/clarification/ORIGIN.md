# Zusatzprüfung der englischen Quelle

Bei der Kontrolle der Übersetzungen fiel auf, dass der
[Telekom-Datensatz](https://huggingface.co/datasets/deutsche-telekom/NLU-Evaluation-Data-en-de)
die Übersetzung von `answer` beschreibt. Die ursprüngliche
Zuordnung prüfte die Wortfolge in `answer_normalised` gegen
MASSIVE en-US. Bei 1 343 Lern-, 213 Entwicklungs- und 373
Prüfpaaren weicht der Wortlaut in `answer` nach unserer
Wortzerlegung ab. Die bisherigen Gesamtergebnisse sind bekannt.
Diese Prüfung folgt nachträglich. Die inhaltliche Gleichheit
beider deutschen Sätze bleibt auch bei gleichem Original offen.

* Alle bisherigen Ausschlüsse beibehalten. Nur Paare zulassen,
  bei denen nach derselben Wortzerlegung für denselben englischen
  Schlüssel und dieselbe deutsche Übersetzung ausschließlich die
  identische englische Ausgangsfolge in `answer` vorkommt.
  6 801 Lern-, 1 151 Entwicklungs- und 1 658 Prüfpaare erwartet.
  Die Wortzerlegung ignoriert Großschreibung und Satzzeichen.
* Die übrigen deutschen Lernzeilen bleiben Bestandteil des
  allgemeinen deutschen Modells. Die acht ursprünglichen
  Unterrichtsgruppen bleiben vollständig erhalten. Für die
  Schätzung des Nutzens einer Rückfrage werden aus den
  zurückgehaltenen Zeilen ausschließlich streng verknüpfte
  verwendet. Mischgewicht, Kontakte und Schwellen von NERVA
  erneut bestimmen. Reihenfolge der Entwicklungsauswahl wie
  im ersten Versuch. Keine nachträgliche Änderung am Werkzeug.
* Die vorhandenen ersten und zweiten GELECTRA-Potenziale
  derselben Zeilen und die bisherige Gewichtung beibehalten.
  Beide Systeme mit gleichem Aufwand von 331 Fragen auf
  den 1 658 verbliebenen Fällen vergleichen. Genutzte Maßzahlen
  wie im Hauptversuch, insbesondere Nutzen gegen Abstand,
  Abstand gegen keine Rückfrage und gegen Zufall. Die Messung
  ist ein abhängiger Ausschnitt der vorigen Prüfmenge.
* Auch beim Kapazitätsversuch mit 27 Konfliktzeilen die
  Zuordnung zu `answer` prüfen. Bei Ausfällen Größenvergleich
  getrennt auf den verbleibenden Zeilen wiederholen.
  Bereits geprüfte Originalversuche unverändert lassen.
