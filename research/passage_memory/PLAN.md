# Freie Sachfragen mit einem lecken Integrator

## Festlegung vor dem Training

Die vorherigen Versuche zeigten eine ausgeprägte Abhängigkeit von
bekannten Satzformen. Die neue Messung verwendet die unabhängig
annotierten Texte von [Möller et al., GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/).
Datenstand von [deepset](https://huggingface.co/datasets/deepset/germanquad/tree/a2f3a59f0be843fc305d0417d7292ef0b1a66884/plain_text).
Die Autoren stellen ihre Annotationen unter CC BY 4.0 bereit.
Die Passagen stammen aus der deutschen Wikipedia. Rohdaten,
Testantworten und Gewichte bleiben im lokalen Messverzeichnis.

**Hypothese.** Der fortlaufende Aufbau einer Antwort aus Anfangs-,
Fortsetzungs- und Abschlussimpulsen erlaubt auch bei langen Texten
eine genaue Suche mit konstantem Speicher im Entscheidungsteil.
Eine getrennte Codierung von Frage und Passage greift den Gedanken
wiederverwendbarer Textdarstellungen von
[Seo et al.](https://aclanthology.org/P19-1436/) und
[Lee et al.](https://aclanthology.org/2021.acl-long.518/) auf.
Die Wortmerkmale werden zunächst unabhängig erhoben. Anschließend
darf die Frage die Ströme im gesamten Text beeinflussen.

* 11 518 Trainingsfragen. Die normalisierte erste Zeile dient als
  Artikelschlüssel. Die ersten acht Hexstellen ihres SHA-256-Werts
  bestimmen modulo zehn die Teilmenge. Rest null ergibt 977
  Entwicklungsfragen aus 31 Artikeln. Die übrigen 10 541 Fragen
  aus 347 Artikeln dienen zum Lernen. Keine Auswahl nach dem
  Ergebnis des offiziellen Tests. Kein Nachtrainieren auf Testtexten.
* Freie Zeichenfolgen aus Zahlen, Wörtern und Satzzeichen, keine
  Sprachschablonen, kein vorgegebener Antworttyp. Beim Lernen werden
  die Grenzen der Referenz auf die berührten Wörter erweitert.
  Bei der Messung bleibt die Originalantwort erhalten. Alle 2 204
  offiziellen Fragen werden gezählt, auch lange und schwierige Fälle.
* Vergleich mit identischer Lernaufgabe und lokal gelernten Wort- und
  Formmerkmalen. Der zweite Leser hat zusätzlich eingefrorene
  [mehrsprachige MiniLM-Wortdarstellungen](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2).
  Jede Textfolge wird getrennt in überlappenden Fenstern von bis zu
  126 Teilwörtern kodiert. Das vortrainierte Netz erhält zu keiner
  Zeit eine Passage mit der zugehörigen Frage zusammen. Seine
  mögliche Vorkenntnis von Wikipedia-Texten ist nicht kontrolliert.
* 10 Epochen, Startwert 5231, AdamW. Auswahl je Modell nach dem
  höchsten mittleren F1 auf den Entwicklungsartikeln, bei Gleichstand
  die frühere Epoche. Die beiden ausgewählten Leser werden verglichen.
  Die Gewichtsdateien werden vor der Testauswertung festgehalten.
* Primär mittlerer Wort-F1, ergänzend exakte Übereinstimmung
  nach der [SQuAD-v1.1-Normalisierung](https://github.com/huggingface/evaluate/blob/main/metrics/squad/compute_score.py).
  Bei mehreren Referenzen, wie beim offiziellen Test, jeweils das
  beste Ergebnis. Die englische Artikelregel dieses Vergleichs wird
  unverändert angewandt. Zusätzlich wortgetreuer Textvergleich.
  Unsicherheit der Differenz durch paarweise Ziehung ganzer Artikel
  mit Zurücklegen, 2 000 Wiederholungen mit Startwert 5232.
* Kontrollen mit anderen Fragen zu derselben Passage, ohne
  Fortsetzungsimpulse und beschränkt auf Einzelwörter. Derselbe
  Kontrollleser erhält einmal nur die erste kurze Textstelle als
  naive Vergleichsantwort. Die Hauptprüfung verwendet die tatsächlich
  gemessene neuronale Auswahl. Eine unabhängige Rechnung prüft die
  Ausgaben. Die getestete Aufgabe ist das Auffinden einer Textstelle
  bei gegebenem Text. Ein eigenständiger Dialog erfordert mehr.
