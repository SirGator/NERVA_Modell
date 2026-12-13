# Welche Stelle muss NERVA lesen?

Festlegung vor der Auswertung. Der bisherige Leser erhielt den
passenden Text bereits zur Frage. Die nächste Aufgabe ist die Auswahl
einer Quelle aus einem gemeinsamen Gedächtnis. In den symbolischen
[Blickversuchen](../plastic_memory/RESULTS.md) half selektiver Zugriff.
Hier untersuchen wir, wann er unter realen deutschen Formulierungen
funktioniert. Der Aufwand für das anfängliche Erschließen und die
Suche über die ganze Sammlung bleibt bestehen.

## Material und getrennte Zustände

* Das Lernmaterial stammt aus [GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/).
  Dieselbe Artikelteilung wie im [Leseversuch](../passage_memory/PLAN.md).
  Die beiden eingefrorenen Leser und der MiniLM-Encoder bleiben
  unverändert. Für die Quellenprüfung verwenden wir genau 1 024
  zufällig gewählte Lernfragen, Startwert 7101, aus 10 541 Fragen
  zu 2 322 Absätzen. Jeweils die ursprüngliche Quelle und die sieben
  höchstrangigen anderen Quellen bilden das Lernbeispiel. Nur die
  Quellenprüfung lernt dazu. Sie erhält ausschließlich die Markierung
  der zugehörigen Quelle. Eine andere Quelle kann inhaltlich ebenfalls
  richtig sein.
* Auswahl der maximalen Korrektur aus 0, 256, 512, 1 024, 1 536,
  2 048, 3 072 und 4 096 nach mittlerem Antwort-F1 der 977
  Entwicklungsfragen in einem Speicher der 2 540 Trainingsabsätze.
  Bei Gleichstand der kleinere Wert. Keine Testantwort dient dieser
  Auswahl. Die Entwicklungsfragen dienten bereits zur Wahl der
  Leserepochen im früheren Versuch.
* Haupttest auf sämtlichen 1 190 deutschen Fragen der
  [XQuAD-Sammlung](https://github.com/google-deepmind/xquad/tree/7d30520c717524000f0d9d2f9c10a069acd9d285)
  von Artetxe, Ruder und Yogatama. Sie sind professionelle
  Übersetzungen einer SQuAD-Teilmenge. 240 Absätze aus 48 Artikeln.
  Ergänzend alle 2 204 bekannten Fragen des GermanQuAD-Tests.
  Gemeinsamer Suchraum aus allen 3 254 verschiedenen Absätzen.
  Die Zusammenstellung ist ein eigener Test von Abruf und Antwort.
  Die ursprünglichen Benchmarks geben den Antworttext als Kontext vor.
* Die Reihenfolge der Quellen wird aus den SHA-256-Werten des Textes
  bestimmt. Fragen gehen ohne Zuordnung, Titelmetadaten, Zielort,
  Antwortposition oder Lösung in die Suche. Sichtbarer Titeltext
  bleibt Bestandteil des Absatzes. Die spätere Auswertung prüft
  gesondert jede Originalposition, identische Texte und doppelte
  Fragen. Vorwissen des eingefrorenen Encoders ist nicht kontrolliert.

## Mechanismus

1. Vier getrennte Ansichten. Wortsuche nach BM25 mit k₁ = 1,2 und
   b = 0,75, TF-IDF auf Zeichenfolgen von drei und vier Zeichen
   innerhalb von Wörtern, Kosinusähnlichkeit des mittleren
   MiniLM-Vektors und höchste Kosinusähnlichkeit eines Fensters
   von 48 Worteinheiten mit Schrittweite 24. Frage und Text
   werden getrennt kodiert. Das Suchprinzip greift Ideen aus
   [Dense Passage Retrieval](https://arxiv.org/abs/2004.04906)
   und [Reciprocal Rank Fusion](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf)
   auf. Jede Ansicht trägt bei positivem Wert ganzzahlig
   ⌊4096/(4 + r)⌋ bei, mit r ab null. Gleiche Werte erhalten den
   besten gemeinsamen Rang. Bei gleicher Summe gilt die feste
   Reihenfolge im Speicher.
2. Der frühere Leser mit MiniLM öffnet jeweils den nächsten
   aussichtsreichen Absatz und bestimmt dessen stärkste Stelle.
   Die NERVA-Schaltung für die Quellenprüfung liest ihre Aktivierung,
   den Abstand zur Alternative, Wortmerkmale und Vektorähnlichkeiten
   einschließlich wortweiser bester Treffer. Dies ist mit
   [später Interaktion zwischen Frage und Text](https://arxiv.org/abs/2004.12832)
   verwandt. Die vorhandene synaptische Lernregel erhält positive
   und negative Beispiele getrennt vom späteren Lesevorgang.
3. Aus dem gemessenen Potenzialunterschied u wird ein nichtnegativer
   Abzug ⌊λ · (1 − begrenze(u, −1, 1))/2⌋. Er kann die ursprüngliche
   Rangsumme ausschließlich verringern. Liegt die beste fertige
   Stelle mindestens auf Höhe des nächsten ungeprüften Ausgangswerts,
   könnte auch die beste denkbare Prüfung keinen späteren Kandidaten
   mehr nach vorne bringen. Bei Gleichstand gewinnt der frühere.
   Das Prinzip einer sicheren oberen Schranke knüpft an
   [Broder et al.](https://doi.org/10.1145/956863.956944) an.
4. Pro Frage höchstens acht vollständig gelesene Absätze. Das
   Erreichen dieser Grenze ohne ausreichende Schranke wird separat
   ausgewiesen. Zur Kontrolle lesen wir unabhängig vom frühen Stopp
   alle acht Kandidaten. Der Test misst die mögliche Einsparung an
   vollständigen Lesevorgängen. Ein zusätzlicher echter Durchlauf mit
   den Stoppentscheidungen prüft die tatsächliche Einsparung.

## Messgrößen

* Primär mittlerer Wort-F1 des gesamten Wegs von der Frage zur
  extrahierten Antwort auf XQuAD gegenüber der Antwort im ersten
  BM25-Treffer mit demselben Leser. Zweitens gegenüber der ersten
  Quelle nach Rangfusion ohne erneute Auswahl. Die Differenzen
  werden je 2 000 Mal nach Ziehung ganzer Artikel mit Zurücklegen
  ausgewertet, Startwert 7102. Perzentile 2,5 und 97,5.
* Zusätzlich exakte und wortgetreue Antworten, Quellenrang eins,
  Quellenabruf unter den ersten acht, mittlere Zahl gelesener
  Absätze und Zahl der nachweislich global entschiedenen Fälle.
  Dieselbe [Wortbewertung](../passage_memory/measure.py) wie zuvor.
  Die mitgeteilte Quelle wird nur getrennt als Vergleich für
  die Leistung des Lesers verwendet. Keine Enthaltung im Haupttest.
* Vergleichsreihen mit einzelnen Ansichten, nur eigenen Wortmerkmalen
  bei BM25, dem Leser bei vorgegebener Quelle und der Auswahl mit
  absichtlich vertauschten Fragen dienen der Einordnung.
